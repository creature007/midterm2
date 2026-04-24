"""Streamlit chat app for RAG customer support with function calling."""
from __future__ import annotations

import glob
import json
import os

import streamlit as st
from openai import OpenAI

from config import (
    CHAT_MODEL,
    COMPANY_EMAIL,
    COMPANY_NAME,
    COMPANY_PHONE,
    DATA_DIR,
    INDEX_PATH,
    MAX_TURNS_IN_TICKET,
    META_PATH,
    OPENAI_API_KEY,
    OPENAI_BASE_URL,
)
from rag.prompts import SYSTEM_PROMPT
from tools.knowledge_base import search_knowledge_base
from tools.schemas import TOOLS
from tools.tickets import create_support_ticket

# ---------------- Page config ----------------
st.set_page_config(
    page_title=f"{COMPANY_NAME} — Support",
    page_icon="💬",
    layout="centered",
)
st.title(f"💬 {COMPANY_NAME} — Customer Support")
st.caption("Ask product questions or open a support ticket.")


# ---------------- State ----------------
def _reset_state() -> None:
    st.session_state.messages = []
    st.session_state.llm_messages = [{"role": "system", "content": SYSTEM_PROMPT}]
    st.session_state.last_sources = []
    st.session_state.last_tools = []


if "messages" not in st.session_state:
    _reset_state()


# ---------------- Client ----------------
_PLACEHOLDER_KEYS = {"", "your-gemini-api-key", "your-gemini-api-key-here", "sk-..."}


@st.cache_resource
def get_client() -> OpenAI:
    key = (OPENAI_API_KEY or "").strip().lower()
    if key in _PLACEHOLDER_KEYS or key.startswith("your-"):
        st.error(
            "`OPENAI_API_KEY` is missing or still a placeholder. "
            "Set it to a real Gemini API key in the `.env` file (locally) "
            "or as a Space Secret (on HuggingFace), then reload."
        )
        st.info(
            "Get a free Gemini key at https://aistudio.google.com/apikey — "
            "no credit card required."
        )
        st.stop()
    return OpenAI(api_key=OPENAI_API_KEY, base_url=OPENAI_BASE_URL)


# ---------------- Knowledge base health ----------------
def _ensure_index_or_block() -> None:
    if os.path.exists(INDEX_PATH):
        return
    st.warning(
        "Knowledge base index not found. Either commit a prebuilt "
        "`vectorstore/` folder to the repository, or click the button "
        "below to build it now (requires a valid API key and documents "
        "in `data/`)."
    )
    if st.button("🛠 Build index now"):
        with st.spinner("Building vector index — this may take a minute..."):
            from rag.ingest import build_index

            n = build_index()
        st.success(f"Index built from {n} chunks.")
        st.rerun()
    st.stop()


_ensure_index_or_block()


# ---------------- Sidebar: knowledge base + controls ----------------
@st.cache_data(show_spinner=False)
def _kb_summary() -> dict:
    """Read the metadata file once, group by source, return counts + pages."""
    if not os.path.exists(META_PATH):
        return {}
    with open(META_PATH, "r", encoding="utf-8") as f:
        meta = json.load(f)
    summary: dict[str, dict] = {}
    for item in meta:
        src = item["source"]
        entry = summary.setdefault(src, {"chunks": 0, "max_page": 0})
        entry["chunks"] += 1
        if item.get("page"):
            entry["max_page"] = max(entry["max_page"], int(item["page"]))
    return summary


with st.sidebar:
    st.header("About")
    st.markdown(f"**{COMPANY_NAME}** AI support assistant.")
    st.markdown(f"📞 {COMPANY_PHONE}")
    st.markdown(f"✉️ {COMPANY_EMAIL}")

    st.divider()
    st.subheader("📚 Knowledge base")
    summary = _kb_summary()
    if summary:
        total_chunks = sum(s["chunks"] for s in summary.values())
        st.caption(f"{len(summary)} documents, {total_chunks} chunks indexed")
        for src, info in sorted(summary.items(), key=lambda kv: -kv[1]["chunks"]):
            pages_note = f" — {info['max_page']} pages" if info["max_page"] else ""
            st.markdown(f"- `{src}`{pages_note}")
    else:
        st.caption("No knowledge base loaded.")

    st.divider()
    st.caption(f"Model: `{CHAT_MODEL}`")
    if st.button("🗑 Clear conversation"):
        _reset_state()
        st.rerun()


