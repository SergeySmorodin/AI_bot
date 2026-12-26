import asyncio
import sqlite3
import threading
import time
from datetime import datetime

from config import (DAY_LIMIT, KEEP_DAYS, KEEP_MESSAGES, CLEANUP_INTERVAL, TZ)


class Store:
    def __init__(self, path):
        self.db = sqlite3.connect(path, check_same_thread=False)
        self.lock = threading.Lock()
        self.db.executescript("""
        CREATE TABLE IF NOT EXISTS muted (chat_id INTEGER, user_id INTEGER, PRIMARY KEY (chat_id, user_id));
        CREATE TABLE IF NOT EXISTS quiet (chat_id INTEGER PRIMARY KEY);
        CREATE TABLE IF NOT EXISTS daily (day TEXT PRIMARY KEY, count INTEGER NOT NULL);
        CREATE TABLE IF NOT EXISTS messages (chat_id INTEGER, user_id INTEGER, name TEXT,
            ts INTEGER, text TEXT);
        CREATE INDEX IF NOT EXISTS messages_chat ON messages (chat_id);
        CREATE INDEX IF NOT EXISTS messages_ts ON messages (ts);
        """)
        self._last_cleanup = time.time()

    def close(self):
        with self.lock:
            self.db.close()

    def _change(self, sql, *args):
        with self.lock, self.db:
            self.db.execute(sql, args)

    async def change(self, sql, *args):
        await asyncio.to_thread(self._change, sql, *args)

    def _found(self, sql, *args):
        with self.lock:
            return self.db.execute(sql, args).fetchone() is not None

    async def found(self, sql, *args):
        return await asyncio.to_thread(self._found, sql, *args)

    def _save(self, chat_id, user_id, name, text, now):
        with self.lock, self.db:
            self.db.execute("INSERT INTO messages VALUES (?, ?, ?, ?, ?)",
                            (chat_id, user_id, name, now, text[:500]))
            self.db.execute("DELETE FROM messages WHERE chat_id=? AND rowid <= ("
                            "SELECT rowid FROM messages WHERE chat_id=? ORDER BY rowid DESC "
                            "LIMIT 1 OFFSET ?)", (chat_id, chat_id, KEEP_MESSAGES))
            if now - self._last_cleanup >= CLEANUP_INTERVAL:
                self._last_cleanup = now
                self.db.execute("DELETE FROM messages WHERE ts < ?", now - KEEP_DAYS * 86400)
                self.db.execute("DELETE FROM daily WHERE day < ?",
                                time.strftime("%Y-%m-%d", time.gmtime(now - 30 * 86400)))

    async def save(self, chat_id, user_id, name, text):
        await asyncio.to_thread(self._save, chat_id, user_id, name, text, int(time.time()))

    def _transcript(self, chat_id, limit):
        lines, size = [], 0
        with self.lock:
            rows = self.db.execute(
                "SELECT name, ts, text FROM messages WHERE chat_id=? ORDER BY rowid DESC",
                (chat_id,))
            for name, ts, text in rows:
                line = f"[{datetime.fromtimestamp(ts, TZ):%d.%m %H:%M}] {name}: {text}"
                size += len(line) + 1
                if size > limit:
                    break
                lines.append(line)
        return "\n".join(reversed(lines))

    async def transcript(self, chat_id, limit):
        return await asyncio.to_thread(self._transcript, chat_id, limit)

    def _take_quota(self):
        day = time.strftime("%Y-%m-%d", time.gmtime())
        with self.lock, self.db:
            cur = self.db.execute(
                "INSERT INTO daily VALUES (?, 1) "
                "ON CONFLICT(day) DO UPDATE SET count = count + 1 WHERE count < ?",
                (day, DAY_LIMIT))
            return cur.rowcount == 1

    async def take_quota(self):
        return await asyncio.to_thread(self._take_quota)

    def _refund_quota(self):
        day = time.strftime("%Y-%m-%d", time.gmtime())
        with self.lock, self.db:
            self.db.execute("UPDATE daily SET count = MAX(0, count - 1) WHERE day=?", (day,))

    async def refund_quota(self):
        await asyncio.to_thread(self._refund_quota)
