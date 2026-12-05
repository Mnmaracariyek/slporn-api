import requests
from bs4 import BeautifulSoup

BASE_URL = "https://slporn.live"
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Safari/537.36",
    "Referer": "https://slporn.live/"
}

def fetch(url):
    r = requests.get(url, headers=HEADERS, timeout=20)
    r.raise_for_status()
    return r.text

def scrape_listing_page(page_num):
    url = f"{BASE_URL}/?page={page_num}" if page_num > 1 else BASE_URL + "/"
    soup = BeautifulSoup(fetch(url), "lxml")
    videos = []
    for a in soup.select('a.class_a[href^="/video/"]'):
        href = a.get("href")
        img = a.find("img")
        h3 = a.find("h3")
        title = h3.get_text(strip=True) if h3 else (img.get("alt", "") if img else "")
        thumbnail = img.get("src", "") if img else ""
        duration = ""
        for div in a.find_all("div"):
            cls = " ".join(div.get("class", []))
            if "bottom-1.5" in cls and "right-1.5" in cls:
                duration = div.get_text(strip=True)
                break
        views = ""
        for span in a.find_all("span"):
            t = span.get_text(strip=True)
            if "views" in t:
                views = t.replace("views", "").strip()
                break
        slug = href.replace("/video/", "").strip("/")
        videos.append({"slug": slug, "title": title, "url": BASE_URL + href,
                       "thumbnail": thumbnail, "duration": duration, "views": views})
    return videos

def scrape_video_detail(slug):
    url = f"{BASE_URL}/video/{slug}"
    soup = BeautifulSoup(fetch(url), "lxml")
    title_el = soup.find("title")
    title = title_el.get_text(strip=True) if title_el else ""
    desc = ""
    desc_meta = soup.find("meta", attrs={"name": "description"})
    if desc_meta:
        desc = desc_meta.get("content", "")
    video_url = ""
    source = soup.find("source")
    if source and source.get("src"):
        video_url = source.get("src")
    thumbnail = ""
    video_el = soup.find("video")
    if video_el:
        thumbnail = video_el.get("poster", "")
    views = ""
    for span in soup.find_all("span"):
        t = span.get_text(strip=True)
        if "views" in t and not views:
            views = t.replace("views", "").strip()
    categories = []
    for a in soup.select('a[href^="/categories/"]'):
        cat = a.get_text(strip=True)
        if cat and cat not in categories:
            categories.append(cat)
    return {"slug": slug, "title": title, "description": desc, "video_url": video_url,
            "thumbnail": thumbnail, "views": views, "categories": categories, "page_url": url}
