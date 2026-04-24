---
title: Customer Support RAG
emoji: 💬
colorFrom: blue
colorTo: purple
sdk: streamlit
sdk_version: 1.56.0
app_file: app.py
pinned: false
python_version: "3.11"
license: mit
---

# Customer Support RAG Assistant

A retrieval-augmented customer support chat built with **Streamlit + OpenAI
function calling + FAISS**. Answers product questions from a document
knowledge base with inline citations, and opens support tickets in GitHub
Issues when it can't help.

> Built as a midterm / capstone project.

## Features

- 💬 Streamlit web chat with persistent conversation history.
- 📚 RAG over PDF / Markdown / text documents indexed in FAISS.
- 📎 Inline citations — every fact shows `(Source: <file>, page <n>)`.
- 🛠 Function calling with two tools:
  - `search_knowledge_base(query)` — vector search over the corpus.
  - `create_support_ticket(name, email, summary, description)` — opens a GitHub Issue.
- 🏢 Company-aware system prompt (name, phone, email).
- 🎯 Suggests ticket creation when knowledge base is insufficient.

## Stack

| Layer | Choice |
| --- | --- |
| LLM | Google Gemini `gemini-2.0-flash` (free tier, via OpenAI-compatible API) |
| Embeddings | Google Gemini `text-embedding-004` (free tier) |
| Vector store | FAISS (`IndexFlatIP`, cosine via L2 normalization) |
| PDF parsing | `pypdf` |
| UI | Streamlit |
| Ticket tracker | GitHub Issues (via `PyGithub`) |
| Hosting | HuggingFace Spaces (Streamlit SDK) |

## Project layout

```
.
├── app.py                 # Streamlit entry point
├── config.py              # Env-driven configuration
├── rag/
│   ├── ingest.py          # Build FAISS index from data/
│   ├── retriever.py       # Vector search
│   └── prompts.py         # System prompt (company info)
├── tools/
│   ├── schemas.py         # OpenAI tool JSON schemas
│   ├── knowledge_base.py  # search_knowledge_base tool
│   └── tickets.py         # create_support_ticket tool (GitHub Issues)
├── data/                  # PDFs + md + txt documents
├── vectorstore/           # Built FAISS index + metadata (generated)
├── requirements.txt
├── runtime.txt
├── .python-version
└── .env.example
```

## Local setup

### 1. Install dependencies

```bash
python -m venv .venv
# Windows
.venv\Scripts\activate
# macOS/Linux
source .venv/bin/activate

pip install -r requirements.txt
```

### 2. Configure environment

Copy `.env.example` to `.env` and fill in:

- `OPENAI_API_KEY` — **Google Gemini API key** (free, no credit card): get one at https://aistudio.google.com/apikey
- `OPENAI_BASE_URL` — defaults to Gemini's OpenAI-compatible endpoint.
- `CHAT_MODEL` / `EMBED_MODEL` — default to Gemini models; change to switch providers.
- `GITHUB_TOKEN` — Personal Access Token with `repo` scope.
- `GITHUB_REPO` — e.g. `your-user/support-tickets` (create an empty repo to receive issues).
- `COMPANY_NAME`, `COMPANY_PHONE`, `COMPANY_EMAIL` — shown to users and the LLM.

### 3. Add documents

Place at least 3 documents in `data/` (2+ PDFs, 1 PDF with 400+ pages).
See [data/README.md](data/README.md) for recommendations.

### 4. Build the vector index

```bash
python -m rag.ingest
```

This creates `vectorstore/index.faiss` + `vectorstore/metadata.json`.

### 5. Run the app

```bash
streamlit run app.py
```

Open http://localhost:8501.

## Deploy to HuggingFace Spaces

1. Create a new **Streamlit** Space.
2. Add Space **Secrets** (Settings → Variables and secrets):
   - `OPENAI_API_KEY`
   - `GITHUB_TOKEN`
   - `GITHUB_REPO`
   - (optional) `COMPANY_NAME`, `COMPANY_PHONE`, `COMPANY_EMAIL`
3. Push this repository to the Space's git remote. The YAML frontmatter at
   the top of this README configures the Space automatically.
4. **Important:** commit the `vectorstore/` folder produced by step 4 above
   so the Space does not need to re-embed on every cold start. If it is
   missing, the app will prompt you to build it at first launch (you must
   allow outbound OpenAI calls).

## How the agent works

1. User message → the LLM (`gpt-4o-mini`) is invoked with the full
   conversation, the system prompt, and the two tools.
2. For any factual question, the model calls `search_knowledge_base` with
   a focused query. FAISS returns the top-5 most similar chunks (with
   filename + page).
3. The model reads the returned context and answers with inline
   `(Source: file.pdf, page N)` citations.
4. If no chunk is relevant, the model apologizes and offers to open a
   ticket. Once the user provides name / email / summary / description,
   the model calls `create_support_ticket`, which creates a GitHub Issue
   and returns the URL.
5. History is kept in `st.session_state` and re-sent each turn, so the
   assistant remembers prior context within a session.

## Rubric mapping

| Requirement | Where it lives |
| --- | --- |
| Web chat Q&A over datasource | [app.py](app.py), [rag/retriever.py](rag/retriever.py) |
| Suggest ticket when not found | [rag/prompts.py](rag/prompts.py) system rule #3 |
| User can request a ticket | [rag/prompts.py](rag/prompts.py) system rule #4 |
| Ticket fields: name, email, summary, description | [tools/schemas.py](tools/schemas.py) |
| Ticket pushed to issue tracker | [tools/tickets.py](tools/tickets.py) (GitHub) |
| Citations with file + page | [rag/retriever.py](rag/retriever.py) `format_context`, system rule #2 |
| Conversation history | [app.py](app.py) `st.session_state.llm_messages` |
| Company info baked into AI | [rag/prompts.py](rag/prompts.py), [data/company_info.md](data/company_info.md) |
| ≥ 3 docs, 2+ PDFs, 1× 400+ pages | `data/` folder |
| Python + pinned deps | [requirements.txt](requirements.txt), [runtime.txt](runtime.txt) |
| Vector storage | FAISS |
| Function calling | [tools/schemas.py](tools/schemas.py) + dispatcher in [app.py](app.py) |
| Streamlit/Gradio UI | Streamlit ([app.py](app.py)) |
| HuggingFace Spaces hosting | YAML frontmatter at top of this README |
