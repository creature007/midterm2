# Data folder

Drop your source documents here. Supported: `.pdf`, `.md`, `.txt`.

## Rubric (must be satisfied before submission)
- ≥ 3 documents total
- ≥ 2 documents are PDF
- ≥ 1 PDF has 400 or more pages

## Files shipped in this repo
- `company_info.md` — short company overview (counts as 1 document).

## What to add
Add the remaining documents yourself. Recommended free sources for the
400+ page PDF:

1. **Toyota Hilux Owner's Manual** — download from Toyota's regional site
   (e.g. https://www.toyota.com.au/hilux and go to Owner's Resources).
2. **Python 3 language reference (PDF)** — https://docs.python.org/3/download.html
   (the "A4 PDF" bundle contains several 400+ page documents).
3. **Kubernetes concepts PDF** — https://kubernetes.io/docs/concepts/
   (export a PDF via any online tool) or any large product manual you own.

After adding files, rebuild the index:

```bash
python -m rag.ingest
```
