"""HTTP routes: web rozhraní + REST API."""

from __future__ import annotations

from flask import Blueprint, jsonify, redirect, render_template, request, url_for
from sqlalchemy import func, text

from . import db
from .fts import remove_note_fts, sync_note_fts
from .models import Note, Tag

bp = Blueprint("app", __name__)


@bp.get("/favicon.ico")
def favicon():
    return redirect(url_for("static", filename="favicon.svg"), code=302)


def parse_tags(tag_string: str) -> list[Tag]:
    """Převede CSV string na seznam existujících nebo nových tagů."""
    tags: list[Tag] = []
    names = {name.strip().lower() for name in tag_string.split(",") if name.strip()}
    for name in names:
        tag = Tag.query.filter(func.lower(Tag.name) == name).first()
        if not tag:
            tag = Tag(name=name)
            tag.validate()
            db.session.add(tag)
            db.session.flush()
        tags.append(tag)
    return tags


@bp.get("/")
def home():
    """Homepage se seznamem poznámek, filtrem tagu a fulltext hledáním."""
    query = request.args.get("q", "").strip()
    tag_filter = request.args.get("tag", "").strip().lower()

    notes_query = Note.query.order_by(Note.updated_at.desc())

    if tag_filter:
        notes_query = notes_query.join(Note.tags).filter(func.lower(Tag.name) == tag_filter)

    notes = notes_query.all()

    search_hits = {}
    if query:
        rows = db.session.execute(
            text(
                """
                SELECT rowid,
                       highlight(note_fts, 0, '<mark>', '</mark>') AS title_hl,
                       snippet(note_fts, 1, '<mark>', '</mark>', '…', 24) AS content_snippet
                FROM note_fts
                WHERE note_fts MATCH :q
                """
            ),
            {"q": query},
        ).mappings()
        for row in rows:
            search_hits[row["rowid"]] = {
                "title_hl": row["title_hl"],
                "content_snippet": row["content_snippet"],
            }
        notes = [note for note in notes if note.id in search_hits]

    tags = Tag.query.order_by(Tag.name.asc()).all()
    return render_template(
        "index.html",
        notes=notes,
        tags=tags,
        selected_tag=tag_filter,
        search_query=query,
        search_hits=search_hits,
    )


@bp.get("/app/notes/<int:note_id>")
def note_detail(note_id: int):
    note = Note.query.get_or_404(note_id)
    return render_template("note_detail.html", note=note)


@bp.route("/app/notes/new", methods=["GET", "POST"])
def note_create():
    """Vytvoření nové poznámky přes web formulář."""
    if request.method == "POST":
        title = request.form.get("title", "").strip()
        content = request.form.get("content", "").strip()
        tag_string = request.form.get("tags", "")

        note = Note(title=title, content=content)
        note.tags = parse_tags(tag_string)
        note.validate()

        db.session.add(note)
        db.session.commit()
        sync_note_fts(note)
        db.session.commit()
        return redirect(url_for("app.note_detail", note_id=note.id))

    return render_template("note_form.html", note=None)


@bp.route("/app/notes/<int:note_id>/edit", methods=["GET", "POST"])
def note_edit(note_id: int):
    """Editace existující poznámky."""
    note = Note.query.get_or_404(note_id)

    if request.method == "POST":
        note.title = request.form.get("title", "").strip()
        note.content = request.form.get("content", "").strip()
        note.tags = parse_tags(request.form.get("tags", ""))
        note.validate()

        db.session.commit()
        sync_note_fts(note)
        db.session.commit()
        return redirect(url_for("app.note_detail", note_id=note.id))

    return render_template("note_form.html", note=note)


@bp.post("/app/notes/<int:note_id>/delete")
def note_delete(note_id: int):
    note = Note.query.get_or_404(note_id)
    db.session.delete(note)
    db.session.commit()
    remove_note_fts(note_id)
    db.session.commit()
    return redirect(url_for("app.home"))


@bp.get("/app/tags")
def tag_manager():
    tags = Tag.query.order_by(Tag.name.asc()).all()
    return render_template("tags.html", tags=tags)


