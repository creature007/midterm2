# Deployment guide — HuggingFace Spaces

End-to-end walkthrough from a clean checkout to a live public app.

## 0. Prerequisites

- Python 3.11+ and `pip` installed locally (already done).
- `.env` filled with a valid Gemini API key, GitHub token, and repo.
- At least 3 documents in `data/` (2 PDFs, 1 with 400+ pages). Already set up.

## 1. Build the vector index locally

```powershell
.\.venv\Scripts\python.exe -m scripts.preflight
.\.venv\Scripts\python.exe -m rag.ingest
```

Expected output: `vectorstore/index.faiss` and `vectorstore/metadata.json` are
created. This takes ~1 minute with Gemini free tier.

## 2. Smoke-test the app locally

```powershell
.\.venv\Scripts\streamlit.exe run app.py
```

Open http://localhost:8501 and verify:

- Sidebar shows 3 documents with the correct page counts.
- The sample questions work end-to-end.
- Asking "What is a Python dictionary?" returns an answer with a
  `(Source: python_library_reference.pdf, page N)` citation.
- Asking to open a ticket goes through name -> email -> summary ->
  description, then creates a real GitHub issue at
  https://github.com/creature007/midterm2/issues.

If all three pass, move to deployment.

## 3. Create a HuggingFace Space

1. Log in to https://huggingface.co.
2. Click **"New Space"**: https://huggingface.co/new-space
3. Fields:
   - **Space name**: `midterm2-support-rag` (or your choice).
   - **License**: `mit`.
   - **SDK**: **Streamlit**.
   - **Space hardware**: `CPU basic` (free).
   - **Visibility**: Public is fine.
4. Click **Create Space**. Note the URL, e.g.
   `https://huggingface.co/spaces/<username>/midterm2-support-rag`.

## 4. Add Space secrets

In the Space page, go to **Settings** -> **Variables and secrets** ->
**New secret**. Add these **as Secrets** (not Variables):

| Name | Value |
| --- | --- |
| `OPENAI_API_KEY` | your Gemini API key |
| `GITHUB_TOKEN` | your GitHub PAT |
| `GITHUB_REPO` | `creature007/midterm2` |

Optional (variables, not secrets):

| Name | Value |
| --- | --- |
| `OPENAI_BASE_URL` | `https://generativelanguage.googleapis.com/v1beta/openai/` |
| `CHAT_MODEL` | `gemini-2.0-flash` |
| `EMBED_MODEL` | `text-embedding-004` |
| `COMPANY_NAME` | `TechSupport LLC` |
| `COMPANY_PHONE` | `+998 90 123 45 67` |
| `COMPANY_EMAIL` | `support@techsupport.uz` |

## 5. Push the code to the Space

The Space is a git repo. Clone it, copy our files in, commit, push.

```powershell
# pick a path OUTSIDE the project — we are cloning a separate repo
cd C:\Users\user\Desktop
git clone https://huggingface.co/spaces/<your-hf-username>/midterm2-support-rag
cd midterm2-support-rag

# copy everything except .env (Secrets handle credentials) and .venv
Copy-Item -Recurse -Force ..\midterm2\app.py, ..\midterm2\config.py, `
  ..\midterm2\requirements.txt, ..\midterm2\runtime.txt, `
  ..\midterm2\.python-version, ..\midterm2\.gitignore, `
  ..\midterm2\README.md, ..\midterm2\DEPLOY.md, `
  ..\midterm2\rag, ..\midterm2\tools, ..\midterm2\scripts, `
  ..\midterm2\data, ..\midterm2\vectorstore .

git add .
git commit -m "Initial RAG support bot"
git push
```

HuggingFace will log you in via token the first time; follow the prompt.
Your Space will start building. Build logs are on the Space page under
the **Logs** tab.

## 6. First-time Space boot

Because we committed `vectorstore/`, the app does not call the embeddings
API at startup. It loads the index from disk, connects to Gemini only
when a user sends a message. Cold start is ~20 seconds.

If you ever skip step 5's `vectorstore/` copy, the app will show a
"Build index now" button at first run — clicking it embeds the whole
corpus on the Space (slow, costs Gemini daily tokens).

## 7. Verify the live app

Open the Space URL. The three smoke tests from step 2 should all pass.
Confirm at https://github.com/creature007/midterm2/issues that a new
ticket was created.

## 8. Keep the Space updated

After any code change locally:

```powershell
cd C:\Users\user\Desktop\midterm2-support-rag
# copy changed files from ..\midterm2\
git add -A
git commit -m "<what changed>"
git push
```

The Space rebuilds automatically.

## Troubleshooting

| Symptom | Fix |
| --- | --- |
| "API key not valid" | Check the `OPENAI_API_KEY` secret value in Space settings; it must be a Gemini key from aistudio.google.com. |
| "quota exceeded" | Either wait 24h (Gemini limits reset) or trim `MAX_PAGES_PER_PDF`. |
| "Failed to create ticket" | Verify `GITHUB_TOKEN` has `repo` scope and that `GITHUB_REPO` points to a repo you own. |
| Index not loading | Confirm `vectorstore/index.faiss` exists in the Space repo. Pre-build locally if missing. |
