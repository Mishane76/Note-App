# Notes App (Flask)

Moderní webová aplikace pro poznámky s tagy a fulltextovým vyhledáváním.

## 1) Funkce aplikace

- CRUD poznámek (vytvořit, upravit, smazat, detail, seznam)
- Tagy (více tagů na jednu poznámku, správa tagů)
- Fulltext vyhledávání přes SQLite FTS5 (název + obsah + tagy)
- Filtr podle jednoho tagu na homepage
- Přehledná homepage se seznamem poznámek
- Detail poznámky
- Dark/light mód (přepínač v horní liště)
- Favicon bez 404 (`/favicon.ico` přesměrovává na SVG)
- Archiv/koš: není implementován (MVP), doporučení níže

---

## 2) Databázový model (SQLite)

### `Note`

- Pole:
  - `id` (PK, Integer)
  - `title` (String(180), povinné)
  - `content` (Text, povinné)
  - `created_at` (DateTime, povinné)
  - `updated_at` (DateTime, povinné)
- Vztahy:
  - many-to-many na `Tag` přes tabulku `note_tags`
- Indexy:
  - `ix_notes_created_at`
  - `ix_notes_updated_at`
- Validace:
  - `title` nesmí být prázdný
  - délka `title` max 180
  - `content` nesmí být prázdný

### `Tag`

- Pole:
  - `id` (PK, Integer)
  - `name` (String(50), unique, povinné)
- Vztahy:
  - many-to-many na `Note` přes `note_tags`
- Indexy:
  - `ix_tags_name`
- Validace:
  - `name` nesmí být prázdný
  - délka `name` max 50

### `NoteTag` (`note_tags`)

- Pole:
  - `note_id` (FK -> notes.id, PK)
  - `tag_id` (FK -> tags.id, PK)
- Vztahy:
  - propojovací tabulka many-to-many
- Indexy:
  - `ix_note_tags_note_id`
  - `ix_note_tags_tag_id`

### Fulltext index

- Virtuální tabulka `note_fts` (FTS5):
  - `title`
  - `content`
  - `tags`
- Synchronizace indexu:
  - po create/update: `DELETE + INSERT` podle `rowid`
  - po delete: odstranění řádku z FTS tabulky

### `User` (volitelné)

- V tomto MVP není login.
- Doporučené pole pro budoucí verzi: `id`, `email` (unique), `password_hash`, `created_at`.

---

## 3) Fulltext vyhledávání

Implementace: SQLite `FTS5` (`app/fts.py` + endpointy v `app/routes.py`).

### Co se vyhledává

- Název (`title`)
- Obsah (`content`)
- Tagy (`tags`)

### Zvýraznění výsledků

- API i homepage používají:
  - `highlight(note_fts, ...)`
  - `snippet(note_fts, ...)`
- Match je zobrazen v `<mark>`.

### API endpoint

- `GET /search?q=`

Příklad:

```http
GET /search?q=python
```

Odpověď:

```json
[
  {
    "id": 1,
    "title": "Flask poznamka",
    "content": "...",
    "created_at": "2026-02-22T10:00:00",
    "updated_at": "2026-02-22T10:10:00",
    "title_highlight": "<mark>Flask</mark> poznamka",
    "content_highlight": "... prace s <mark>python</mark> ...",
    "tags": [{"id": 2, "name": "python"}]
  }
]
```

---

## 4) API (REST)

### `GET /notes`

- Request body: žádný
- Response: pole poznámek

```json
[
  {
    "id": 1,
    "title": "Nakup",
    "content": "Mleko, chleb",
    "created_at": "2026-02-22T09:00:00",
    "updated_at": "2026-02-22T09:00:00",
    "tags": [{"id": 1, "name": "osobni"}]
  }
]
```

### `POST /notes`

- Request body:

```json
{
  "title": "Nova poznamka",
  "content": "Obsah...",
  "tags": ["prace", "python"]
}
```

- Response: vytvořená poznámka (`201`)

### `GET /notes/{id}`

- Request body: žádný
- Response: detail poznámky

### `PUT /notes/{id}`

- Request body (libovolná kombinace):

```json
{
  "title": "Upraveny nazev",
  "content": "Upraveny obsah",
  "tags": ["meeting", "projekt"]
}
```

- Response: upravená poznámka

### `DELETE /notes/{id}`

- Request body: žádný
- Response:

```json
{"status": "deleted", "id": 1}
```

### `GET /tags`

- Response:

```json
[
  {"id": 1, "name": "python"},
  {"id": 2, "name": "prace"}
]
```

### `POST /tags`

- Request body:

```json
{"name": "novy-tag"}
```

- Response:
  - `201` při vytvoření
  - `409` při duplicitním názvu (vrací existující tag)

Příklad `409`:

```json
{
  "error": "Tag already exists.",
  "tag": {"id": 1, "name": "python"}
}
```

### `GET /search?q=`

- Viz sekce fulltext výše.

