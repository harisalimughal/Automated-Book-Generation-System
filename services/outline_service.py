from __future__ import annotations

import re

from services.gemini_client import generate_text


def _normalize_outline_text(text: str) -> str:
    cleaned_lines: list[str] = []

    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line:
            cleaned_lines.append("")
            continue

        line = line.replace("**", "").replace("__", "").replace("`", "")

        if line.startswith(("* ", "- ")):
            line = line[2:].strip()

        line = re.sub(r"^#+\s*", "", line)
        line = re.sub(r"\s+", " ", line).strip()

        if line.lower().startswith("note:"):
            line = "   " + line

        cleaned_lines.append(line)

    normalized = "\n".join(cleaned_lines)
    normalized = re.sub(r"\n{3,}", "\n\n", normalized).strip()
    return normalized


def generate_outline_text(title: str, notes_before: str, notes_after: str | None = None) -> str:
    prompt = f"""
You are writing a clean book outline.

Title:
{title}

Editor notes before outline:
{notes_before}

{f'Editor notes after outline: {notes_after}' if notes_after else ''}

Rules:
- Return plain text only.
- Do not use markdown symbols like **, *, _, or `.
- Use 6 to 8 chapters unless the notes clearly request a different count.
- Each chapter must be on two lines: a numbered chapter title and one short note.
- Keep chapter titles specific and practical.
- Keep each note to 1 or 2 sentences.
- Do not add introductory commentary or closing remarks.

Required format:
Book Title: {title}

1. Chapter Title
   Note: short explanation

2. Chapter Title
   Note: short explanation

Continue the same pattern for every chapter.
""".strip()

    outline_text = generate_text(prompt)
    return _normalize_outline_text(outline_text)