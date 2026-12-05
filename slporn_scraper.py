import requests
from bs4 import BeautifulSoup
import csv
import time

BASE_URL = "https://slporn.live"
HEADERS = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Safari/537.36"}

def scrape_page(page_num):
    url = f"{BASE_URL}/?page={page_num}" if page_num > 1 else BASE_URL + "/"
    print(f"  -> Fetching: {url}")
    try:
        res = requests.get(url, headers=HEADERS, timeout=20)
    except Exception as e:
        print(f"  ERROR: {e}")
        return []
    if res.status_code != 200:
        print(f"  Status {res.status_code}")
        return []
    soup = BeautifulSoup(res.text, "lxml")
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
        videos.append({"title": title, "url": BASE_URL + href, "thumbnail": thumbnail, "duration": duration, "views": views})
    return videos

def main():
    all_videos = []
    page = 1
    while True:
        print(f"[Page {page}]")
        vids = scrape_page(page)
        if not vids:
            break
        print(f"  Found {len(vids)}")
        all_videos.extend(vids)
        page += 1
        time.sleep(1.2)
    seen = set()
    unique = []
    for v in all_videos:
        if v["url"] not in seen:
            seen.add(v["url"])
            unique.append(v)
    with open("slporn_data.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["title", "url", "thumbnail", "duration", "views"])
        w.writeheader()
        w.writerows(unique)
    print(f"DONE - {len(unique)} videos")

if __name__ == "__main__":
    main()
