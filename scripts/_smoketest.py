"""Quick smoke test — verifies all modules import cleanly."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from config import CHAT_MODEL, EMBED_MODEL, OPENAI_BASE_URL  # noqa
from rag.ingest import collect_chunks  # noqa
from rag.prompts import SYSTEM_PROMPT
from rag.retriever import Retriever, format_context  # noqa
from tools.knowledge_base import search_knowledge_base  # noqa
from tools.schemas import TOOLS
from tools.tickets import _looks_like_email, create_support_ticket  # noqa

print(f"all imports OK")
print(f"  TOOLS: {len(TOOLS)} function(s) — {[t['function']['name'] for t in TOOLS]}")
print(f"  SYSTEM_PROMPT: {len(SYSTEM_PROMPT)} chars")
print(f"  CHAT_MODEL: {CHAT_MODEL}")
print(f"  EMBED_MODEL: {EMBED_MODEL}")
print(f"  BASE_URL: {OPENAI_BASE_URL}")
print(f"  email 'valid@test.com' -> {_looks_like_email('valid@test.com')}")
print(f"  email 'invalid' -> {_looks_like_email('invalid')}")
