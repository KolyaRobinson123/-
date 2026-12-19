import aiosqlite
from datetime import datetime
from typing import Optional, List, Dict, Any
from config import DB_PATH


async def init_db():
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("""
            CREATE TABLE IF NOT EXISTS messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                chat_id INTEGER NOT NULL,
                message_id INTEGER NOT NULL,
                business_connection_id TEXT,
                from_user_id INTEGER,
                from_user_name TEXT,
                content_type TEXT,
                text TEXT,
                caption TEXT,
                file_id TEXT,
                local_path TEXT,
                is_view_once INTEGER DEFAULT 0,
                is_edited INTEGER DEFAULT 0,
                is_deleted INTEGER DEFAULT 0,
                original_text TEXT,
                date TEXT,
                edit_date TEXT,
                delete_date TEXT,
                UNIQUE(chat_id, message_id)
            )
        """)
        await db.execute("""
            CREATE TABLE IF NOT EXISTS connections (
                business_connection_id TEXT PRIMARY KEY,
                user_id INTEGER,
                user_name TEXT,
                is_enabled INTEGER DEFAULT 1,
                connected_at TEXT
            )
        """)
        await db.execute("""
            CREATE INDEX IF NOT EXISTS idx_messages_chat 
            ON messages(chat_id, message_id)
        """)
        await db.execute("""
            CREATE INDEX IF NOT EXISTS idx_messages_deleted 
            ON messages(is_deleted)
        """)
        await db.execute("""
            CREATE INDEX IF NOT EXISTS idx_messages_edited 
            ON messages(is_edited)
        """)
        await db.commit()


async def save_connection(connection_id: str, user_id: int, user_name: str, is_enabled: bool):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("""
            INSERT OR REPLACE INTO connections 
            (business_connection_id, user_id, user_name, is_enabled, connected_at)
            VALUES (?, ?, ?, ?, ?)
        """, (connection_id, user_id, user_name, int(is_enabled), datetime.now().isoformat()))
        await db.commit()


async def save_message(
    chat_id: int,
    message_id: int,
    business_connection_id: Optional[str],
    from_user_id: Optional[int],
    from_user_name: str,
    content_type: str,
    text: Optional[str] = None,
    caption: Optional[str] = None,
    file_id: Optional[str] = None,
    local_path: Optional[str] = None,
    is_view_once: bool = False,
    is_edited: bool = False,
    original_text: Optional[str] = None,
    edit_date: Optional[str] = None,
):
    async with aiosqlite.connect(DB_PATH) as db:
        # Если сообщение уже есть — обновляем (для правок)
        await db.execute("""
            INSERT INTO messages (
                chat_id, message_id, business_connection_id, from_user_id, from_user_name,
                content_type, text, caption, file_id, local_path, is_view_once,
                is_edited, original_text, date, edit_date
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(chat_id, message_id) DO UPDATE SET
                content_type = excluded.content_type,
                text = excluded.text,
                caption = excluded.caption,
                file_id = COALESCE(excluded.file_id, messages.file_id),
                local_path = COALESCE(excluded.local_path, messages.local_path),
                is_edited = excluded.is_edited,
                original_text = COALESCE(excluded.original_text, messages.original_text),
                edit_date = excluded.edit_date
        """, (
            chat_id, message_id, business_connection_id, from_user_id, from_user_name,
            content_type, text, caption, file_id, local_path, int(is_view_once),
            int(is_edited), original_text,
            datetime.now().isoformat(), edit_date
        ))
        await db.commit()


async def get_message(chat_id: int, message_id: int) -> Optional[Dict]:
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute(
            "SELECT * FROM messages WHERE chat_id = ? AND message_id = ?",
            (chat_id, message_id)
        ) as cursor:
            row = await cursor.fetchone()
            return dict(row) if row else None


async def mark_deleted(chat_id: int, message_id: int):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("""
            UPDATE messages SET is_deleted = 1, delete_date = ?
            WHERE chat_id = ? AND message_id = ?
        """, (datetime.now().isoformat(), chat_id, message_id))
        await db.commit()


async def get_messages(
    limit: int = 50,
    offset: int = 0,
    search: Optional[str] = None,
    filter_type: str = "all",  # all | deleted | edited | media
) -> List[Dict]:
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        query = "SELECT * FROM messages WHERE 1=1"
        params: list = []

        if filter_type == "deleted":
            query += " AND is_deleted = 1"
        elif filter_type == "edited":
            query += " AND is_edited = 1"
        elif filter_type == "media":
            query += " AND file_id IS NOT NULL"

        if search:
            query += " AND (text LIKE ? OR caption LIKE ? OR from_user_name LIKE ?)"
            s = f"%{search}%"
            params.extend([s, s, s])

        query += " ORDER BY id DESC LIMIT ? OFFSET ?"
        params.extend([limit, offset])

        async with db.execute(query, params) as cursor:
            rows = await cursor.fetchall()
            return [dict(r) for r in rows]


async def get_stats() -> Dict[str, Any]:
    async with aiosqlite.connect(DB_PATH) as db:
        async with db.execute("SELECT COUNT(*) FROM messages") as c:
            total = (await c.fetchone())[0]
        async with db.execute("SELECT COUNT(*) FROM messages WHERE is_deleted = 1") as c:
            deleted = (await c.fetchone())[0]
        async with db.execute("SELECT COUNT(*) FROM messages WHERE is_edited = 1") as c:
            edited = (await c.fetchone())[0]
        async with db.execute("SELECT COUNT(*) FROM messages WHERE file_id IS NOT NULL") as c:
            media = (await c.fetchone())[0]
        async with db.execute("SELECT COUNT(*) FROM messages WHERE is_view_once = 1") as c:
            view_once = (await c.fetchone())[0]
        async with db.execute("SELECT COUNT(*) FROM connections WHERE is_enabled = 1") as c:
            connections = (await c.fetchone())[0]

        return {
            "total": total,
            "deleted": deleted,
            "edited": edited,
            "media": media,
            "view_once": view_once,
            "connections": connections,
        }
