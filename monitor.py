import json
import os
import re
import requests
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta

NTFY_TOPIC = os.environ.get("NTFY_TOPIC", "r9-airtox-alerts")

FEEDS = [
    ("CARB", "https://ww2.arb.ca.gov/rss.xml"),
    ("BAAQMD", "https://www.baaqmd.gov/rss/news-releases"),
    ("SCAQMD", "https://www.aqmd.gov/home/news-events/rss-feeds/latest-updates"),
]

R9_ENTITIES = [
    "region 9",
    "region ix",
    "california",
    "arizona",
    "nevada",
    "hawaii",
    "guam",
    "american samoa",
    "mariana",
    "navajo",
    "tribal",
    "carb",
    "oehha",
    "calepa",
    "dpr",
    "baaqmd",
    "bay area air",
    "scaqmd",
    "south coast",
    "sjvapcd",
    "san joaquin",
    "smaqmd",
    "sdapcd",
    "san diego",
    "sbcapcd",
    "santa barbara",
    "azdeq",
    "maricopa",
    "pima",
    "ndep",
    "clark county",
    "hi doh",
    "chiquita",
]

TOXICS_TERMS = [
    "air toxics",
    "hazardous air pollutant",
    "hap",
    "neshap",
    "mact",
    "rtr",
    "ethylene oxide",
    "eto",
    "sterilizer",
    "rule 1405",
    "acrolein",
    "hexavalent chromium",
    "chromium vi",
    "cr(vi)",
    "chrome plating",
    "benzene",
    "1,3-butadiene",
    "butadiene",
    "diesel particulate",
    "diesel pm",
    "perchloroethylene",
    "perc",
    "trichloroethylene",
    "tce",
    "methylene chloride",
    "formaldehyde",
    "arsenic",
    "nickel",
    "cadmium",
    "lead smelter",
    "ab 617",
    "ocap",
    "ab 2588",
    "hot spots",
    "atcm",
    "oehha",
    "iris",
    "iur",
    "cancer risk",
    "reference exposure level",
    "rel",
    "harp",
    "harp 2",
    "aermod",
    "airtoxscreen",
    "mates vi",
    "fenceline",
    "fence-line",
]

URGENT_TERMS = [
    "ethylene oxide",
    "eto",
    "acrolein",
    "hexavalent chromium",
    "chromium vi",
    "chiquita",
    "ab 617",
    "emergency",
    "violation",
    "exceedance",
    "rule 1405",
]


def clean_html(text):
    return re.sub(r"<[^>]+>", "", text or "").strip()


def matches(text, require_r9=True):
    t = text.lower()
    has_toxics = any(k in t for k in TOXICS_TERMS)
    if not require_r9:
        return has_toxics
    return any(r in t for r in R9_ENTITIES) and has_toxics


def get_tier(text):
    t = text.lower()
    return "urgent" if any(u in t for u in URGENT_TERMS) else "normal"


def fetch_federal_register():
    since = (datetime.utcnow() - timedelta(days=30)).strftime("%Y-%m-%d")
    url = (
        "https://www.federalregister.gov/api/v1/documents.json"
        "?conditions[agencies][]=environmental-protection-agency"
        f"&conditions[publication_date][gte]={since}"
        "&order=newest&per_page=50"
    )
    items = []
    try:
        r = requests.get(url, timeout=15)
        for doc in r.json().get("results", []):
            title = doc.get("title", "")
            abstract = doc.get("abstract") or doc.get("action") or ""
            if matches(f"{title} {abstract}", require_r9=True):
                items.append(
                    {
                        "id": doc.get("document_number"),
                        "source": "Federal Register (EPA R9)",
                        "date": doc.get("publication_date", ""),
                        "title": title,
                        "summary": abstract[:240]
                        + ("..." if len(abstract) > 240 else ""),
                        "url": doc.get("html_url", ""),
                        "tier": get_tier(f"{title} {abstract}"),
                    }
                )
    except Exception as e:
        print("FR error:", e)
    return items


def fetch_rss(source_name, rss_url):
    items = []
    try:
        r = requests.get(
            rss_url, timeout=15, headers={"User-Agent": "Mozilla/5.0"}
        )
        root = ET.fromstring(r.content)
        for entry in root.findall(".//item")[:30]:
            title = clean_html(entry.findtext("title"))
            link = clean_html(entry.findtext("link"))
            desc = clean_html(entry.findtext("description"))
            pub = clean_html(entry.findtext("pubDate"))[:16]
            if matches(f"{title} {desc}", require_r9=False):
                items.append(
                    {
                        "id": link or title,
                        "source": source_name,
                        "date": pub,
                        "title": title,
                        "summary": desc[:240]
                        + ("..." if len(desc) > 240 else ""),
                        "url": link,
                        "tier": get_tier(f"{title} {desc}"),
                    }
                )
    except Exception as e:
        print(f"{source_name} RSS error:", e)
    return items


def main():
    seen = (
        set(json.load(open("seen_ids.json")))
        if os.path.exists("seen_ids.json")
        else set()
    )
    all_items = fetch_federal_register()
    for name, url in FEEDS:
        all_items.extend(fetch_rss(name, url))

    new_items = [i for i in all_items if i["id"] not in seen]
    for i in new_items:
        seen.add(i["id"])
        try:
            requests.post(
                f"https://ntfy.sh/{NTFY_TOPIC}",
                data=f"[{i['source']}] {i['title']}\n{i['url']}".encode(
                    "utf-8"
                ),
                headers={
                    "Title": "R9 AirTox Alert",
                    "Priority": "high" if i["tier"] == "urgent" else "default",
                },
                timeout=10,
            )
        except Exception as e:
            print("ntfy error:", e)

    with open("feed.json", "w") as f:
        json.dump(all_items[:50], f, indent=2)
    with open("seen_ids.json", "w") as f:
        json.dump(list(seen)[-500:], f, indent=2)
    print(f"Saved {len(all_items[:50])} total items ({len(new_items)} new).")


if __name__ == "__main__":
    main()
