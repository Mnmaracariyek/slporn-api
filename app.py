from fastapi import FastAPI, HTTPException
from fastapi.responses import StreamingResponse, Response, HTMLResponse
import requests, csv, os
from db import init_db, upsert_video, update_detail, search, get_video, list_videos, count_videos
from scraper_lib import scrape_listing_page, scrape_video_detail, HEADERS

app = FastAPI(title="SLporn API", version="1.0")
conn = init_db()

def import_csv():
    if not os.path.exists("slporn_data.csv"): return 0
    n = 0
    with open("slporn_data.csv", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            slug = row["url"].replace("https://slporn.live/video/", "").strip("/")
            upsert_video(conn, {"slug": slug, "title": row["title"], "url": row["url"],
                "thumbnail": row["thumbnail"], "duration": row["duration"], "views": row["views"]})
            n += 1
    return n

@app.on_event("startup")
def startup():
    if count_videos(conn) == 0:
        n = import_csv()
        print(f"Imported {n} videos from CSV")

@app.get("/", response_class=HTMLResponse)
def home():
    total = count_videos(conn)
    html = """<html><head><title>SLporn API</title></head>
<body style="font-family:sans-serif;background:#111;color:#eee;padding:20px">
<h1>SLporn API</h1><p>Total videos: <b>""" + str(total) + """</b></p>
<h2>Endpoints</h2><ul>
<li><a href="/docs" style="color:#f66">/docs</a> - Interactive docs</li>
<li><a href="/api/search?q=threesome" style="color:#f66">/api/search?q=...</a></li>
<li><a href="/api/videos?page=1" style="color:#f66">/api/videos?page=1</a></li>
<li>/api/video/{slug} - Full detail</li>
<li>/api/video/{slug}/download - Stream MP4</li>
<li>/api/thumbnail/{slug} - Thumbnail</li>
<li>POST /api/scrape - Update</li>
</ul></body></html>"""
    return html


@app.get("/ui", response_class=HTMLResponse)
def ui():
    import os
    if os.path.exists("frontend.html"):
        with open("frontend.html", "r", encoding="utf-8") as f:
            return f.read()
    return "<h1>UI not found</h1>"

@app.get("/api/search")
def api_search(q: str, limit: int = 20):
    return {"query": q, "results": search(conn, q, limit)}

@app.get("/api/videos")
def api_list(page: int = 1, limit: int = 20):
    return {"page": page, "total": count_videos(conn), "results": list_videos(conn, page, limit)}

@app.get("/api/video/{slug}/download")
def api_download(slug: str):
    row = get_video(conn, slug)
    if not row: raise HTTPException(404, "Not found")
    if not row.get("video_url"):
        try:
            d = scrape_video_detail(slug); update_detail(conn, d); row = get_video(conn, slug)
        except Exception as e:
            raise HTTPException(500, f"Failed: {e}")
    if not row.get("video_url"): raise HTTPException(404, "No video URL")
    r = requests.get(row["video_url"], headers=HEADERS, stream=True, timeout=60)
    def iterfile():
        for chunk in r.iter_content(chunk_size=65536):
            yield chunk
    return StreamingResponse(iterfile(), media_type="video/mp4",
        headers={"Content-Disposition": f'attachment; filename="{slug}.mp4"'})

@app.get("/api/thumbnail/{slug}")
def api_thumb(slug: str):
    row = get_video(conn, slug)
    if not row or not row.get("thumbnail"): raise HTTPException(404, "No thumbnail")
    r = requests.get(row["thumbnail"], headers=HEADERS, timeout=20)
    return Response(content=r.content, media_type=r.headers.get("content-type", "image/webp"),
        headers={"Cache-Control": "public, max-age=86400"})

@app.get("/api/video/{slug}")
def api_detail(slug: str):
    row = get_video(conn, slug)
    if not row: raise HTTPException(404, "Not found")
    if not row.get("detail_fetched"):
        try:
            d = scrape_video_detail(slug); update_detail(conn, d); row = get_video(conn, slug)
        except Exception as e:
            raise HTTPException(500, f"Failed: {e}")
    return row

@app.post("/api/scrape")
def api_scrape(max_pages: int = 50):
    added, page = 0, 1
    while page <= max_pages:
        try: vids = scrape_listing_page(page)
        except Exception as e: return {"error": str(e), "page": page}
        if not vids: break
        for v in vids: upsert_video(conn, v); added += 1
        page += 1
    return {"pages_scraped": page - 1, "videos_processed": added, "total_in_db": count_videos(conn)}

if __name__ == "__main__":
    import uvicorn, os
    port = int(os.environ.get("PORT", 8080))
    uvicorn.run(app, host="0.0.0.0", port=port)

