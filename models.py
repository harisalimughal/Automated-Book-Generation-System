from __future__ import annotations

from sqlalchemy import BigInteger, Column, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import relationship

from db import Base


class Book(Base):
    __tablename__ = "books"

    id = Column(BigInteger, primary_key=True, index=True)
    title = Column(Text, nullable=False)
    status = Column(String(50), nullable=False, default="new")

    outline = relationship("Outline", back_populates="book", uselist=False, cascade="all, delete-orphan")
    chapters = relationship("Chapter", back_populates="book", cascade="all, delete-orphan")


class Outline(Base):
    __tablename__ = "outlines"

    id = Column(Integer, primary_key=True, index=True)
    book_id = Column(BigInteger, ForeignKey("books.id", ondelete="CASCADE"), nullable=False, unique=True)
    outline_text = Column(Text)
    notes_before = Column(Text)
    notes_after = Column(Text)
    status = Column(String(50), nullable=False, default="pending")

    book = relationship("Book", back_populates="outline")


class Chapter(Base):
    __tablename__ = "chapters"
    __table_args__ = (UniqueConstraint("book_id", "chapter_number", name="uq_book_chapter_number"),)

    id = Column(BigInteger, primary_key=True, index=True)
    book_id = Column(BigInteger, ForeignKey("books.id", ondelete="CASCADE"), nullable=False)
    chapter_number = Column(Integer, nullable=False)
    content = Column(Text)
    summary = Column(Text)
    notes = Column(Text)
    status = Column(String(50), nullable=False, default="pending")

    book = relationship("Book", back_populates="chapters")