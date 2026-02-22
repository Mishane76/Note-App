"""Datové modely aplikace Notes App."""

from datetime import datetime

from . import db


note_tags = db.Table(
    "note_tags",
    db.Column("note_id", db.Integer, db.ForeignKey("notes.id"), primary_key=True),
    db.Column("tag_id", db.Integer, db.ForeignKey("tags.id"), primary_key=True),
    db.Index("ix_note_tags_note_id", "note_id"),
    db.Index("ix_note_tags_tag_id", "tag_id"),
)


class Note(db.Model):
    """Hlavní model poznámky."""
    __tablename__ = "notes"

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(180), nullable=False)
    content = db.Column(db.Text, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    updated_at = db.Column(
        db.DateTime,
        default=datetime.utcnow,
        onupdate=datetime.utcnow,
        nullable=False,
    )

    tags = db.relationship(
        "Tag",
        secondary=note_tags,
        back_populates="notes",
        lazy="subquery",
    )

    __table_args__ = (
        db.Index("ix_notes_created_at", "created_at"),
        db.Index("ix_notes_updated_at", "updated_at"),
    )

    def validate(self) -> None:
        """Základní validace vstupních dat poznámky."""
        if not self.title or not self.title.strip():
            raise ValueError("Title is required.")
        if len(self.title.strip()) > 180:
            raise ValueError("Title must be 180 characters or less.")
        if not self.content or not self.content.strip():
            raise ValueError("Content is required.")

    def to_dict(self, include_tags: bool = True) -> dict:
        """Serializace modelu do JSON-friendly struktury."""
        payload = {
            "id": self.id,
            "title": self.title,
            "content": self.content,
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat(),
        }
        if include_tags:
            payload["tags"] = [tag.to_dict() for tag in self.tags]
        return payload


class Tag(db.Model):
    """Tag použitý pro kategorizaci poznámek."""
    __tablename__ = "tags"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(50), nullable=False, unique=True)

    notes = db.relationship(
        "Note",
        secondary=note_tags,
        back_populates="tags",
        lazy="dynamic",
    )

    __table_args__ = (db.Index("ix_tags_name", "name"),)

    def validate(self) -> None:
        """Validace názvu tagu."""
        if not self.name or not self.name.strip():
            raise ValueError("Tag name is required.")
        if len(self.name.strip()) > 50:
            raise ValueError("Tag name must be 50 characters or less.")

    def to_dict(self) -> dict:
        return {"id": self.id, "name": self.name}
