"""Free browser + Instagram app. Runs on GitHub Actions (no PC needed).

TASK=browse -> opens a URL in a real browser, saves screenshot + page text to out/
TASK=post   -> publishes an image to Instagram (official Graph API, business account)
"""
import os, re, sys, time, requests

TASK = os.getenv("TASK", "browse")
URL = os.getenv("URL", "").strip()
CAPTION = os.getenv("CAPTION", "")
IG_ID = os.getenv("IG_USER_ID", "")
TOKEN = os.getenv("IG_ACCESS_TOKEN", "")
API = "https://graph.facebook.com/v21.0"
os.makedirs("out", exist_ok=True)


def direct_url(u):
    """Turn a Google Drive share link into a direct image link."""
    m = re.search(r"/d/([\w-]+)", u) or re.search(r"[?&]id=([\w-]+)", u)
    return f"https://drive.google.com/uc?export=download&id={m.group(1)}" if m and "drive.google" in u else u


def browse():
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        b = p.chromium.launch()
        page = b.new_page(viewport={"width": 1280, "height": 900})
        page.goto(URL, wait_until="networkidle", timeout=60000)
        page.screenshot(path="out/page.png", full_page=True)
        open("out/page.txt", "w", encoding="utf-8").write(page.inner_text("body"))
        print("Title:", page.title())
        b.close()
    print("Saved out/page.png and out/page.txt (download from the run's Artifacts)")


def post():
    if not (IG_ID and TOKEN):
        sys.exit("Missing secrets IG_USER_ID / IG_ACCESS_TOKEN")
    img = direct_url(URL)
    r = requests.post(f"{API}/{IG_ID}/media", data={"image_url": img, "caption": CAPTION, "access_token": TOKEN})
    print(r.text)
    r.raise_for_status()
    cid = r.json()["id"]
    for _ in range(12):  # wait until Instagram finishes processing
        s = requests.get(f"{API}/{cid}", params={"fields": "status_code", "access_token": TOKEN}).json()
        if s.get("status_code") == "FINISHED":
            break
        time.sleep(5)
    r = requests.post(f"{API}/{IG_ID}/media_publish", data={"creation_id": cid, "access_token": TOKEN})
    print(r.text)
    r.raise_for_status()
    print("Posted!")


{"browse": browse, "post": post}[TASK]()
