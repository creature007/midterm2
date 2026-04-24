"""Ingest documents from data/ into a FAISS vector store.

Supported formats: .pdf, .md, .txt
Run:  python -m rag.ingest
"""
from __future__ import annotations

import glob
import json
import os
import time
from dataclasses import asdict, dataclass

import faiss
import numpy as np
from openai import OpenAI
from pypdf import PdfReader

from config import (
    CHUNK_OVERLAP,
    CHUNK_SIZE,
    DATA_DIR,
    EMBED_BATCH_SIZE,
    EMBED_MODEL,
    INDEX_PATH,
    MAX_PAGES_PER_PDF,
    META_PATH,
    OPENAI_API_KEY,
    OPENAI_BASE_URL,
    VECTORSTORE_DIR,
)


@dataclass
class Chunk:
    text: str
    source: str
    page: int | None


def read_pdf(path: str, max_pages: int | None = None) -> list[tuple[str, int]]:
    reader = PdfReader(path)
    total = len(reader.pages)
    limit = total if max_pages is None else min(total, max_pages)
    pages: list[tuple[str, int]] = []
    for i in range(limit):
        try:
            text = reader.pages[i].extract_text() or ""
        except Exception:
            text = ""
        if text.strip():
            pages.append((text, i + 1))
    if max_pages and total > max_pages:
        print(
            f"[ingest]   note: {os.path.basename(path)} has {total} pages, "
            f"trimmed to first {max_pages} (MAX_PAGES_PER_PDF)."
        )
    return pages


def read_text_file(path: str) -> str:
    with open(path, "r", encoding="utf-8") as f:
        return f.read()


def split_text(text: str, chunk_size: int, overlap: int) -> list[str]:
    text = text.strip()
    if not text:
        return []
    chunks: list[str] = []
    i = 0
    n = len(text)
    while i < n:
        end = min(i + chunk_size, n)
        if end < n:
            boundary = text.rfind(". ", i, end)
            if boundary > i + chunk_size // 2:
                end = boundary + 1
        part = text[i:end].strip()
        if part:
            chunks.append(part)
        if end == n:
            break
        i = max(end - overlap, i + 1)
    return chunks


def collect_chunks() -> list[Chunk]:
    chunks: list[Chunk] = []
    patterns = ("*.pdf", "*.md", "*.txt")
    files: list[str] = []
    for pat in patterns:
        files.extend(glob.glob(os.path.join(DATA_DIR, pat)))
    # Skip README files — they are instructions, not knowledge.
    files = sorted(
        f for f in set(files)
        if os.path.basename(f).lower() != "readme.md"
    )

    for path in files:
        fname = os.path.basename(path)
        if path.lower().endswith(".pdf"):
            for page_text, page_num in read_pdf(path, max_pages=MAX_PAGES_PER_PDF):
                for part in split_text(page_text, CHUNK_SIZE, CHUNK_OVERLAP):
                    chunks.append(Chunk(text=part, source=fname, page=page_num))
        else:
            text = read_text_file(path)
            for part in split_text(text, CHUNK_SIZE, CHUNK_OVERLAP):
                chunks.append(Chunk(text=part, source=fname, page=None))
    return chunks


def embed_batch_with_retry(
    client: OpenAI,
    texts: list[str],
    attempts: int = 4,
) -> np.ndarray:
    """Call the embeddings endpoint with exponential backoff on transient errors."""
    for attempt in range(attempts):
        try:
            resp = client.embeddings.create(model=EMBED_MODEL, input=texts)
            return np.array([d.embedding for d in resp.data], dtype=np.float32)
        except Exception as exc:
            if attempt == attempts - 1:
                raise
            wait = 2 ** attempt
            print(
                f"[ingest]   embed error ({exc.__class__.__name__}): retrying in {wait}s..."
            )
            time.sleep(wait)
    raise RuntimeError("unreachable")


def build_index() -> int:
    os.makedirs(VECTORSTORE_DIR, exist_ok=True)
    chunks = collect_chunks()
    if not chunks:
        raise RuntimeError(
            f"No source documents found in '{DATA_DIR}/'. "
            f"Add .pdf / .md / .txt files and rerun."
        )

    # Report corpus composition so the user can sanity-check it.
    counts: dict[str, int] = {}
    for c in chunks:
        counts[c.source] = counts.get(c.source, 0) + 1
    print(f"[ingest] Collected {len(chunks)} chunks from {len(counts)} documents:")
    for source, n in sorted(counts.items(), key=lambda kv: -kv[1]):
        print(f"[ingest]   - {source}: {n} chunks")

    client = OpenAI(api_key=OPENAI_API_KEY, base_url=OPENAI_BASE_URL)

    all_vecs: list[np.ndarray] = []
    total = len(chunks)
    started = time.time()
    for i in range(0, total, EMBED_BATCH_SIZE):
        batch = chunks[i : i + EMBED_BATCH_SIZE]
        vecs = embed_batch_with_retry(client, [c.text for c in batch])
        all_vecs.append(vecs)
        done = i + len(batch)
        pct = (done / total) * 100
        elapsed = time.time() - started
        eta = (elapsed / done) * (total - done) if done else 0
        print(
            f"[ingest]   embedded {done:>5}/{total} "
            f"({pct:5.1f}%)  eta {eta:4.0f}s"
        )

    matrix = np.vstack(all_vecs).astype(np.float32)
    faiss.normalize_L2(matrix)
    dim = matrix.shape[1]
    index = faiss.IndexFlatIP(dim)
    index.add(matrix)

    faiss.write_index(index, INDEX_PATH)
    with open(META_PATH, "w", encoding="utf-8") as f:
        json.dump([asdict(c) for c in chunks], f, ensure_ascii=False)

    print(
        f"[ingest] Done in {time.time() - started:.1f}s. "
        f"Wrote {INDEX_PATH} (dim={dim}) and {META_PATH}."
    )
    return len(chunks)


if __name__ == "__main__":
    build_index()
