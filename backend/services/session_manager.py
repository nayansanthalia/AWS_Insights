import sqlite3
import json
import uuid
import os
from typing import List, Dict, Any

DB_PATH = "./backend/data/sessions.db"

def init_db():
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute('''
        CREATE TABLE IF NOT EXISTS sessions (
            session_id TEXT PRIMARY KEY,
            history TEXT,
            state TEXT,
            extracted_data TEXT,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    conn.commit()
    conn.close()

def get_session(session_id: str) -> Dict[str, Any]:
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("SELECT session_id, history, state, extracted_data FROM sessions WHERE session_id = ?", (session_id,))
    row = c.fetchone()
    conn.close()
    
    if row:
        return {
            "session_id": row[0],
            "history": json.loads(row[1]),
            "state": row[2],
            "extracted_data": json.loads(row[3]) if row[3] else {}
        }
    return None

def create_session() -> str:
    session_id = str(uuid.uuid4())
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    initial_history = [] # Empty history
    c.execute(
        "INSERT INTO sessions (session_id, history, state, extracted_data) VALUES (?, ?, ?, ?)",
        (session_id, json.dumps(initial_history), "intake", "{}")
    )
    conn.commit()
    conn.close()
    return session_id

def update_session(session_id: str, history: List[Dict], state: str = "intake", extracted_data: Dict = None):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute(
        "UPDATE sessions SET history = ?, state = ?, extracted_data = ?, updated_at = CURRENT_TIMESTAMP WHERE session_id = ?",
        (json.dumps(history), state, json.dumps(extracted_data) if extracted_data else "{}", session_id)
    )
    conn.commit()
    conn.close()

# Initialize DB on import (safe for this scale)
init_db()
