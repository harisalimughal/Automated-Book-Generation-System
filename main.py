from __future__ import annotations

from typing import Literal, Optional

from fastapi import Depends, FastAPI, File, HTTPException, UploadFile
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from db import get_db, init_db
from models import Book, Chapter, Outline
from services.chapter_service import generate_chapter_package
from services.compile_service import compile_book
from services.email_service import send_email_notification
from services.file_handler import read_book_rows
from services.outline_service import generate_outline_text


app = FastAPI(title="Automated Book Generation System")
app.mount("/frontend", StaticFiles(directory="frontend"), name="frontend")


class BookCreateRequest(BaseModel):
    title: str = Field(min_length=1)


class OutlineRequest(BaseModel):
    notes_before: Optional[str] = None
    notes_after: Optional[str] = None
    decision: Literal["yes", "no", "no_notes_needed"] = "no_notes_needed"


class ChapterRequest(BaseModel):
    chapter_number: Optional[int] = Field(default=None, ge=1)
    notes: Optional[str] = None
    decision: Literal["yes", "no", "no_notes_needed"] = "no_notes_needed"


class CompileRequest(BaseModel):
    decision: Literal["yes", "no", "no_notes_needed"] = "no_notes_needed"
    notes: Optional[str] = None


@app.on_event("startup")
def on_startup() -> None:
    init_db()


@app.get("/")
def index() -> FileResponse:
    return FileResponse("frontend/index.html")


def _get_book_or_404(db: Session, book_id: int) -> Book:
    book = db.query(Book).filter(Book.id == book_id).first()
    if not book:
        raise HTTPException(status_code=404, detail="Book not found")
    return book


def _get_outline_or_none(db: Session, book_id: int) -> Outline | None:
    return db.query(Outline).filter(Outline.book_id == book_id).first()


def _review_response(
    *,
    message: str,
    workflow_status: str,
    payload: dict,
    needs_user_action: bool,
    next_action: str | None = None,
) -> dict:
    response = {
        "message": message,
        "status": "review_required" if needs_user_action else workflow_status,
        "workflow_status": workflow_status,
        "needs_user_action": needs_user_action,
        **payload,
    }
    if next_action:
        response["next_action"] = next_action
    return response


@app.post("/books")
def create_book(payload: BookCreateRequest, db: Session = Depends(get_db)):
    book = Book(title=payload.title.strip(), status="new")
    db.add(book)
    db.commit()
    db.refresh(book)
    return {"id": book.id, "title": book.title, "status": book.status}


@app.post("/upload")
async def upload_books(file: UploadFile = File(...), db: Session = Depends(get_db)):
    rows = await read_book_rows(file)
    created_books = []

    for row in rows:
        title = row["title"].strip()
        notes_before = row.get("notes_on_outline_before", "").strip()

        if not title:
            continue

        book = Book(title=title, status="new")
        db.add(book)
        db.flush()

        if notes_before:
            outline = Outline(book_id=book.id, notes_before=notes_before, status="pending")
            db.add(outline)
            book.status = "awaiting_outline"

        created_books.append({"title": title, "notes_on_outline_before": notes_before})

    db.commit()
    return {"created": len(created_books), "books": created_books}


@app.post("/books/{book_id}/outline")
def generate_outline(book_id: int, payload: OutlineRequest, db: Session = Depends(get_db)):
    book = _get_book_or_404(db, book_id)
    outline = _get_outline_or_none(db, book_id)

    notes_before = payload.notes_before
    if outline and outline.notes_before and not notes_before:
        notes_before = outline.notes_before

    if not notes_before:
        raise HTTPException(status_code=400, detail="notes_before is required before outline generation")

    outline_text = generate_outline_text(book.title, notes_before, payload.notes_after)

    if not outline:
        outline = Outline(book_id=book.id)
        db.add(outline)

    outline.notes_before = notes_before
    outline.notes_after = payload.notes_after
    outline.outline_text = outline_text

    if payload.decision == "yes":
        outline.status = "waiting_notes"
        book.status = "awaiting_outline_notes"
        db.commit()
        return _review_response(
            message="Outline generated. Human review required.",
            workflow_status=outline.status,
            needs_user_action=True,
            next_action="Provide outline notes and resend the outline request.",
            payload={"outline": outline_text},
        )

    if payload.decision == "no":
        outline.status = "paused"
        book.status = "paused"
        db.commit()
        return _review_response(
            message="Outline generation paused.",
            workflow_status=outline.status,
            needs_user_action=True,
            next_action="Resume later with updated notes.",
            payload={"outline": outline_text},
        )

    outline.status = "approved"
    book.status = "outline_ready"
    db.commit()

    send_email_notification(
        subject=f"Outline ready for {book.title}",
        body=f"The outline for '{book.title}' is ready for review.\n\n{outline_text}",
    )

    return _review_response(
        message="Outline generated.",
        workflow_status=outline.status,
        needs_user_action=False,
        payload={"outline": outline_text},
    )


