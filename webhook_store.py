"""Lưu Chat ID nhận từ Webhook Zalo Bot Platform vào SQLite.

Dùng chung DATABASE_PATH với database.py (mặc định data/bot.sqlite3).
Chỉ lưu dữ liệu tối thiểu để lấy Chat ID nhóm: chat_id, chat_type,
tên nhóm (nếu payload có) và thời điểm nhận. Không lưu token/secret,
không lưu toàn bộ payload hay tên người gửi.
"""
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

from config import DATABASE_PATH


def _now_iso():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _clean(value, limit):
    """Cắt ngắn và gộp khoảng trắng thừa của chuỗi lấy từ payload."""
    text = " ".join(str(value or "").split())
    return text[:limit]


def _connect(path):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path, timeout=10)
    conn.row_factory = sqlite3.Row
    return conn


def init_store(path=None):
    """Tạo bảng webhook_chats nếu chưa có (idempotent)."""
    db_path = path or DATABASE_PATH
    with _connect(db_path) as db:
        db.execute(
            """CREATE TABLE IF NOT EXISTS webhook_chats (
                chat_id TEXT PRIMARY KEY,
                chat_type TEXT NOT NULL DEFAULT 'unknown',
                title TEXT NOT NULL DEFAULT '',
                last_message_text TEXT NOT NULL DEFAULT '',
                received_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )"""
        )


def save_chat(chat_id, chat_type="", title="", last_message_text="", path=None):
    """Lưu/cập nhật một Chat ID nhận từ Webhook bằng UPSERT.

    Trả True nếu đã lưu, False nếu chat_id rỗng.
    """
    chat_id = str(chat_id or "").strip()
    if not chat_id:
        return False
    chat_type = _clean(chat_type, 50) or "unknown"
    title = _clean(title, 200)
    last_message_text = _clean(last_message_text, 120)
    now = _now_iso()
    db_path = path or DATABASE_PATH
    init_store(db_path)
    with _connect(db_path) as db:
        db.execute(
            """INSERT INTO webhook_chats
                   (chat_id, chat_type, title, last_message_text, received_at, updated_at)
               VALUES (?, ?, ?, ?, ?, ?)
               ON CONFLICT(chat_id) DO UPDATE SET
                   chat_type = excluded.chat_type,
                   title = CASE WHEN excluded.title != ''
                                THEN excluded.title ELSE webhook_chats.title END,
                   last_message_text = CASE WHEN excluded.last_message_text != ''
                                THEN excluded.last_message_text
                                ELSE webhook_chats.last_message_text END,
                   updated_at = excluded.updated_at""",
            (chat_id, chat_type, title, last_message_text, now, now),
        )
    return True


def list_chats(path=None):
    """Danh sách chat đã lưu, mới nhất trước. Mỗi phần tử là dict."""
    db_path = path or DATABASE_PATH
    init_store(db_path)
    with _connect(db_path) as db:
        rows = db.execute(
            """SELECT chat_id, chat_type, title, last_message_text,
                      received_at, updated_at
               FROM webhook_chats
               ORDER BY updated_at DESC, received_at DESC, chat_id ASC"""
        ).fetchall()
    return [dict(row) for row in rows]
