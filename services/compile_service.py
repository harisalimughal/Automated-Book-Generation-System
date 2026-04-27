from __future__ import annotations

from pathlib import Path


OUTPUT_PATH = Path("outputs") / "final_book.txt"


def compile_book(title: str, chapters) -> Path:
    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)

    lines = [f"Title: {title}", ""]
    for chapter in chapters:
        lines.append(f"Chapter {chapter.chapter_number}")
        lines.append(chapter.content or "")
        lines.append("")

    OUTPUT_PATH.write_text("\n".join(lines).strip() + "\n", encoding="utf-8")
    return OUTPUT_PATH