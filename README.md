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


Design choices spent most time on
1. What fields to include in the DB?  This primarily involves product design choice as to what would benefit the users. Things like author, title, and content are the basics of a note.  But since this is a small team environment, things like team and tags would be valuable to be used for search.  Created_at and updated_at fields are useful metadata, and updated_at field is useful for seing when file was last updated.
2. Uniqueness constraint on files. I felt it was best to make files unique on team_name > file_name (i.e. files must be unique under each team). File names should be unique within a team to prevent confusion. But different teams like engineering or sales should be able to have a file like "Q4 Plans".

Things to add or change
1. Multiple term search for teams, search, and tag.  Currently only accepts 1 str in each field is searchable (though all are optional).  So you can look for 
2. API to add/create teams as opposed to just adding team within note creation itself
3. Similar API could be done to add/create users within teams
4. Change content field to accept actual files instead of pure strings 
5. Add simple permissions for only members within team to edit their own team's files.  One simple idea is that when a team is generated, a unique "secret" key is generated.  This same key is returned when a user is created within a team.  Then user would upload their note along with this key.  Only if key matches the team key would operation be allowed.  This essentailly just acts like a naive password, but is workable within this smaller example.