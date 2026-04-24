"""Print corpus stats without embedding (to verify trim + token cost)."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from rag.ingest import collect_chunks

chunks = collect_chunks()
print(f"Total chunks: {len(chunks)}")

sources: dict[str, dict] = {}
for c in chunks:
    entry = sources.setdefault(c.source, {"n": 0, "max_page": 0})
    entry["n"] += 1
    if c.page:
        entry["max_page"] = max(entry["max_page"], c.page)

for s, info in sources.items():
    pages = f", max page {info['max_page']}" if info["max_page"] else ""
    print(f"  - {s}: {info['n']} chunks{pages}")

total_chars = sum(len(c.text) for c in chunks)
approx_tokens = total_chars // 4
print()
print(f"Total chars:          {total_chars:>10,}")
print(f"Approx tokens (/4):   {approx_tokens:>10,}")
print(f"Gemini daily limit:   {2_000_000:>10,}")
print(f"Fits in daily limit?  {'YES' if approx_tokens < 2_000_000 else 'NO'}")
