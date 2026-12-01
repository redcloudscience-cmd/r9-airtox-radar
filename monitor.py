import json, os, re, requests
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta

NTFY_TOPIC = os.environ.get("NTFY_TOPIC", "r9-airtox-alerts")

FEEDS = [
    ("CARB", "https://ww2.arb.ca.gov/rss.xml"),
    ("BAAQMD", "https://www.baaqmd.gov/rss/news-releases"),
    ("SCAQMD", "https://www.aqmd.gov/home/news-events/rss-feeds/latest-updates"),
]

# 1. Geographic / Agency Filter (Must match at least one for Federal Register items)
R9_ENTITIES = [
    "region 9", "region ix", "california", "arizona", "nevada", "hawaii",
    "guam", "american samoa", "mariana", "navajo", "tribal",
    "carb", "oehha", "calepa", "dpr", "department of pesticide regulation",
    "baaqmd", "bay area air
