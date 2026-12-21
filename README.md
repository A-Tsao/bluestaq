# bluestaq

# Team Notes REST API

A lightweight, RESTful backend built with **Python**, **FastAPI**, and **SQLite** for small teams to create, organize, search, and update shared notes.

## API Endpoints

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `POST` | `/notes` | Create a new note (`team`, `author`, `title`, optional `content` & `tags`). Enforces unique titles per team (`409` on conflict). |
| `GET` | `/notes` | List all notes, or filter via optional query parameters (`?team=`, `?search=`, `?tag=`). |
| `GET` | `/notes/{note_id}` | Retrieve a single note by its URL-safe ID (`404` if missing). |
| `PUT` | `/notes/{note_id}` | Partially or fully update an existing note's title, content, or tags. |
| `DELETE` | `/notes/{note_id}` | Delete a note by ID (`204 No Content`). |

## Quick Start

1. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

2. **Run the server:**
   ```bash
   uvicorn main:app --reload
   ```
   Open `http://localhost:8000/docs` to explore and test the endpoints interactively.

3. **Run automated tests:**
   ```bash
   pytest -v
   ```

## Example Usage

1. **Create a note:**
   ```bash
   curl -X POST "http://localhost:8000/notes" \
     -H "Content-Type: application/json" \
     -d '{
       "team": "engineering",
       "author": "Alice",
       "title": "Deployment Checklist",
       "content": "Run pytest before merging to main.",
       "tags": ["DevOps", "Checklist"]
     }'
   ```

   **Expected response (`201 Created`):**
   ```json
   {
     "id": "a8F_9kL1",
     "team": "engineering",
     "author": "Alice",
     "title": "Deployment Checklist",
     "content": "Run pytest before merging to main.",
     "tags": ["devops", "checklist"],
     "created_at": "2026-12-21T06:15:00.123456+00:00",
     "updated_at": "2026-12-21T06:15:00.123456+00:00"
   }
   ```

2. **Search, update, or delete:**
   ```bash
   # Filter notes by team, keyword, or tag
   curl "http://localhost:8000/notes?team=engineering&search=pytest&tag=devops"

   # Update a note (replace <id> with the ID returned above)
   curl -X PUT "http://localhost:8000/notes/<id>" \
     -H "Content-Type: application/json" \
     -d '{"author": "Bob", "content": "Updated checklist."}'

   # Delete a note
   curl -X DELETE "http://localhost:8000/notes/<id>"
   ```


Design choices
1. What useful fields to include in DB?  This involves product design
2. DB choice - 
3. What can be unique - team > title must be unique

Things to add
1. Multiple term search for teams, search, and tag.  Currently only accepts 1 in each field (though all are optional).  Since used by several small teams, felt acceptable
2. API to add/create teams as opposed to just doing adding team within note creation itself
3. Change content field to actual file instead of string.  