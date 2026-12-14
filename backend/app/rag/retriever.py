"""Retrieval for RAG: find the policy sections that answer a question.

Steps:
  1. Load the policy documents (markdown files).
  2. Chunk them: each "## section" becomes one searchable piece.
  3. Index the chunks with BM25, a classic keyword-ranking algorithm.
  4. search(question) returns the best-matching chunks with their source,
     so the agent can quote them and cite where the answer came from.
"""

import re
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

from rank_bm25 import BM25Okapi

POLICY_DIR = Path(__file__).resolve().parent.parent / "data" / "policies"

STOPWORDS = {
    "a",
    "an",
    "the",
    "is",
    "are",
    "do",
    "does",
    "can",
    "i",
    "you",
    "my",
    "we",
    "of",
    "to",
    "in",
    "on",
    "for",
    "and",
    "or",
    "what",
    "how",
    "much",
    "many",
    "there",
    "it",
    "be",
    "if",
    "with",
    "your",
    "at",
    "have",
    "any",
    "me",
    "about",
}


@dataclass
class Chunk:
    source: str  # file name, e.g. "pets.md"
    section: str  # section heading, e.g. "Pet fees"
    text: str

    @property
    def citation(self) -> str:
        return f"{self.source} > {self.section}"


def tokenize(text: str) -> list[str]:
    words = re.findall(r"[a-z0-9]+", text.lower())
    return [w.rstrip("s") if len(w) > 3 else w for w in words if w not in STOPWORDS]


def load_chunks(policy_dir: Path = POLICY_DIR) -> list[Chunk]:
    chunks = []
    for path in sorted(policy_dir.glob("*.md")):
        for part in path.read_text().split("\n## ")[1:]:  # skip the "# Title" line
            heading, _, body = part.partition("\n")
            chunks.append(
                Chunk(source=path.name, section=heading.strip(), text=" ".join(body.split()))
            )
    return chunks


class PolicyRetriever:
    def __init__(self, chunks: list[Chunk]):
        self.chunks = chunks
        # Section headings are included in the indexed text: they are strong signals.
        self.index = BM25Okapi([tokenize(f"{c.section} {c.text}") for c in chunks])

    def search(self, query: str, k: int = 3) -> list[tuple[Chunk, float]]:
        scores = self.index.get_scores(tokenize(query))
        ranked = sorted(zip(self.chunks, scores, strict=True), key=lambda p: p[1], reverse=True)
        return [(chunk, float(score)) for chunk, score in ranked[:k] if score > 0]


@lru_cache(maxsize=1)
def get_retriever() -> PolicyRetriever:
    """Build the index once and reuse it."""
    return PolicyRetriever(load_chunks())
