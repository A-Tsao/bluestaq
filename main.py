import sqlite3
import secrets
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

app = FastAPI()

# 1. Create the database file and table automatically on startup
conn = sqlite3.connect("notes.db", check_same_thread=False)
conn.execute("""
    CREATE TABLE IF NOT EXISTS notes (
        id TEXT PRIMARY KEY,
        team TEXT,
        title TEXT,
        content TEXT
    )
""")
conn.commit()

# 2. Define what a Note looks like when someone sends it to us
class NoteInput(BaseModel):
    team: str
    title: str
    content: str

# 3. Create a note (auto-generates a random ID)
@app.post("/notes")
def create_note(note: NoteInput):
    note_id = secrets.token_urlsafe(6) # e.g., "a8F_9kL1"
    
    conn.execute(
        "INSERT INTO notes (id, team, title, content) VALUES (?, ?, ?, ?)",
        (note_id, note.team, note.title, note.content)
    )
    conn.commit()
    
    return {"id": note_id, "team": note.team, "title": note.title}

# 4. Read one note by its ID
@app.get("/notes/{note_id}")
def get_note(note_id: str):
    row = conn.execute("SELECT id, team, title, content FROM notes WHERE id = ?", (note_id,)).fetchone()
    
    if not row:
        raise HTTPException(status_code=404, detail="Note not found")
        
    return {"id": row[0], "team": row[1], "title": row[2], "content": row[3]}