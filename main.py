import json
import sqlite3
import secrets
from datetime import datetime, timezone
from typing import Optional
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

app = FastAPI(title="Team Notes API")

# --- DATABASE SETUP ---
conn = sqlite3.connect("notes.db", check_same_thread=False)
conn.row_factory = sqlite3.Row 

conn.execute("""
    CREATE TABLE IF NOT EXISTS notes (
        id TEXT PRIMARY KEY,
        team TEXT NOT NULL,
        author TEXT NOT NULL,
        title TEXT NOT NULL,
        content TEXT NOT NULL,
        tags TEXT DEFAULT '[]',
        created_at TEXT NOT NULL,
        updated_at TEXT NOT NULL,
        UNIQUE(team, title)
    )
""")
conn.commit()

# --- REQUEST SCHEMAS ---
class NoteCreate(BaseModel):
    team: str = Field(..., min_length=1)
    author: str = Field(..., min_length=1)
    title: str = Field(..., min_length=1)
    content: str = ""
    tags: list[str] = []

class NoteUpdate(BaseModel):
    author: str = Field(..., min_length=1)
    title: Optional[str] = Field(default=None, min_length=1)
    content: Optional[str] = None
    tags: Optional[list[str]] = None

# --- HELPER FUNCTIONS ---
def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()

def clean_tags(tags: list[str]) -> str:
    return json.dumps([t.strip().lower() for t in tags if t.strip()])

def format_note(row: sqlite3.Row) -> dict:
    note = dict(row)
    note["tags"] = json.loads(note["tags"])
    return note

# --- API ENDPOINTS  ---

# Create a note
@app.post("/notes", status_code=201)
def create_note(note: NoteCreate):
    note_id = secrets.token_urlsafe(6)
    timestamp = now_iso()
    
    try:
        conn.execute(
            """INSERT INTO notes (id, team, author, title, content, tags, created_at, updated_at) 
               VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
            (note_id, note.team, note.author, note.title, note.content, clean_tags(note.tags), timestamp, timestamp)
        )
        conn.commit()
    except sqlite3.IntegrityError:
        raise HTTPException(status_code=409, detail=f"Note '{note.title}' already exists in team '{note.team}'")
    
    row = conn.execute("SELECT * FROM notes WHERE id = ?", (note_id,)).fetchone()
    return format_note(row)

# List & filter notes (by team, search keyword, and/or tag)
@app.get("/notes")
def list_notes(
    team: Optional[str] = None,
    search: Optional[str] = None,
    tag: Optional[str] = None
):
    query = "SELECT * FROM notes WHERE 1=1"
    params = []

    if team:
        query += " AND team = ?"
        params.append(team)

    if search:
        query += " AND (title LIKE ? OR content LIKE ?)"
        params.extend([f"%{search}%", f"%{search}%"])

    rows = conn.execute(query + " ORDER BY updated_at DESC", params).fetchall()
    notes = [format_note(r) for r in rows]

    if tag:
        clean_tag = tag.strip().lower()
        notes = [n for n in notes if clean_tag in n["tags"]]

    return {"count": len(notes), "notes": notes}

# Get a single note by ID
@app.get("/notes/{note_id}")
def get_note(note_id: str):
    row = conn.execute("SELECT * FROM notes WHERE id = ?", (note_id,)).fetchone()
    if not row:
        raise HTTPException(status_code=404, detail="Note not found")
    return format_note(row)

# Update a note by ID
# Can update title, content, and/or tags
# updated_at field is updated automatically
@app.put("/notes/{note_id}")
def update_note(note_id: str, updates: NoteUpdate):
    existing = conn.execute("SELECT * FROM notes WHERE id = ?", (note_id,)).fetchone()
    if not existing:
        raise HTTPException(status_code=404, detail="Note not found")
        
    new_title = updates.title if updates.title is not None else existing["title"]
    new_content = updates.content if updates.content is not None else existing["content"]
    new_tags = clean_tags(updates.tags) if updates.tags is not None else existing["tags"]
    timestamp = now_iso()

    try:
        conn.execute(
            """UPDATE notes 
               SET author = ?, title = ?, content = ?, tags = ?, updated_at = ? 
               WHERE id = ?""",
            (updates.author, new_title, new_content, new_tags, timestamp, note_id)
        )
        conn.commit()
    except sqlite3.IntegrityError:
        raise HTTPException(status_code=409, detail=f"Note '{new_title}' already exists in this team")
    
    row = conn.execute("SELECT * FROM notes WHERE id = ?", (note_id,)).fetchone()
    return format_note(row)

# Delete a note by ID
@app.delete("/notes/{note_id}", status_code=204)
def delete_note(note_id: str):
    cursor = conn.execute("DELETE FROM notes WHERE id = ?", (note_id,))
    conn.commit()
    if cursor.rowcount == 0:
        raise HTTPException(status_code=404, detail="Note not found")
