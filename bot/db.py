import csv
import io

import aiosqlite

from . import config

SCHEMA = """
CREATE TABLE IF NOT EXISTS users(
  user_id INTEGER PRIMARY KEY, lang TEXT NOT NULL DEFAULT 'ru', username TEXT, first_name TEXT,
  created_at TEXT DEFAULT CURRENT_TIMESTAMP, last_seen TEXT DEFAULT CURRENT_TIMESTAMP, blocked INTEGER DEFAULT 0,
  started INTEGER NOT NULL DEFAULT 0);
CREATE TABLE IF NOT EXISTS leads(
  id INTEGER PRIMARY KEY, user_id INTEGER NOT NULL, kind TEXT NOT NULL, tier TEXT NOT NULL DEFAULT '',
  text TEXT NOT NULL DEFAULT '', phone TEXT NOT NULL DEFAULT '', created_at TEXT DEFAULT CURRENT_TIMESTAMP,
  UNIQUE(user_id, kind, tier, text));
CREATE TABLE IF NOT EXISTS questions(
  id INTEGER PRIMARY KEY, user_id INTEGER, question TEXT, answer TEXT, created_at TEXT DEFAULT CURRENT_TIMESTAMP);
CREATE TABLE IF NOT EXISTS admins(user_id INTEGER PRIMARY KEY);
"""


