import sqlite3
import json

DB_PATH = "slporn.db"

def init_db():
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    c = conn.cursor()
    c.execute("""CREATE TABLE IF NOT EXISTS videos (
        slug TEXT PRIMARY KEY, title TEXT, url TEXT, thumbnail TEXT,
        duration TEXT, views TEXT, description TEXT, video_url TEXT,
        categories TEXT, detail_fetched INTEGER DEFAULT 0,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP)""")
    c.execute("CREATE INDEX IF NOT EXISTS idx_title ON videos(title)")
    conn.commit()
    return conn

def upsert_video(conn, v):
    c = conn.cursor()
    c.execute("""INSERT INTO videos (slug, title, url, thumbnail, duration, views)
        VALUES (?, ?, ?, ?, ?, ?) ON CONFLICT(slug) DO UPDATE SET
        title=excluded.title, views=excluded.views, thumbnail=excluded.thumbnail""",
        (v["slug"], v["title"], v["url"], v["thumbnail"], v["duration"], v["views"]))
    conn.commit()

def update_detail(conn, d):
    c = conn.cursor()
    c.execute("""UPDATE videos SET description=?, video_url=?, categories=?, detail_fetched=1
        WHERE slug=?""", (d["description"], d["video_url"], json.dumps(d["categories"]), d["slug"]))
    conn.commit()

def search(conn, q, limit=20):
    c = conn.cursor()
    c.execute("""SELECT slug, title, thumbnail, duration, views, video_url FROM videos
        WHERE title LIKE ? OR description LIKE ? LIMIT ?""", (f"%{q}%", f"%{q}%", limit))
    cols = ["slug", "title", "thumbnail", "duration", "views", "video_url"]
    return [dict(zip(cols, r)) for r in c.fetchall()]

def get_video(conn, slug):
    c = conn.cursor()
    c.execute("SELECT * FROM videos WHERE slug=?", (slug,))
    row = c.fetchone()
    if not row: return None
    return dict(zip([d[0] for d in c.description], row))

def list_videos(conn, page=1, limit=20):
    c = conn.cursor()
    c.execute("""SELECT slug, title, thumbnail, duration, views FROM videos
        ORDER BY created_at DESC LIMIT ? OFFSET ?""", (limit, (page-1)*limit))
    cols = ["slug", "title", "thumbnail", "duration", "views"]
    return [dict(zip(cols, r)) for r in c.fetchall()]

def count_videos(conn):
    return conn.cursor().execute("SELECT COUNT(*) FROM videos").fetchone()[0]