# ---------------- Tool dispatch ----------------
def _recent_conversation_snippet() -> str:
    """Format the last few user/assistant messages for ticket context."""
    visible = [m for m in st.session_state.messages][-MAX_TURNS_IN_TICKET:]
    lines = []
    for m in visible:
        role = "User" if m["role"] == "user" else "Assistant"
        lines.append(f"- **{role}:** {m['content']}")
    return "\n".join(lines) if lines else ""


def dispatch_tool(name: str, args: dict) -> str:
    if name == "search_knowledge_base":
        result = search_knowledge_base(args.get("query", ""))
        st.session_state.last_tools.append(
            {"name": name, "args": args, "ok": True}
        )
        return result
    if name == "create_support_ticket":
        result = create_support_ticket(
            name=args.get("name", ""),
            email=args.get("email", ""),
            summary=args.get("summary", ""),
            description=args.get("description", ""),
            conversation_snippet=_recent_conversation_snippet(),
        )
        st.session_state.last_tools.append(
            {"name": name, "args": args, "ok": "created" in result.lower()}
        )
        return result
    return f"Unknown tool: {name}"


# ---------------- Chat loop ----------------
def run_turn(user_text: str) -> str:
    st.session_state.llm_messages.append({"role": "user", "content": user_text})
    st.session_state.last_tools = []
    client = get_client()

    try:
        for _ in range(6):
            resp = client.chat.completions.create(
                model=CHAT_MODEL,
                messages=st.session_state.llm_messages,
                tools=TOOLS,
                tool_choice="auto",
                temperature=0.2,
            )
            msg = resp.choices[0].message

            # Rebuild assistant message defensively so different OpenAI-compat
            # backends (OpenAI, Gemini, Groq, etc.) all accept it on the next
            # turn. Never send `content: null`.
            assistant_msg: dict = {
                "role": "assistant",
                "content": msg.content or "",
            }
            if msg.tool_calls:
                assistant_msg["tool_calls"] = [
                    {
                        "id": tc.id,
                        "type": "function",
                        "function": {
                            "name": tc.function.name,
                            "arguments": tc.function.arguments or "{}",
                        },
                    }
                    for tc in msg.tool_calls
                ]
            st.session_state.llm_messages.append(assistant_msg)

            if not msg.tool_calls:
                return msg.content or ""

            for call in msg.tool_calls:
                try:
                    args = json.loads(call.function.arguments or "{}")
                except json.JSONDecodeError:
                    args = {}
                result = dispatch_tool(call.function.name, args)
                st.session_state.llm_messages.append(
                    {
                        "role": "tool",
                        "tool_call_id": call.id,
                        "content": result,
                    }
                )

        return "Sorry, I couldn't finalize the response. Please try rephrasing."
    except Exception as exc:
        return f"Error while contacting the AI backend: `{exc}`"


# ---------------- Render existing chat ----------------
for m in st.session_state.messages:
    with st.chat_message(m["role"]):
        st.markdown(m["content"])


# ---------------- Sample prompts (only shown on empty chat) ----------------
def _submit_sample(text: str) -> None:
    st.session_state._pending_input = text


pending = st.session_state.pop("_pending_input", None)

if not st.session_state.messages and not pending:
    st.markdown("**Try an example:**")
    col1, col2, col3 = st.columns(3)
    with col1:
        st.button(
            "What is a Python dictionary?",
            use_container_width=True,
            on_click=_submit_sample,
            args=("What is a Python dictionary and how do I use it?",),
        )
    with col2:
        st.button(
            "What are your working hours?",
            use_container_width=True,
            on_click=_submit_sample,
            args=("What are your company working hours?",),
        )
    with col3:
        st.button(
            "Open a support ticket",
            use_container_width=True,
            on_click=_submit_sample,
            args=("I want to open a support ticket.",),
        )

# ---------------- Chat input ----------------
user_input = pending or st.chat_input("How can I help you today?")
if user_input:
    st.session_state.messages.append({"role": "user", "content": user_input})
    with st.chat_message("user"):
        st.markdown(user_input)
    with st.chat_message("assistant"):
        with st.spinner("Thinking..."):
            answer = run_turn(user_input)
        st.markdown(answer)

        # Show which tools were invoked during this turn (debug/transparency).
        if st.session_state.last_tools:
            with st.expander("🔧 Tools used in this turn"):
                for t in st.session_state.last_tools:
                    icon = "✅" if t["ok"] else "⚠️"
                    args_str = ", ".join(f"{k}={v!r}" for k, v in t["args"].items())
                    st.markdown(f"{icon} `{t['name']}({args_str})`")

    st.session_state.messages.append({"role": "assistant", "content": answer})

    # If the user was redirected from a sample button, rerun to refresh sample
    # visibility (hide sample prompts once a message exists).
    if pending:
        st.rerun()