@app.post("/books/{book_id}/chapters")
def generate_chapter(book_id: int, payload: ChapterRequest, db: Session = Depends(get_db)):
    book = _get_book_or_404(db, book_id)
    outline = _get_outline_or_none(db, book_id)
    if not outline or not outline.outline_text:
        raise HTTPException(status_code=400, detail="Generate an outline before creating chapters")

    chapter_number = payload.chapter_number
    if chapter_number is None:
        last_chapter = (
            db.query(Chapter)
            .filter(Chapter.book_id == book_id)
            .order_by(Chapter.chapter_number.desc())
            .first()
        )
        chapter_number = 1 if last_chapter is None else last_chapter.chapter_number + 1

    previous_chapters = (
        db.query(Chapter)
        .filter(Chapter.book_id == book_id, Chapter.chapter_number < chapter_number)
        .order_by(Chapter.chapter_number.asc())
        .all()
    )
    previous_summaries = [chapter.summary or "" for chapter in previous_chapters if chapter.summary]

    chapter_content, chapter_summary = generate_chapter_package(
        title=book.title,
        outline_text=outline.outline_text,
        chapter_number=chapter_number,
        previous_summaries=previous_summaries,
        notes=payload.notes,
    )

    chapter = (
        db.query(Chapter)
        .filter(Chapter.book_id == book_id, Chapter.chapter_number == chapter_number)
        .first()
    )
    if not chapter:
        chapter = Chapter(book_id=book_id, chapter_number=chapter_number)
        db.add(chapter)

    chapter.content = chapter_content
    chapter.summary = chapter_summary
    chapter.notes = payload.notes

    if payload.decision == "yes":
        chapter.status = "waiting_notes"
        book.status = "awaiting_chapter_notes"
        db.commit()
        return _review_response(
            message="Chapter generated. Human review required.",
            workflow_status=chapter.status,
            needs_user_action=True,
            next_action="Provide chapter notes and resend the chapter request.",
            payload={"chapter_number": chapter_number, "content": chapter_content, "summary": chapter_summary},
        )

    if payload.decision == "no":
        chapter.status = "paused"
        book.status = "paused"
        db.commit()
        return _review_response(
            message="Chapter generation paused.",
            workflow_status=chapter.status,
            needs_user_action=True,
            next_action="Resume later with updated notes.",
            payload={"chapter_number": chapter_number, "content": chapter_content, "summary": chapter_summary},
        )

    chapter.status = "generated"
    book.status = "chapter_ready"
    db.commit()

    send_email_notification(
        subject=f"Chapter {chapter_number} ready for {book.title}",
        body=(
            f"Chapter {chapter_number} for '{book.title}' is ready.\n\n"
            f"Summary:\n{chapter_summary}"
        ),
    )

    return {
        "message": "Chapter generated.",
        "status": chapter.status,
        "workflow_status": chapter.status,
        "needs_user_action": False,
        "chapter_number": chapter_number,
        "content": chapter_content,
        "summary": chapter_summary,
    }


@app.get("/books/{book_id}/chapters")
def list_chapters(book_id: int, db: Session = Depends(get_db)):
    _get_book_or_404(db, book_id)
    chapters = (
        db.query(Chapter)
        .filter(Chapter.book_id == book_id)
        .order_by(Chapter.chapter_number.asc())
        .all()
    )
    return [
        {
            "id": chapter.id,
            "chapter_number": chapter.chapter_number,
            "content": chapter.content,
            "summary": chapter.summary,
            "notes": chapter.notes,
            "status": chapter.status,
        }
        for chapter in chapters
    ]


@app.post("/books/{book_id}/compile")
def compile_book_endpoint(book_id: int, payload: CompileRequest, db: Session = Depends(get_db)):
    book = _get_book_or_404(db, book_id)
    chapters = (
        db.query(Chapter)
        .filter(Chapter.book_id == book_id)
        .order_by(Chapter.chapter_number.asc())
        .all()
    )

    if not chapters:
        raise HTTPException(status_code=400, detail="Generate chapters before compiling the book")

    if payload.decision == "yes" and not payload.notes:
        book.status = "awaiting_final_notes"
        db.commit()
        return {
            "message": "Final compilation paused for notes.",
            "status": "review_required",
            "workflow_status": book.status,
            "needs_user_action": True,
            "next_action": "Provide final notes and resend the compile request.",
        }

    if payload.decision == "no" and not payload.notes:
        book.status = "paused"
        db.commit()
        return {
            "message": "Final compilation paused.",
            "status": "paused",
            "workflow_status": book.status,
            "needs_user_action": True,
            "next_action": "Resume later with updated notes.",
        }

    output_path = compile_book(book.title, chapters)
    book.status = "compiled"
    db.commit()

    send_email_notification(
        subject=f"Final book compiled for {book.title}",
        body=f"The final book for '{book.title}' has been compiled.\n\nFile: {output_path}",
    )

    return {
        "message": "Book compiled.",
        "status": book.status,
        "workflow_status": book.status,
        "needs_user_action": False,
        "output_file": str(output_path),
    }