@bp.post("/app/tags")
def tag_create_form():
    name = request.form.get("name", "").strip().lower()
    existing = Tag.query.filter(func.lower(Tag.name) == name).first()
    if existing:
        return redirect(url_for("app.tag_manager"))
    tag = Tag(name=name)
    tag.validate()
    db.session.add(tag)
    db.session.commit()
    return redirect(url_for("app.tag_manager"))


@bp.post("/app/tags/<int:tag_id>/delete")
def tag_delete_form(tag_id: int):
    tag = Tag.query.get_or_404(tag_id)
    for note in tag.notes.all():
        note.tags = [existing for existing in note.tags if existing.id != tag.id]
        sync_note_fts(note)
    db.session.delete(tag)
    db.session.commit()
    return redirect(url_for("app.tag_manager"))


# REST API
@bp.get("/notes")
def api_notes_list():
    notes = Note.query.order_by(Note.updated_at.desc()).all()
    return jsonify([note.to_dict() for note in notes])


@bp.post("/notes")
def api_notes_create():
    payload = request.get_json(force=True, silent=False)
    note = Note(title=payload.get("title", "").strip(), content=payload.get("content", "").strip())
    note.tags = parse_tags(",".join(payload.get("tags", [])) if isinstance(payload.get("tags"), list) else "")
    note.validate()

    db.session.add(note)
    db.session.commit()
    sync_note_fts(note)
    db.session.commit()
    return jsonify(note.to_dict()), 201


@bp.get("/notes/<int:note_id>")
def api_note_get(note_id: int):
    note = Note.query.get_or_404(note_id)
    return jsonify(note.to_dict())


@bp.put("/notes/<int:note_id>")
def api_note_update(note_id: int):
    note = Note.query.get_or_404(note_id)
    payload = request.get_json(force=True, silent=False)

    note.title = payload.get("title", note.title).strip()
    note.content = payload.get("content", note.content).strip()
    if "tags" in payload and isinstance(payload["tags"], list):
        note.tags = parse_tags(",".join(payload["tags"]))

    note.validate()
    db.session.commit()
    sync_note_fts(note)
    db.session.commit()
    return jsonify(note.to_dict())


@bp.delete("/notes/<int:note_id>")
def api_note_delete(note_id: int):
    note = Note.query.get_or_404(note_id)
    db.session.delete(note)
    db.session.commit()
    remove_note_fts(note_id)
    db.session.commit()
    return jsonify({"status": "deleted", "id": note_id})


@bp.get("/tags")
def api_tags_list():
    tags = Tag.query.order_by(Tag.name.asc()).all()
    return jsonify([tag.to_dict() for tag in tags])


@bp.post("/tags")
def api_tag_create():
    payload = request.get_json(force=True, silent=False)
    name = payload.get("name", "").strip().lower()
    existing = Tag.query.filter(func.lower(Tag.name) == name).first()
    if existing:
        return jsonify({"error": "Tag already exists.", "tag": existing.to_dict()}), 409

    tag = Tag(name=name)
    tag.validate()
    db.session.add(tag)
    db.session.commit()
    return jsonify(tag.to_dict()), 201


@bp.get("/search")
def api_search():
    """Fulltext vyhledávání nad title/content/tags + highlight výsledků."""
    q = request.args.get("q", "").strip()
    if not q:
        return jsonify([])

    rows = db.session.execute(
        text(
            """
            SELECT n.id,
                   n.title,
                   n.content,
                   n.created_at,
                   n.updated_at,
                   highlight(note_fts, 0, '<mark>', '</mark>') AS title_hl,
                   snippet(note_fts, 1, '<mark>', '</mark>', '…', 24) AS content_snippet
            FROM note_fts
            JOIN notes n ON n.id = note_fts.rowid
            WHERE note_fts MATCH :q
            ORDER BY bm25(note_fts)
            """
        ),
        {"q": q},
    ).mappings()

    results = []
    for row in rows:
        note = Note.query.get(row["id"])
        results.append(
            {
                "id": row["id"],
                "title": row["title"],
                "content": row["content"],
                "created_at": row["created_at"],
                "updated_at": row["updated_at"],
                "title_highlight": row["title_hl"],
                "content_highlight": row["content_snippet"],
                "tags": [tag.to_dict() for tag in note.tags] if note else [],
            }
        )

    return jsonify(results)
