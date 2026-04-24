"""Pre-flight checks before ingest / app launch.

Run:  python -m scripts.preflight
"""
from __future__ import annotations

import glob
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from dotenv import load_dotenv

load_dotenv()


def _ok(msg: str) -> None:
    print(f"  [OK]   {msg}")


def _fail(msg: str) -> None:
    print(f"  [FAIL] {msg}")


def _warn(msg: str) -> None:
    print(f"  [WARN] {msg}")


def check_env() -> list[str]:
    print(">>Environment variables")
    errors: list[str] = []
    placeholder_markers = ("sk-...", "ghp_...", "your-", "YOUR-", "YOUR_")
    for var in ("OPENAI_API_KEY", "GITHUB_TOKEN", "GITHUB_REPO"):
        val = os.getenv(var, "").strip()
        is_placeholder = any(val.startswith(m) for m in placeholder_markers)
        if not val or is_placeholder:
            _fail(f"{var} is not set (or still a placeholder)")
            errors.append(var)
        else:
            _ok(f"{var} present ({val[:8]}...)")
    return errors


def check_data() -> list[str]:
    print(">>Data folder (rubric requirements)")
    errors: list[str] = []
    data_dir = "data"
    pdfs = [
        p
        for p in glob.glob(os.path.join(data_dir, "*.pdf"))
        if os.path.basename(p).lower() != "readme.md"
    ]
    mds = [
        p
        for p in glob.glob(os.path.join(data_dir, "*.md"))
        + glob.glob(os.path.join(data_dir, "*.txt"))
        if os.path.basename(p).lower() != "readme.md"
    ]
    total = len(pdfs) + len(mds)

    if total < 3:
        _fail(f"need at least 3 documents total -found {total}")
        errors.append("docs<3")
    else:
        _ok(f"{total} documents present")

    if len(pdfs) < 2:
        _fail(f"need at least 2 PDFs -found {len(pdfs)}")
        errors.append("pdfs<2")
    else:
        _ok(f"{len(pdfs)} PDF documents present")

    # Check page counts of PDFs.
    try:
        from pypdf import PdfReader

        big_pdf_found = False
        for p in pdfs:
            try:
                pages = len(PdfReader(p).pages)
            except Exception as exc:
                _warn(f"could not read {os.path.basename(p)}: {exc}")
                continue
            marker = " (satisfies 400+ requirement)" if pages >= 400 else ""
            print(f"      - {os.path.basename(p)}: {pages} pages{marker}")
            if pages >= 400:
                big_pdf_found = True
        if not big_pdf_found:
            _fail("need at least 1 PDF with 400+ pages -none found")
            errors.append("no-big-pdf")
        else:
            _ok("has at least one 400+ page PDF")
    except ImportError:
        _warn("pypdf not installed; skipping page count check")
    return errors


def check_openai() -> list[str]:
    print(">>LLM provider reachability")
    try:
        from openai import OpenAI
    except ImportError:
        _fail("openai package not installed")
        return ["openai-missing"]

    base = os.getenv(
        "OPENAI_BASE_URL",
        "https://generativelanguage.googleapis.com/v1beta/openai/",
    )
    key = os.getenv("OPENAI_API_KEY", "")
    embed_model = os.getenv("EMBED_MODEL", "text-embedding-004")
    chat_model = os.getenv("CHAT_MODEL", "gemini-2.0-flash")

    if not key:
        _fail("OPENAI_API_KEY is empty")
        return ["no-key"]

    try:
        client = OpenAI(api_key=key, base_url=base)
        r = client.embeddings.create(model=embed_model, input=["ping"])
        _ok(f"embeddings OK ({embed_model}, dim={len(r.data[0].embedding)})")
    except Exception as exc:
        _fail(f"embeddings call failed: {exc}")
        return ["embed-fail"]

    try:
        r = client.chat.completions.create(
            model=chat_model,
            messages=[{"role": "user", "content": "Say 'pong' and nothing else."}],
            max_tokens=20,
        )
        _ok(f"chat OK ({chat_model}): {r.choices[0].message.content!r}")
    except Exception as exc:
        _fail(f"chat call failed: {exc}")
        return ["chat-fail"]
    return []


def check_github() -> list[str]:
    print(">>GitHub issue tracker")
    try:
        from github import Auth, Github
    except ImportError:
        _fail("PyGithub not installed")
        return ["gh-missing"]

    token = os.getenv("GITHUB_TOKEN", "")
    repo_name = os.getenv("GITHUB_REPO", "")
    if not token or not repo_name:
        _fail("GITHUB_TOKEN or GITHUB_REPO missing")
        return ["gh-creds"]
    try:
        gh = Github(auth=Auth.Token(token))
        repo = gh.get_repo(repo_name)
        _ok(f"connected to {repo.full_name} (default branch: {repo.default_branch})")
        return []
    except Exception as exc:
        _fail(f"GitHub check failed: {exc}")
        return ["gh-fail"]


def check_index() -> list[str]:
    print(">>Vector index")
    errors: list[str] = []
    for path in ("vectorstore/index.faiss", "vectorstore/metadata.json"):
        if os.path.exists(path):
            size_mb = os.path.getsize(path) / (1024 * 1024)
            _ok(f"{path} present ({size_mb:.1f} MB)")
        else:
            _warn(f"{path} missing -run `python -m rag.ingest` to build it")
            errors.append(path)
    return errors


def main() -> int:
    print("== Preflight for midterm2 RAG support bot ==\n")
    errors: list[str] = []
    errors += check_env()
    print()
    errors += check_data()
    print()
    errors += check_openai()
    print()
    errors += check_github()
    print()
    errors += check_index()
    print()
    if errors:
        print(f"[FAIL] {len(errors)} check(s) failed: {errors}")
        return 1
    print("[OK] All checks passed - ready to run the app.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