---

## 5) UI a design

### Design systém

- Font: **Nippo** (Fontshare)
- Barvy:
  - primary `#0984E3`
  - dark `#1E272E`
  - accent `#00CEC9`
  - light `#F5F6FA`

### Komponenty

- Homepage: seznam poznámek + filtry + search
- Detail poznámky
- Editor poznámky
- Tag manager
- Vyhledávací lišta

### UI doporučení (aplikováno)

- rounded cards
- aqua accent pro tagy
- modré CTA
- světlé pozadí
- responzivní layout

---

## 6) Textové mockupy

### Homepage

- Layout: horní navbar, pod ní search bar, dvousloupcový obsah (filtry vlevo, karty poznámek vpravo)
- Barvy: světlé pozadí, tmavý text, modré CTA, aqua tagy
- Interakce: klik na tag filtruje, search vrací fulltext match, klik na kartu otevře detail
- Typografie: Nippo, výrazný nadpis, čitelné texty karet

### Detail poznámky

- Layout: jedna velká karta, nahoře název + tlačítka upravit/smazat
- Komponenty: tag badge, obsah poznámky, metadata vytvoření/úpravy
- Interakce: edit přechází na formulář, delete provede odstranění

### Editor poznámky

- Layout: karta s formulářem
- Pole: title, content (textarea), tags
- Interakce: submit uloží a přesměruje na detail

### Vyhledávání

- Layout: search input nahoře
- Interakce: query filtruje podle FTS5, výsledek ukáže zvýrazněné části (`<mark>`)

### Tag manager

- Layout: formulář pro nový tag + seznam existujících tagů
- Interakce: vytvoření/smazání tagu

### Mobilní verze

- Layout: jeden sloupec, filtry nad seznamem poznámek
- Search input i tlačítka přes celou šířku
- Karty zůstávají rounded a čitelné

---

## 7) Deployment (VPS Linux)

### 7.1 Gunicorn + Nginx

1. Vytvořit virtual env, nainstalovat dependencies.
2. Spouštět Flask přes Gunicorn:

```bash
gunicorn -w 3 -b 127.0.0.1:8000 run:app
```

1. Nginx reverzní proxy na Gunicorn socket/port.

### 7.2 DB

- Vývoj: SQLite (`DATABASE_URL=sqlite:///notes.db`)
- Produkce (doporučeno): PostgreSQL

### 7.3 HTTPS

- Certbot + Let's Encrypt:

```bash
sudo certbot --nginx -d tvojedomena.cz
```

### 7.4 Environment variables

- `SECRET_KEY`
- `DATABASE_URL`
- `FLASK_ENV` (v produkci `production`)

---

## 8) Struktura projektu

```txt
Notes App/
├─ app/
│  ├─ __init__.py
│  ├─ models.py
│  ├─ routes.py
│  ├─ fts.py
│  ├─ static/
│  │  ├─ css/style.css
│  │  ├─ js/app.js
│  │  └─ favicon.svg
│  └─ templates/
│     ├─ base.html
│     ├─ index.html
│     ├─ note_detail.html
│     ├─ note_form.html
│     └─ tags.html
├─ config.py
├─ run.py
├─ requirements.txt
└─ .env.example
```

---

## 9) Ukázkové kódy

- Modely: `app/models.py`
- Routes/API: `app/routes.py`
- Fulltext: `app/fts.py`
- Tagy: `parse_tags()` v `app/routes.py`

---

## 10) Postup vývoje krok za krokem

1. Vytvoř Flask projekt + konfiguraci.
2. Přidej SQLAlchemy modely `Note`, `Tag`, `note_tags`.
3. Implementuj CRUD HTML route + template.
4. Implementuj REST endpointy.
5. Přidej FTS5 tabulku a synchronizaci indexu.
6. Připoj search na homepage i API.
7. Dodělej design systém (Nippo + barvy + komponenty).
8. Přidej dark/light toggle.
9. Otestuj endpointy a UI flow.
10. Připrav deployment přes Gunicorn + Nginx.

---

## 11) Výkon a bezpečnost (doporučení)

### Výkon

- Indexovat často používaná pole (`updated_at`, `name`).
- FTS5 používat pro hledání namísto `LIKE`.
- Pro větší data přejít na PostgreSQL + dedicated search (např. `tsvector`).
- Přidat stránkování (`limit/offset`) pro `GET /notes`.

### Bezpečnost

- Nikdy nepoužívat default `SECRET_KEY` v produkci.
- V produkci vypnout `debug=True`.
- Přidat CSRF ochranu pro formuláře (Flask-WTF).
- Sanitizovat vstupy a omezit délku payloadu.
- Rate limiting pro veřejné API endpointy.

---

## Spuštění lokálně

```bash
python -m venv .venv
. .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python run.py
```

Aplikace poběží na:

- `http://127.0.0.1:5000/` (UI)
- `http://127.0.0.1:5000/notes` (REST)
