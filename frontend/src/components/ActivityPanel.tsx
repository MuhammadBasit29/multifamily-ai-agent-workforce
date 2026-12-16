"use client";

import type { AgentEvent } from "@/lib/types";

// Each agent keeps its color from the home page, so you can see who did what.
const AGENT_DOT: Record<string, string> = {
  leasing: "bg-leasing",
  resident: "bg-resident",
  facilities: "bg-facilities",
};

const STEP_LABEL: Record<string, string> = {
  classification: "Classified the request",
  guardrail: "Guardrail",
  tool_call: "Used a tool",
  handoff: "Handed off to another agent",
  message: "Replied",
};

function summarize(event: AgentEvent): string {
  const d = event.detail;
  if (event.type === "classification") return `${d.category}, ${d.urgency}`;
  if (event.type === "handoff") return `To ${d.to}: ${d.confirmed ? "confirmed" : "not confirmed"}`;
  if (event.name === "book_tech_slot" && d.start) return `${d.technician ?? d.task ?? ""} at ${d.start}`;
  if (event.type === "guardrail" && d.reason) return String(d.reason);
  const keys = Object.keys(d);
  if (keys.length === 0) return "";
  return keys.slice(0, 3).map((k) => `${k}: ${JSON.stringify(d[k])}`).join(", ");
}

export function ActivityPanel({ events, busy }: { events: AgentEvent[]; busy: boolean }) {
  return (
    <aside className="flex h-full min-h-64 flex-col rounded-lg bg-ink text-paper">
      <header className="flex items-center justify-between px-5 py-4">
        <h2 className="font-display text-xl font-semibold">What the agents did</h2>
        <span data-testid="activity-status" className="flex items-center gap-2 text-sm text-paper/70">
          <span className={`h-2 w-2 rounded-full ${busy ? "bg-window" : "bg-paper/30"}`} />
          {busy ? "Working" : "Idle"}
        </span>
      </header>

      <ol data-testid="activity-list" className="flex-1 overflow-y-auto px-5 pb-5">
        {events.length === 0 && (
          <li className="text-sm leading-relaxed text-paper/60">
            Send a message or start a unit turn. Every step appears here as it happens: how the
            request was classified, which guardrails ran, which tools were called, and any
            handoff between agents.
          </li>
        )}
        {events.map((event, i) => {
          const guard = event.type === "guardrail";
          return (
            <li
              key={i}
              data-testid={`activity-event-${event.type}`}
              className="relative border-l border-paper/15 pb-4 pl-5 last:pb-0"
            >
              <span
                className={`absolute -left-[5px] top-1.5 h-2.5 w-2.5 rounded-full ${
                  guard ? "bg-guard" : (AGENT_DOT[event.agent] ?? "bg-paper/50")
                }`}
              />
              <p className="text-sm">
                <span className="font-semibold capitalize">{event.agent}</span>
                <span className="text-paper/60"> {STEP_LABEL[event.type] ?? event.type}</span>
              </p>
              <p data-testid="activity-event-name" className="text-sm text-window">{event.name}</p>
              {summarize(event) && (
                <p className="truncate text-xs text-paper/55" title={JSON.stringify(event.detail)}>
                  {summarize(event)}
                </p>
              )}
            </li>
          );
        })}
      </ol>
    </aside>
  );
}