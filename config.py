import os
from dotenv import load_dotenv

load_dotenv()

# --- LLM / embeddings ---
# We use the OpenAI SDK against Google Gemini's OpenAI-compatible endpoint.
# This keeps the code provider-agnostic and lets us swap back to OpenAI by
# changing OPENAI_BASE_URL + OPENAI_API_KEY + model names.
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
OPENAI_BASE_URL = os.getenv(
    "OPENAI_BASE_URL",
    "https://generativelanguage.googleapis.com/v1beta/openai/",
)
CHAT_MODEL = os.getenv("CHAT_MODEL", "gemini-2.0-flash")
EMBED_MODEL = os.getenv("EMBED_MODEL", "text-embedding-004")

# --- Issue tracker (GitHub Issues) ---
GITHUB_TOKEN = os.getenv("GITHUB_TOKEN", "")
GITHUB_REPO = os.getenv("GITHUB_REPO", "")

# --- Company identity ---
COMPANY_NAME = os.getenv("COMPANY_NAME", "TechSupport LLC")
COMPANY_PHONE = os.getenv("COMPANY_PHONE", "+998 90 123 45 67")
COMPANY_EMAIL = os.getenv("COMPANY_EMAIL", "support@techsupport.uz")

# --- Paths ---
DATA_DIR = "data"
VECTORSTORE_DIR = "vectorstore"
INDEX_PATH = os.path.join(VECTORSTORE_DIR, "index.faiss")
META_PATH = os.path.join(VECTORSTORE_DIR, "metadata.json")

# --- Retrieval / chunking ---
CHUNK_SIZE = 900
CHUNK_OVERLAP = 150
TOP_K = 5

# --- Ingestion limits (tuned to stay inside Gemini free tier) ---
# text-embedding-004 free tier: 2M tokens/day. Trimming very large PDFs keeps
# us well under that so the ingest completes in one shot.
MAX_PAGES_PER_PDF = int(os.getenv("MAX_PAGES_PER_PDF", "500"))
EMBED_BATCH_SIZE = int(os.getenv("EMBED_BATCH_SIZE", "50"))

# --- Conversation ---
MAX_TURNS_IN_TICKET = 6  # how many recent messages to attach when opening a ticket