class DB:
    def __init__(self, path=None):
        self.path = str(path or config.DATA_DIR / "bot.db")
        self.c: aiosqlite.Connection | None = None

    async def open(self):
        self.c = await aiosqlite.connect(self.path)
        self.c.row_factory = aiosqlite.Row
        await self.c.execute("PRAGMA journal_mode=WAL")
        await self.c.executescript(SCHEMA)
        if "started" not in [r["name"] for r in await self._all("PRAGMA table_info(users)")]:
            # Everyone who came before this column begins again from the first screen.
            await self.c.execute("ALTER TABLE users ADD COLUMN started INTEGER NOT NULL DEFAULT 0")
        if config.ADMIN_ID:
            await self.c.execute("INSERT OR IGNORE INTO admins VALUES(?)", (config.ADMIN_ID,))
        await self.c.commit()
        return self

    async def close(self):
        await self.c.close()

    async def _all(self, sql, args=()):
        async with self.c.execute(sql, args) as cur:
            return await cur.fetchall()

    async def _one(self, sql, args=()):
        async with self.c.execute(sql, args) as cur:
            return await cur.fetchone()

    async def touch(self, user_id, lang, username, first_name):
        """Register or refresh a user. A language already chosen is kept."""
        await self.c.execute(
            "INSERT INTO users(user_id,lang,username,first_name) VALUES(?,?,?,?) ON CONFLICT(user_id) DO UPDATE SET "
            "username=excluded.username, first_name=excluded.first_name, last_seen=CURRENT_TIMESTAMP, blocked=0",
            (user_id, lang, username, first_name))
        await self.c.commit()

    async def first_start(self, user_id):
        """True once per person: they have not seen the first screen yet, and now they will."""
        cur = await self.c.execute("UPDATE users SET started=1 WHERE user_id=? AND started=0", (user_id,))
        await self.c.commit()
        return cur.rowcount > 0

    async def lang(self, user_id):
        r = await self._one("SELECT lang FROM users WHERE user_id=?", (user_id,))
        return r["lang"] if r else None

    async def set_lang(self, user_id, lang):
        await self.c.execute("UPDATE users SET lang=? WHERE user_id=?", (lang, user_id))
        await self.c.commit()

    async def add_lead(self, user_id, kind, tier="", text=""):
        """Returns True when the lead is new, False when the same person already sent the same one."""
        cur = await self.c.execute("INSERT OR IGNORE INTO leads(user_id,kind,tier,text) VALUES(?,?,?,?)",
                                   (user_id, kind, tier, text))
        await self.c.commit()
        return cur.rowcount > 0

    async def messages_today(self, user_id):
        return (await self._one("SELECT COUNT(*) FROM leads WHERE user_id=? AND kind='message' AND created_at>=date('now')",
                                (user_id,)))[0]

    async def my_leads(self, user_id):
        return [r["kind"] + (":" + r["tier"] if r["tier"] else "")
                for r in await self._all("SELECT kind,tier FROM leads WHERE user_id=?", (user_id,))]

    async def set_phone(self, user_id, phone):
        cur = await self.c.execute("UPDATE leads SET phone=? WHERE user_id=?", (phone, user_id))
        if not cur.rowcount:
            await self.c.execute("INSERT INTO leads(user_id,kind,phone) VALUES(?,'call',?)", (user_id, phone))
        await self.c.commit()

    async def leads(self, limit=10):
        return await self._all("SELECT l.*, u.username, u.first_name FROM leads l LEFT JOIN users u USING(user_id) "
                               "ORDER BY l.id DESC LIMIT ?", (limit,))

    async def leads_csv(self):
        rows = await self._all("SELECT l.id,l.created_at,l.kind,l.tier,l.text,l.phone,u.username,u.first_name,l.user_id "
                               "FROM leads l LEFT JOIN users u USING(user_id) ORDER BY l.id")
        f = io.StringIO()
        w = csv.writer(f, delimiter=";")
        w.writerow(["id", "date_utc", "kind", "ticket", "text", "phone", "username", "name", "telegram_id"])
        # A leading quote keeps spreadsheets from running user text as a formula.
        safe = lambda v: "'" + v if isinstance(v, str) and v[:1] in "=+-@\t\r" and v else v
        w.writerows([[safe(v) for v in r] for r in rows])
        return ("\ufeff" + f.getvalue()).encode()

    async def log_question(self, user_id, q, a):
        await self.c.execute("INSERT INTO questions(user_id,question,answer) VALUES(?,?,?)", (user_id, q, a))
        await self.c.commit()

    async def ai_counts(self, user_id):
        r = await self._one("SELECT COUNT(*) t, COALESCE(SUM(user_id=?),0) u FROM questions WHERE created_at>=date('now')",
                            (user_id,))
        return r["u"], r["t"]

    async def questions(self, limit=15):
        return await self._all("SELECT question FROM questions ORDER BY id DESC LIMIT ?", (limit,))

    async def stats(self):
        s = {}
        for key, sql in {
            "users": "SELECT COUNT(*) FROM users", "blocked": "SELECT COUNT(*) FROM users WHERE blocked=1",
            "today": "SELECT COUNT(*) FROM users WHERE last_seen>=date('now')",
            "week": "SELECT COUNT(*) FROM users WHERE created_at>=date('now','-7 day')",
            "questions": "SELECT COUNT(*) FROM questions",
        }.items():
            s[key] = (await self._one(sql))[0]
        s["leads"] = [(r["kind"], r["tier"], r["n"]) for r in await self._all(
            "SELECT kind,tier,COUNT(*) n FROM leads GROUP BY kind,tier ORDER BY n DESC")]
        return s

    async def audience(self, who):
        sql = {"all": "SELECT user_id FROM users WHERE blocked=0",
               "tickets": "SELECT DISTINCT user_id FROM leads JOIN users USING(user_id) WHERE kind='ticket' AND blocked=0",
               "awards": "SELECT DISTINCT user_id FROM leads JOIN users USING(user_id) WHERE kind='awards' AND blocked=0"}[who]
        return [r["user_id"] for r in await self._all(sql)]

    async def mark_blocked(self, user_id):
        await self.c.execute("UPDATE users SET blocked=1 WHERE user_id=?", (user_id,))
        await self.c.commit()

    async def admins(self):
        return [r["user_id"] for r in await self._all("SELECT user_id FROM admins")]

    async def add_admin(self, user_id):
        await self.c.execute("INSERT OR IGNORE INTO admins VALUES(?)", (user_id,))
        await self.c.commit()

    async def import_old(self, old_path):
        """Bring over the audience of the 2026 bot (its users.db)."""
        old = await aiosqlite.connect(f"file:{old_path}?mode=ro", uri=True)
        async with old.execute("SELECT user_id,lang,username,first_name,created_at FROM users") as cur:
            rows = [(r[0], "uk" if r[1] == "ua" else "ru", r[2], r[3], r[4]) for r in await cur.fetchall()]
        await old.close()
        await self.c.executemany(
            "INSERT OR IGNORE INTO users(user_id,lang,username,first_name,created_at) VALUES(?,?,?,?,?)", rows)
        await self.c.commit()
        return len(rows)
