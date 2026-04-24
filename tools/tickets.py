"""Support ticket creation via GitHub Issues."""
from __future__ import annotations

import re

from github import Auth, Github

from config import GITHUB_REPO, GITHUB_TOKEN

_EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def _looks_like_email(s: str) -> bool:
    return bool(_EMAIL_RE.match(s.strip()))


def create_support_ticket(
    name: str,
    email: str,
    summary: str,
    description: str,
    conversation_snippet: str | None = None,
) -> str:
    name = (name or "").strip()
    email = (email or "").strip()
    summary = (summary or "").strip()
    description = (description or "").strip()

    if not all([name, email, summary, description]):
        missing = [
            field
            for field, value in [
                ("name", name),
                ("email", email),
                ("summary", summary),
                ("description", description),
            ]
            if not value
        ]
        return (
            "Cannot create ticket — missing required fields: "
            f"{', '.join(missing)}. Please ask the user to provide them."
        )

    if not _looks_like_email(email):
        return (
            f"Email '{email}' does not look valid. Please ask the user to "
            f"double-check and resend it."
        )

    if not GITHUB_TOKEN or not GITHUB_REPO:
        return (
            "Ticket creation is not configured on the server "
            "(missing GITHUB_TOKEN or GITHUB_REPO). Please contact support "
            "directly by phone or email."
        )

    body_parts = [
        f"**Reported by:** {name}",
        f"**Email:** {email}",
        "",
        "**Description:**",
        description,
    ]
    if conversation_snippet:
        body_parts += [
            "",
            "---",
            "**Conversation context (last messages):**",
            conversation_snippet,
        ]
    body_parts += [
        "",
        "---",
        "*Ticket created via AI Customer Support chat.*",
    ]
    body = "\n".join(body_parts)

    try:
        gh = Github(auth=Auth.Token(GITHUB_TOKEN))
        repo = gh.get_repo(GITHUB_REPO)
        issue = repo.create_issue(
            title=summary,
            body=body,
            labels=["support", "ai-created"],
        )
        return (
            f"Ticket created successfully. ID: #{issue.number}. "
            f"URL: {issue.html_url}"
        )
    except Exception as exc:
        return f"Failed to create ticket: {exc}"
