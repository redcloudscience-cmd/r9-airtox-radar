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
    return "urgent" if any(u in t for u in URGENT_TERMS
