import sqlite3
from pathlib import Path

class Database:
    def __init__(self, path):
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        self.path = path
        with self.connect() as db:
            db.execute("""CREATE TABLE IF NOT EXISTS sent_sets (
                fingerprint TEXT PRIMARY KEY,
                subject TEXT NOT NULL,
                difficulty TEXT NOT NULL,
                sent_at TEXT NOT NULL
            )""")
            db.execute("""CREATE TABLE IF NOT EXISTS runs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                created_at TEXT NOT NULL,
                pdf_path TEXT,
                status TEXT NOT NULL,
                details TEXT
            )""")

    def connect(self):
        return sqlite3.connect(self.path)

    def seen(self, fingerprint):
        with self.connect() as db:
            return db.execute(
                "SELECT 1 FROM sent_sets WHERE fingerprint=?", (fingerprint,)
            ).fetchone() is not None

    def mark_sent(self, items, sent_at):
        with self.connect() as db:
            db.executemany(
                "INSERT OR IGNORE INTO sent_sets VALUES (?, ?, ?, ?)",
                [(x["fingerprint"], x["subject"], x["difficulty"], sent_at) for x in items]
            )

    def log_run(self, created_at, pdf_path, status, details=""):
        with self.connect() as db:
            db.execute(
                "INSERT INTO runs(created_at,pdf_path,status,details) VALUES(?,?,?,?)",
                (created_at, pdf_path, status, details)
            )
