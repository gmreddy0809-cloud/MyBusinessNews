#!/usr/bin/env python3
"""Inc42 startup and technology headline discovery through Google News RSS.

Discovery only: keep publisher-attributed headlines and Google News links.
Do not scrape or republish Inc42 article bodies, images, or descriptions.
"""
import re
from datetime import datetime, timezone, timedelta
from urllib.parse import urlencode, urlparse
from urllib.request import Request, urlopen
from xml.etree import ElementTree as ET

from rss_sources import cleanup, feed_date
from desk_coverage import local_business_match

DOMAIN = "inc42.com"
SEARCH = "https://news.google.com/rss/search"
QUERIES = (
    'site:inc42.com (startup OR funding OR venture capital OR investment) when:7d',
    'site:inc42.com (technology OR AI OR SaaS OR fintech OR deeptech) when:7d',
    'site:inc42.com (business OR companies OR IPO OR acquisition OR enterprise) when:7d',
    'site:inc42.com (Hyderabad OR Telangana OR "Andhra Pradesh" OR Vizag) when:7d',
)
SKIP = re.compile(r"\\b(cricket|football|horoscope|celebrity|movie review)\\b", re.I)
RELEVANT = re.compile(
    r"\\b(start.?ups?|funding|venture capital|\\bvc\\b|investments?|"
    r"technology|\\bai\\b|artificial intelligence|saas|fintech|deep.?tech|"
    r"enterprise|business|companies|company|ipo|acquisition|merger|"
    r"founder|unicorn|e.?commerce|consumer tech|gaming|health.?tech|"
    r"ed.?tech|mobility|manufactur|pharma|biotech|gccs?|global capability)\\b", re.I
)

def parse_feed(xml, now=None):
    now = now or datetime.now(timezone.utc)
    try:
        root = ET.fromstring(xml)
    except ET.ParseError:
        return []
    out = []
    for node in root.findall(".//item")[:100]:
        src = node.find("source")
        if src is None:
            continue
        host = (urlparse(src.get("url", "")).hostname or "").lower().removeprefix("www.")
        if host != DOMAIN:
            continue
        publisher = cleanup("".join(src.itertext())) or "Inc42"
        title = cleanup(node.findtext("title"))
        suffix = " - " + publisher.lower()
        if title.lower().endswith(suffix):
            title = title[: -len(suffix)].strip()
        if not 15 <= len(title) <= 300 or SKIP.search(title) or not RELEVANT.search(title):
            continue
        link = (node.findtext("link") or "").strip()
        parsed = urlparse(link)
        if parsed.scheme != "https" or parsed.hostname != "news.google.com":
            continue
        date = feed_date(node.findtext("pubDate"))
        if not date or date > now + timedelta(hours=2) or date < now - timedelta(days=7):
            continue
        region = local_business_match(title) or "india"
        desk = "regional-business" if region in ("hyderabad", "telangana", "andhra-pradesh") else "business"
        out.append({
            "id": link, "url": link, "title": title,
            "source": "Inc42 • Google News", "domain": DOMAIN,
            "region": region, "sector": "Startups & Technology",
            "desk": desk, "regional_business": desk == "regional-business",
            "seen": date.isoformat(), "time_basis": "google_rss",
            "origin": "google-news-rss", "link_type": "google-news-redirect",
            "language": "English", "sourcecountry": "India",
        })
    return out

def collect_inc42(cycle=None):
    rows = []
    successful = 0
    warnings = []
    for query in QUERIES:
        url = SEARCH + "?" + urlencode({"q": query, "hl": "en-IN", "gl": "IN", "ceid": "IN:en"})
        req = Request(url, headers={
            "User-Agent": "Mozilla/5.0 (compatible; MyBusinessNews/1.0; headline discovery)",
            "Accept": "application/rss+xml,application/xml,text/xml;q=0.9",
        })
        try:
            with urlopen(req, timeout=16) as response:
                xml = response.read(1_500_000)
            found = parse_feed(xml)
            rows.extend(found)
            successful += 1
            print("Inc42 discovery", len(found), "query:", query, flush=True)
        except Exception as exc:
            warnings.append(str(exc)[:150])
    unique = {row["url"]: row for row in rows}
    return list(unique.values()), {
        "accepted": len(unique), "successful_queries": successful,
        "queries": len(QUERIES), "discovery": "google-news-rss",
        "warnings": warnings,
    }

if __name__ == "__main__":
    found, report = collect_inc42()
    print(report)
