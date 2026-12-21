import os
import pytest
from fastapi.testclient import TestClient

# Create separate test db
import main
main.conn = main.sqlite3.connect("test_notes.db", check_same_thread=False)
main.conn.row_factory = main.sqlite3.Row
main.conn.execute("""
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
main.conn.commit()

client = TestClient(main.app)

# Clean up the test database automatically before each test runs
@pytest.fixture(autouse=True)
def clear_db():
    main.conn.execute("DELETE FROM notes")
    main.conn.commit()

def test_create_and_get_note():
    # Create a note
    res = client.post("/notes", json={
        "team": "engineering",
        "author": "Alice",
        "title": "Deploy Guide",
        "content": "Run uvicorn to start",
        "tags": ["Docs", "Urgent "]
    })
    assert res.status_code == 201
    data = res.json()
    assert data["title"] == "Deploy Guide"
    assert data["tags"] == ["docs", "urgent"]  # Verifies lowercase/strip cleanup

    # Fetch that same note by ID
    note_id = data["id"]
    get_res = client.get(f"/notes/{note_id}")
    assert get_res.status_code == 200
    assert get_res.json()["content"] == "Run uvicorn to start"

def test_duplicate_title_in_same_team_fails():
    payload = {"team": "eng", "author": "Alice", "title": "Standup", "content": "Notes 1"}
    assert client.post("/notes", json=payload).status_code == 201
    
    # Same team + same title should return 409 Conflict
    dup_res = client.post("/notes", json=payload)
    assert dup_res.status_code == 409

    # Different team + same title should succeed
    payload["team"] = "marketing"
    assert client.post("/notes", json=payload).status_code == 201

def test_search_and_filter_notes():
    client.post("/notes", json={"team": "eng", "author": "A", "title": "API Setup", "content": "FastAPI", "tags": ["backend"]})
    client.post("/notes", json={"team": "sales", "author": "B", "title": "Q4 Pitch", "content": "Deck", "tags": ["urgent"]})

    # Filter by team
    res = client.get("/notes?team=eng")
    assert res.json()["count"] == 1
    assert res.json()["notes"][0]["title"] == "API Setup"

    # Search keyword across all teams
    res = client.get("/notes?search=Pitch")
    assert res.json()["count"] == 1
    assert res.json()["notes"][0]["team"] == "sales"

    # Filter by tag across all teams
    res = client.get("/notes?tag=backend")
    assert res.json()["count"] == 1

def test_update_and_delete_note():
    create_res = client.post("/notes", json={"team": "eng", "author": "A", "title": "Draft", "content": "v1"})
    note_id = create_res.json()["id"]

    # Update content only
    put_res = client.put(f"/notes/{note_id}", json={"author": "B", "content": "v2"})
    assert put_res.status_code == 200
    assert put_res.json()["content"] == "v2"
    assert put_res.json()["title"] == "Draft"  # Unchanged field preserved

    # Delete note
    del_res = client.delete(f"/notes/{note_id}")
    assert del_res.status_code == 204

    # Verify it's gone
    assert client.get(f"/notes/{note_id}").status_code == 404

def test_validation_rules():
    # Empty team, author, or title should fail (422)
    res = client.post("/notes", json={
        "team": "",
        "author": "Alice",
        "title": "Valid Title"
    })
    assert res.status_code == 422

    # Empty/omitted content should succeed (201) for blank placeholder notes
    blank_res = client.post("/notes", json={
        "team": "engineering",
        "author": "Alice",
        "title": "Friday Retro Template"
    })
    assert blank_res.status_code == 201
    assert blank_res.json()["content"] == ""

def test_not_found_errors():
    # Searching for, updating, and deleting nonexistent records should return 404
    assert client.get("/notes/nonexistent").status_code == 404
    assert client.put("/notes/nonexistent", json={"author": "Alice", "content": "New"}).status_code == 404
    assert client.delete("/notes/nonexistent").status_code == 404

def test_update_to_duplicate_title_fails():
    # Create two notes in the same team
    client.post("/notes", json={"team": "eng", "author": "Alice", "title": "Note A", "content": "1"})
    res_b = client.post("/notes", json={"team": "eng", "author": "Alice", "title": "Note B", "content": "2"})
    id_b = res_b.json()["id"]

    # Renaming Note B to "Note A" in the same team should fail with 409 Conflict
    conflict_res = client.put(f"/notes/{id_b}", json={"author": "Bob", "title": "Note A"})
    assert conflict_res.status_code == 409

def test_combined_filters_and_timestamps():
    res = client.post("/notes", json={
        "team": "eng",
        "author": "Alice",
        "title": "CI Pipeline",
        "content": "Runs pytest automatically",
        "tags": ["ci", "testing"]
    })
    note_id = res.json()["id"]
    created_at = res.json()["created_at"]

    # Combine team + search + tag filters at once
    search_res = client.get("/notes?team=eng&search=pytest&tag=testing")
    assert search_res.status_code == 200
    assert search_res.json()["count"] == 1

    # Update the note and verify created_at stays fixed while updated_at changes
    put_res = client.put(f"/notes/{note_id}", json={"author": "Bob", "content": "Updated content"})
    assert put_res.json()["created_at"] == created_at
    assert put_res.json()["updated_at"] != created_at

def test_empty_search_and_blank_tags():
    # Whitespace-only tags should be stripped out cleanly
    res = client.post("/notes", json={
        "team": "eng",
        "author": "Alice",
        "title": "Clean Tags",
        "content": "Testing tag cleanup",
        "tags": ["  ", "valid-tag", ""]
    })
    assert res.status_code == 201
    assert res.json()["tags"] == ["valid-tag"]

    # Searching for something that doesn't exist returns an empty list (200 OK, not 404)
    empty_res = client.get("/notes?search=doesnotexist")
    assert empty_res.status_code == 200
    assert empty_res.json() == {"count": 0, "notes": []}
