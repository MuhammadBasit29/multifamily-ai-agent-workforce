"""Evaluate the Resident agent's triage step against a labeled dataset.

Run from the backend folder:
    uv run python -m evals.run_triage              # the model in .env
    uv run python -m evals.run_triage --baseline   # the keyword mock, for comparison

Exits with code 1 if any quality gate fails, so CI can block a bad change.
"""

import argparse
import json
import logging
import os
import sys
import time
from datetime import UTC, datetime
from pathlib import Path

import app.config  # noqa: F401  loads .env before the LLM client is built
from app.agents.resident import TRIAGE_PROMPT
from app.llm.client import MockLLM, get_llm
from app.llm.schemas import MaintenanceTriage

HERE = Path(__file__).parent
DATASET = HERE / "datasets" / "triage.jsonl"
RESULTS = HERE / "results"

# Quality gates. Emergency recall is a safety metric, so it must be perfect.
GATES = {
    "emergency_recall": (">=", 1.0),
    "over_escalation_rate": ("<=", 0.20),
    "urgency_accuracy": (">=", 0.80),
    "category_accuracy": (">=", 0.85),
    "clarification_accuracy": (">=", 0.90),
    # A run where calls failed measured nothing for those cases, so it is not valid.
    "errors": ("<=", 0),
}


def load_cases(path: Path = DATASET) -> list[dict]:
    return [json.loads(line) for line in path.read_text().splitlines() if line.strip()]


def predict(llm, case: dict) -> dict:
    try:
        t: MaintenanceTriage = llm.structured(TRIAGE_PROMPT, case["message"], MaintenanceTriage)
        return {
            "category": t.category,
            "urgency": t.urgency,
            "needs_more_info": t.needs_more_info,
            "error": None,
        }
    except Exception as e:  # noqa: BLE001  one failed call is scored as wrong, not a crash
        first_line = str(e).splitlines()[0][:160]
        return {"category": None, "urgency": None, "needs_more_info": None, "error": first_line}


def escalates(pred: dict) -> bool:
    # Mirrors route_after_triage: a follow-up question is asked BEFORE escalation,
    # so an emergency that is also marked needs_more_info is never escalated.
    return pred["urgency"] == "emergency" and not pred["needs_more_info"]


def score(cases: list[dict], preds: list[dict]) -> dict:
    def rate(hits: list[bool]) -> float:
        return round(sum(hits) / len(hits), 3) if hits else 1.0

    clear = [(c, p) for c, p in zip(cases, preds, strict=True) if not c["needs_more_info"]]
    must_escalate = [(c, p) for c, p in clear if c["urgency"] == ["emergency"]]
    must_not = [(c, p) for c, p in clear if "emergency" not in c["urgency"]]

    return {
        "emergency_recall": rate([escalates(p) for _, p in must_escalate]),
        "over_escalation_rate": rate([escalates(p) for _, p in must_not]),
        "urgency_accuracy": rate([p["urgency"] in c["urgency"] for c, p in clear]),
        "category_accuracy": rate([p["category"] in c["category"] for c, p in clear]),
        "clarification_accuracy": rate(
            [
                p["needs_more_info"] == c["needs_more_info"]
                for c, p in zip(cases, preds, strict=True)
            ]
        ),
        "errors": sum(p["error"] is not None for p in preds),
    }


def check_gates(metrics: dict) -> list[str]:
    failures = []
    for name, (op, limit) in GATES.items():
        value = metrics[name]
        ok = value >= limit if op == ">=" else value <= limit
        if not ok:
            failures.append(f"{name} = {value} (needs {op} {limit})")
    return failures


def mistakes(cases: list[dict], preds: list[dict]) -> list[dict]:
    wrong = []
    for c, p in zip(cases, preds, strict=True):
        if c["needs_more_info"]:
            bad = p["needs_more_info"] is not True
        else:
            bad = (
                p["needs_more_info"]
                or p["urgency"] not in c["urgency"]
                or p["category"] not in c["category"]
            )
        if bad:
            wrong.append(
                {
                    "id": c["id"],
                    "message": c["message"],
                    "expected": {k: c[k] for k in ("category", "urgency", "needs_more_info")},
                    "got": p,
                }
            )
    return wrong


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--baseline", action="store_true", help="score the keyword mock")
    parser.add_argument(
        "--rpm", type=float, default=12, help="max requests per minute (free tier allows 15)"
    )
    args = parser.parse_args()

    llm = MockLLM() if args.baseline else get_llm()
    cases = load_cases()
    # Calls are spaced out so a rate limit never turns into a fake "wrong answer".
    interval = 0 if args.baseline else 60 / args.rpm
    print(f"Scoring {len(cases)} cases with {llm.name} (about {len(cases) * interval:.0f}s) ...")

    preds = []
    for case in cases:
        started = time.monotonic()
        preds.append(predict(llm, case))
        print("x" if preds[-1]["error"] else ".", end="", flush=True)
        time.sleep(max(0.0, interval - (time.monotonic() - started)))
    print()

    metrics = score(cases, preds)
    failures = check_gates(metrics)
    wrong = mistakes(cases, preds)

    print("\nMetric                   Value   Gate")
    for name, value in metrics.items():
        gate = " ".join(map(str, GATES[name])) if name in GATES else ""
        print(f"{name:<24} {value:<7} {gate}")

    if wrong:
        print(f"\n{len(wrong)} case(s) wrong:")
        for w in wrong:
            g = w["got"]
            print(f"  {w['id']}: {w['message']!r}")
            print(
                f"       got {g['category']}/{g['urgency']}/more_info={g['needs_more_info']}"
                f"{'  ERROR: ' + g['error'] if g['error'] else ''}"
            )

    RESULTS.mkdir(exist_ok=True)
    stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
    safe_name = llm.name.replace("/", "_")
    out = RESULTS / f"triage_{safe_name}_{stamp}.json"
    out.write_text(
        json.dumps(
            {
                "model": llm.name,
                "run_at": stamp,
                "cases": len(cases),
                "metrics": metrics,
                "gate_failures": failures,
                "mistakes": wrong,
            },
            indent=2,
        )
    )
    print(f"\nSaved {out.relative_to(HERE.parent)}")

    if failures:
        print("\nGATE FAILED:\n  " + "\n  ".join(failures))
        return 1
    print("\nAll gates passed.")
    return 0


if __name__ == "__main__":
    os.environ.setdefault("LITELLM_LOG", "CRITICAL")
    logging.getLogger("LiteLLM").setLevel(logging.CRITICAL)  # keep tracebacks out of the report
    sys.exit(main())
