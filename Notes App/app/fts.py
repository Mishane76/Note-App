"""Pomocné funkce pro SQLite FTS5 index."""

from sqlalchemy import text

from . import db
from .models import Note


def ensure_fts_schema() -> None:
    """Zajistí existenci FTS virtuální tabulky."""
    db.session.execute(
        text(
            """
            CREATE VIRTUAL TABLE IF NOT EXISTS note_fts USING fts5(
                title,
                content,
                tags,
                tokenize='unicode61 remove_diacritics 2'
            );
            """
        )
    )
    db.session.commit()


def sync_note_fts(note: Note) -> None:
    """Synchronizuje jednu poznámku do FTS indexu."""
    tags = " ".join(tag.name for tag in note.tags)
    # FTS5 nepodporuje klasický UPSERT, proto nejdřív smažeme starý řádek.
    db.session.execute(text("DELETE FROM note_fts WHERE rowid = :rowid"), {"rowid": note.id})
    db.session.execute(
        text(
            """
            INSERT INTO note_fts(rowid, title, content, tags)
            VALUES (:rowid, :title, :content, :tags);
            """
        ),
        {
            "rowid": note.id,
            "title": note.title,
            "content": note.content,
            "tags": tags,
        },
    )


def remove_note_fts(note_id: int) -> None:
    """Odebere poznámku z FTS indexu podle ID."""
    db.session.execute(text("DELETE FROM note_fts WHERE rowid = :rowid"), {"rowid": note_id})
