from __future__ import annotations

from services.gemini_client import generate_text


def _build_previous_summary_block(previous_summaries: list[str]) -> str:
    if not previous_summaries:
        return "No previous chapters yet."

    lines = []
    for index, summary in enumerate(previous_summaries, start=1):
        lines.append(f"Chapter {index} summary: {summary}")
    return "\n".join(lines)


def generate_chapter_package(
    title: str,
    outline_text: str,
    chapter_number: int,
    previous_summaries: list[str],
    notes: str | None = None,
) -> tuple[str, str]:
    prompt = f"""
Using previous chapter summaries, write next chapter for the book titled "{title}".

Chapter number: {chapter_number}

Outline:
{outline_text}

Previous chapter summaries:
{_build_previous_summary_block(previous_summaries)}

Editor notes:
{notes or 'None'}

Return the answer in this exact format:
CONTENT:
<chapter content>

SUMMARY:
<short chapter summary>
""".strip()

    response_text = generate_text(prompt)
    content = response_text
    summary = response_text

    if "SUMMARY:" in response_text:
        content_part, summary_part = response_text.split("SUMMARY:", 1)
        if "CONTENT:" in content_part:
            content_part = content_part.split("CONTENT:", 1)[1]
        content = content_part.strip()
        summary = summary_part.strip()

    if not summary:
        summary = content[:300].strip()

    return content, summary