import sqlite3
from contextlib import contextmanager

DB = "data.db"

@contextmanager
def conn():
    c = sqlite3.connect(DB)
    try:
        yield c
        c.commit()
    finally:
        c.close()

def init():
    with conn() as c:
        c.execute("""
            CREATE TABLE IF NOT EXISTS hosts (
                id INTEGER PRIMARY KEY,
                name TEXT UNIQUE NOT NULL,
                host TEXT NOT NULL,
                port INTEGER DEFAULT 22,
                user TEXT NOT NULL,
                key_path TEXT
            )
        """)

def add(name, host, user, port=22, key_path=None):
    with conn() as c:
        c.execute(
            "INSERT INTO hosts (name, host, port, user, key_path) VALUES (?, ?, ?, ?, ?)",
            (name, host, port, user, key_path),
        )

def list_hosts():
    with conn() as c:
        return c.execute(
            "SELECT name, host, port, user, key_path FROM hosts ORDER BY name"
        ).fetchall()

def get(name):
    with conn() as c:
        return c.execute(
            "SELECT name, host, port, user, key_path FROM hosts WHERE name = ?",
            (name,),
        ).fetchone()

def remove(name):
    with conn() as c:
        c.execute("DELETE FROM hosts WHERE name = ?", (name,))
