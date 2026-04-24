from __future__ import annotations

import json
import os

import faiss
import numpy as np
from openai import OpenAI

from config import (
    EMBED_MODEL,
    INDEX_PATH,
    META_PATH,
    OPENAI_API_KEY,
    OPENAI_BASE_URL,
    TOP_K,
)


class Retriever:
    def __init__(self) -> None:
        self.client = OpenAI(api_key=OPENAI_API_KEY, base_url=OPENAI_BASE_URL)
        self._index = None
        self._meta: list[dict] | None = None

    def _ensure_loaded(self) -> None:
        if self._index is not None:
            return
        if not os.path.exists(INDEX_PATH) or not os.path.exists(META_PATH):
            raise FileNotFoundError(
                f"Vector index not found. Run `python -m rag.ingest` first."
            )
        self._index = faiss.read_index(INDEX_PATH)
        with open(META_PATH, "r", encoding="utf-8") as f:
            self._meta = json.load(f)

    def search(self, query: str, k: int = TOP_K) -> list[dict]:
        self._ensure_loaded()
        assert self._index is not None and self._meta is not None
        resp = self.client.embeddings.create(model=EMBED_MODEL, input=[query])
        vec = np.array([resp.data[0].embedding], dtype=np.float32)
        faiss.normalize_L2(vec)
        scores, idxs = self._index.search(vec, k)
        out: list[dict] = []
        for score, idx in zip(scores[0], idxs[0]):
            if idx < 0:
                continue
            item = self._meta[idx]
            out.append(
                {
                    "text": item["text"],
                    "source": item["source"],
                    "page": item.get("page"),
                    "score": float(score),
                }
            )
        return out


def format_context(results: list[dict]) -> str:
    if not results:
        return "No relevant passages were found in the knowledge base."
    parts = []
    for i, r in enumerate(results, 1):
        loc = r["source"]
        if r.get("page"):
            loc += f", page {r['page']}"
        parts.append(f"[Result {i} — {loc}]\n{r['text']}")
    return "\n\n".join(parts)
