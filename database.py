"""SQLite for VC Glitch Bot."""
import sqlite3
import time
import config

def _conn():
    c = sqlite3.connect(config.DB_PATH)
    c.row_factory = sqlite3.Row
    return c

def init():
    with _conn() as c:
        c.executescript("""
        CREATE TABLE IF NOT EXISTS users(
            uid INTEGER PRIMARY KEY,
            username TEXT,
            premium_until REAL DEFAULT 0,
            session_str TEXT DEFAULT '',
            created REAL
        );
        CREATE TABLE IF NOT EXISTS vc_rooms(
            uid INTEGER PRIMARY KEY,
            chat_id INTEGER NOT NULL,
            status TEXT DEFAULT 'joined',
            joined_at REAL
        );
        """)
        c.execute("UPDATE users SET created=COALESCE(created,?) WHERE created IS NULL",
                  (time.time(),))

def touch(uid, username=""):
    with _conn() as c:
        c.execute("INSERT OR IGNORE INTO users(uid,username,created) VALUES(?,?,?)",
                  (uid, username, time.time()))
        c.execute("UPDATE users SET username=? WHERE uid=?", (username, uid))

def set_session(uid, session_str):
    with _conn() as c:
        c.execute("UPDATE users SET session_str=? WHERE uid=?", (session_str, uid))

def get_session(uid):
    with _conn() as c:
        r = c.execute("SELECT session_str FROM users WHERE uid=?", (uid,)).fetchone()
        return r["session_str"] if r else ""

def set_premium(uid, days=30):
    now = time.time()
    with _conn() as c:
        c.execute("INSERT OR IGNORE INTO users(uid,username,created) VALUES(?,?,?)",
                  (uid, "", now))
        r = c.execute("SELECT premium_until FROM users WHERE uid=?", (uid,)).fetchone()
        cur = r["premium_until"] if r and r["premium_until"] > now else now
        until = max(now + days * 86400, cur + days * 86400)
        c.execute("UPDATE users SET premium_until=? WHERE uid=?", (until, uid))

def is_premium(uid):
    with _conn() as c:
        r = c.execute("SELECT premium_until FROM users WHERE uid=?", (uid,)).fetchone()
        if not r:
            return False, 0
        rem = r["premium_until"] - time.time()
        return rem > 0, int(rem)

def add_vc(uid, chat_id):
    with _conn() as c:
        c.execute("INSERT OR REPLACE INTO vc_rooms(uid,chat_id,status,joined_at) VALUES(?,?,?,?)",
                  (uid, chat_id, "joined", time.time()))

def rm_vc(uid, chat_id):
    with _conn() as c:
        c.execute("DELETE FROM vc_rooms WHERE uid=? AND chat_id=?", (uid, chat_id))

def user_vcs(uid):
    with _conn() as c:
        return [dict(r) for r in c.execute("SELECT * FROM vc_rooms WHERE uid=?", (uid,))]

def count_vcs(uid):
    with _conn() as c:
        return c.execute("SELECT COUNT(*) FROM vc_rooms WHERE uid=?", (uid,)).fetchone()[0]

# ── SAVED ID LISTS ────────────────────────────────────────────────
import json

def add_id_list(uid, name, ids):
    """Store up to MAX_INVITE_IDS ids under a named list per user."""
    with _conn() as c:
        c.execute("CREATE TABLE IF NOT EXISTS id_lists(\n"
                  "    uid INTEGER,\n"
                  "    name TEXT,\n"
                  "    ids TEXT,\n"
                  "    created REAL,\n"
                  "    PRIMARY KEY(uid, name)\n)")
        c.execute("INSERT OR REPLACE INTO id_lists(uid,name,ids,created) VALUES(?,?,?,?)",
                  (uid, name, json.dumps(ids), time.time()))

def list_id_lists(uid):
    with _conn() as c:
        c.execute("CREATE TABLE IF NOT EXISTS id_lists(\n"
                  "    uid INTEGER,\n"
                  "    name TEXT,\n"
                  "    ids TEXT,\n"
                  "    created REAL,\n"
                  "    PRIMARY KEY(uid, name)\n)")
        rows = c.execute("SELECT name, ids FROM id_lists WHERE uid=? ORDER BY created DESC",
                         (uid,)).fetchall()
        out = []
        for r in rows:
            ids = json.loads(r["ids"])
            out.append({"name": r["name"], "count": len(ids), "ids": ids})
        return out

def get_id_list(uid, name):
    with _conn() as c:
        r = c.execute("SELECT ids FROM id_lists WHERE uid=? AND name=?",
                      (uid, name)).fetchone()
        return json.loads(r["ids"]) if r else []

def del_id_list(uid, name):
    with _conn() as c:
        c.execute("DELETE FROM id_lists WHERE uid=? AND name=?", (uid, name))
