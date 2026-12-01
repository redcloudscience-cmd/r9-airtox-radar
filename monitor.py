import hashlib, json, os, re
from datetime import datetime, timezone
import xml.etree.ElementTree as ET
import requests

TOPIC = os.environ.get("NTFY_TOPIC", "").strip()
SEEN_FILE = "seen_ids.json"
FEED_FILE = "feed.json"

URGENT_TERMS = ["flaring", "flare", "eruption", "violation", "abatement", "emergency", "leak"]
R9_TERMS = [
    "hazardous air pollutant", "neshap", "air toxics", "section 112", "ethylene oxide",
    "acrolein", "hexavalent chromium", "chromium", "benzene", "1,3-butadiene",
    "diesel particulate", "ab 617", "ab 2588", "region 9", "california", "bay area",
    "south coast", "san joaquin", "maricopa", "chiquita", "refinery", "landfill", "pesticide"
]

RSS_FEEDS = [
    ("EPA R9", "https://www.epa.gov/newsreleases/search/rss/location/region-9"),
    ("BAAQMD", "https://www.baaqmd.gov/news-and-events/page-resources/news-rss-feed"),
]

def load_json(path, default):
    if os.path.exists(path):
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    return default

def save_json(path, data):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)

def classify(text):
    t = text.lower()
    if any(k in t for k in URGENT_TERMS):
        return "urgent"
    if any(k in t for k in R9_TERMS):
        return "watch"
    return None

def send_ntfy(title, body, url, urgent=False):
    if not TOPIC:
        return
    requests.post(
        f"https://ntfy.sh/{TOPIC}",
        data=body.encode("utf-8"),
        headers={
            "Title": title[:120],
            "Priority": "high" if urgent else "default",
            "Tags": "rotating_light,warning" if urgent else "memo",
            "Click": url,
        },
        timeout=15,
    )
