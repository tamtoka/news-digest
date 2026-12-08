import sqlite3
from contextlib import closing


class Store:
    def __init__(self, path):
        path.parent.mkdir(parents=True, exist_ok=True)
        self.path = path
        with closing(sqlite3.connect(path)) as db, db:
            db.executescript("""
                CREATE TABLE IF NOT EXISTS items (
                    id INTEGER PRIMARY KEY,
                    title TEXT NOT NULL,
                    url TEXT NOT NULL UNIQUE,
                    source TEXT NOT NULL,
                    description TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );
                CREATE INDEX IF NOT EXISTS items_recent ON items(created_at DESC, id DESC);
                CREATE TABLE IF NOT EXISTS subscribers (chat_id INTEGER PRIMARY KEY);
            """)

    def save(self, rows):
        with closing(sqlite3.connect(self.path)) as db, db:
            db.executemany("""
                INSERT INTO items(title, url, source, description, created_at)
                VALUES (?, ?, ?, ?, ?) ON CONFLICT(url) DO NOTHING
            """, rows)
            return db.total_changes

    def latest(self, since=""):
        with closing(sqlite3.connect(self.path)) as db:
            return db.execute("""
                SELECT title, url, source FROM items
                WHERE created_at >= ?
                ORDER BY created_at DESC, id DESC LIMIT 5
            """, (since,)).fetchall()

    def subscribe(self, chat_id):
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute("INSERT OR IGNORE INTO subscribers(chat_id) VALUES (?)", (chat_id,))

    def unsubscribe(self, chat_id):
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute("DELETE FROM subscribers WHERE chat_id = ?", (chat_id,))

    def subscribers(self):
        with closing(sqlite3.connect(self.path)) as db:
            return [row[0] for row in db.execute("SELECT chat_id FROM subscribers")]
