import sqlite3
import secrets
from datetime import datetime, timezone
from typing import Optional
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

app = FastAPI()

# Database Setup
conn = sqlite3.connect("notes.db", check_same_thread=False)
conn.row_factory = sqlite3.Row 

conn.execute("""
    CREATE TABLE IF NOT EXISTS notes (
        id TEXT PRIMARY KEY,
        team TEXT NOT NULL,
        author TEXT NOT NULL,
        title TEXT NOT NULL,
        content TEXT NOT NULL,
        tags TEXT DEFAULT '',
        created_at TEXT NOT NULL,
        updated_at TEXT NOT NULL
    )
""")
conn.commit()

# Data Shapes
class NoteCreate(BaseModel):
    team: str
    author: str
    title: str
    content: str
    tags: Optional[str] = ""

class NoteUpdate(BaseModel):
    author: str
    title: Optional[str] = None
    content: Optional[str] = None
    tags: Optional[str] = None

def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()

# Create a Note
@app.post("/notes", status_code=201)
def create_note(note: NoteCreate):
    note_id = secrets.token_urlsafe(6)
    timestamp = now_iso()
    
    conn.execute(
        """INSERT INTO notes (id, team, author, title, content, tags, created_at, updated_at) 
           VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
        (note_id, note.team, note.author, note.title, note.content, note.tags, timestamp, timestamp)
    )
    conn.commit()
    
    return conn.execute("SELECT * FROM notes WHERE id = ?", (note_id,)).fetchone()

# Read One Note
@app.get("/notes/{note_id}")
def get_note(note_id: str):
    row = conn.execute("SELECT * FROM notes WHERE id = ?", (note_id,)).fetchone()
    if not row:
        raise HTTPException(status_code=404, detail="Note not found")
    return row

# List Team Notes
@app.get("/teams/{team}/notes")
def get_team_notes(team: str):
    rows = conn.execute(
        "SELECT * FROM notes WHERE team = ? ORDER BY updated_at DESC", 
        (team,)
    ).fetchall()
    return {"team": team, "count": len(rows), "notes": rows}

# Edit an Existing Note
@app.put("/notes/{note_id}")
def update_note(note_id: str, updates: NoteUpdate):
    existing = conn.execute("SELECT * FROM notes WHERE id = ?", (note_id,)).fetchone()
    if not existing:
        raise HTTPException(status_code=404, detail="Note not found")
        
    new_title = updates.title if updates.title is not None else existing["title"]
    new_content = updates.content if updates.content is not None else existing["content"]
    new_tags = updates.tags if updates.tags is not None else existing["tags"]
    timestamp = now_iso()

    conn.execute(
        """UPDATE notes 
           SET author = ?, title = ?, content = ?, tags = ?, updated_at = ? 
           WHERE id = ?""",
        (updates.author, new_title, new_content, new_tags, timestamp, note_id)
    )
    conn.commit()
    
    return conn.execute("SELECT * FROM notes WHERE id = ?", (note_id,)).fetchone()
