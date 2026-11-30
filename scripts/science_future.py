#!/usr/bin/env python3
"""Science & Future desk: selective, source-attributed research and innovation headlines.

Google News RSS is used for discovery, not publisher syndication. Store only
publisher-attributed headlines, the Google News click-through, and RSS date;
never copy article bodies or present press releases as independent reporting.
"""
import re
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone, timedelta
from urllib.parse import urlencode, urlparse
from urllib.request import Request, urlopen
from xml.etree import ElementTree as ET

from rss_sources import cleanup, first_text, feed_date

RSS_BASE = "https://news.google.com/rss/search"
MAX_BYTES = 1_500_000
TRUSTED_DOMAINS = (
    "nature.com", "science.org", "sciencemag.org", "phys.org", "sciencedaily.com",
    "technologyreview.com", "spectrum.ieee.org", "ieee.org", "wired.com", "arstechnica.com",
    "newscientist.com", "scientificamerican.com", "theconversation.com", "channelnewsasia.com",
    "techcrunch.com", "venturebeat.com", "theverge.com", "engadget.com", "zdnet.com", "cnet.com",
    "therobotreport.com", "roboticsbusinessreview.com", "hyderabadmail.com", "telanganatoday.com",
    "deccanherald.com", "newindianexpress.com", "financialexpress.com", "thehansindia.com", "reuters.com",
    "apnews.com", "bbc.com", "bbc.co.uk", "theguardian.com", "thehindu.com",
    "thehindubusinessline.com", "indianexpress.com", "timesofindia.indiatimes.com",
    "economictimes.indiatimes.com", "business-standard.com", "moneycontrol.com",
    "cnbctv18.com", "yourstory.com", "inc42.com", "the-ken.com", "theprint.in",
    "hindustantimes.com", "ndtv.com", "ndtvprofit.com", "indiatoday.in",
    "iiit.ac.in", "cie.iiit.ac.in", "iith.ac.in", "iitb.ac.in", "iitd.ac.in",
    "iisc.ac.in", "dst.gov.in", "meity.gov.in", "drdo.gov.in", "indiaai.gov.in",
    "startupindia.gov.in", "isro.gov.in", "nasa.gov", "science.nasa.gov", "pib.gov.in",
)

# Focused searches rotate through the half-hour collector. Local research gets
# explicit queries so Hyderabad/AP/Telangana work is not left to broad keywords.
SCIENCE_QUERIES = (
    ("AI & Physical AI", '("physical AI" OR "embodied AI" OR "artificial intelligence research") India when:7d', "india", "en-IN", "IN", "IN:en"),
    ("AI & Physical AI", '("physical AI" OR "embodied AI" OR "AI breakthrough" OR "AI research") when:7d', "world", "en-US", "US", "US:en"),
    ("Robotics & Humanoids", '(humanoid robot OR robotics research OR autonomous robot) India when:7d', "india", "en-IN", "IN", "IN:en"),
    ("Robotics & Humanoids", '(humanoid robots OR robotics breakthrough OR industrial robotics) when:7d', "world", "en-GB", "GB", "GB:en"),
    ("AI & Physical AI", '(Hyderabad AI research OR Hyderabad robotics OR IIIT Hyderabad AI) when:7d', "hyderabad", "en-IN", "IN", "IN:en"),
    ("Robotics & Humanoids", '(Telangana robotics OR Andhra Pradesh robotics OR physical AI policy) when:7d', "telugu", "en-IN", "IN", "IN:en"),
    ("Robotics & Humanoids", 'site:iiit.ac.in (robotics OR "artificial intelligence" OR "machine learning") when:7d', "hyderabad", "en-IN", "IN", "IN:en"),
    ("Robotics & Humanoids", 'site:iith.ac.in (robotics OR "artificial intelligence" OR research) when:7d', "telugu", "en-IN", "IN", "IN:en"),
    ("Quantum & Semiconductors", '(quantum computing research OR quantum technology breakthrough) India when:7d', "india", "en-IN", "IN", "IN:en"),
    ("Quantum & Semiconductors", '(quantum computing OR semiconductor research OR chip technology breakthrough) when:7d', "world", "en-US", "US", "US:en"),
    ("Biotech & Medicine", '(biotechnology research OR genomics discovery OR gene therapy research) India when:7d', "india", "en-IN", "IN", "IN:en"),
    ("Biotech & Medicine", '(biotechnology breakthrough OR genomics research OR medical science discovery) when:7d', "world", "en-GB", "GB", "GB:en"),
    ("Space & Astronomy", '(ISRO research OR Indian space science OR satellite technology) when:7d', "india", "en-IN", "IN", "IN:en"),
    ("Space & Astronomy", '(NASA discovery OR space science research OR astronomy discovery) when:7d', "world", "en-US", "US", "US:en"),
    ("Future Tech & Materials", '(fusion energy research OR battery breakthrough OR advanced materials science) India when:7d', "india", "en-IN", "IN", "IN:en"),
    ("Future Tech & Materials", '(fusion energy OR next generation battery OR advanced materials research) when:7d', "world", "en-GB", "GB", "GB:en"),
    ("Research & Discoveries", '(scientists discover OR scientific discovery OR peer reviewed research) India when:7d', "india", "en-IN", "IN", "IN:en"),
    ("Research & Discoveries", '(scientific discovery OR research breakthrough OR new species discovery) when:7d', "world", "en-US", "US", "US:en"),
)

SIGNAL = re.compile(
    r'\b(?:AI|artificial intelligence|physical AI|embodied AI|robot|robotics|humanoid|'
    r'autonomous|quantum|semiconductor|chip|science|scientist|research|study|discovery|'
    r'space|ISRO|NASA|astronom|biotech|genom|gene therapy|fusion energy|battery|'
    r'advanced materials|innovation|technology|machine learning|deep learning|'
    r'brain.?computer|medical research|clinical research|satellite|launch vehicle)\b',
    re.I,
)
LOW_SIGNAL = re.compile(
    r'\b(?:stock price|share price|earnings|quarterly results|IPO|funding round|'
    r'hiring|job opening|course|webinar|podcast|product review|best AI tools|'
    r'how to use|discount|coupon|sponsored content)\b',
    re.I,
)
LOCAL = (
    ("hyderabad", re.compile(r'\b(?:Hyderabad|Secunderabad|Gachibowli|IIIT Hyderabad)\b', re.I)),
    ("andhra-pradesh", re.compile(r'Andhra Pradesh|Visakhapatnam|Vizag|Amaravati|Vijayawada|Tirupati', re.I)),
    ("telangana", re.compile(r'\bTelangana\b|Warangal|Karimnagar|Sangareddy', re.I)),
)


def classify_region(title, hint):
    for region, pattern in LOCAL:
        if pattern.search(title):
            return region
    if hint == "telugu":
        return "india"
    if hint == "india":
        return "india"
    if re.search(r'\bIndia|Indian|ISRO\b', title, re.I):
        return "india"
    return "world"


def parse_feed(xml, category, region_hint="world", now=None):
    now = now or datetime.now(timezone.utc)
    try:
        root = ET.fromstring(xml)
    except ET.ParseError:
        return []
    found = []
    for node in root.findall(".//item")[:100]:
        source = node.find("source")
        if source is None:
            continue
        publisher = cleanup("".join(source.itertext()))
        hostname = (urlparse(source.attrib.get("url", "")).hostname or "").lower().removeprefix("www.")
        if not publisher or not hostname or "." not in hostname:
            continue
        if not any(hostname == domain or hostname.endswith("." + domain) for domain in TRUSTED_DOMAINS):
            continue
        title = cleanup(first_text(node, ["title"]))
        if title.lower().endswith(" - " + publisher.lower()):
            title = title[:-(len(publisher) + 3)].strip()
        if not 18 <= len(title) <= 280 or not SIGNAL.search(title) or LOW_SIGNAL.search(title):
            continue
        link = cleanup(first_text(node, ["link"]))
        parsed = urlparse(link)
        if parsed.scheme != "https" or parsed.hostname != "news.google.com":
            continue
        published = feed_date(first_text(node, ["pubDate"]))
        if not published or published > now + timedelta(hours=2) or published < now - timedelta(days=7):
            continue
        region = classify_region(title, region_hint)
        if region_hint == "hyderabad" and hostname.endswith("iiit.ac.in"):
            region = "hyderabad"
        found.append({
            "id": link, "url": link, "title": title,
            "source": publisher + " • Google News", "domain": hostname,
            "region": region, "sector": category,
            "seen": published.isoformat(), "time_basis": "google_rss",
            "sourcecountry": "India" if region_hint != "world" else "",
            "origin": "google-news-rss", "desk": "science-future",
            "language": "English", "link_type": "google-news-redirect",
        })
    return found


def collect_science_future(cycle=None):
    if cycle is None:
        cycle = int(datetime.now(timezone.utc).timestamp() // 1800)
    # Eight targeted searches each half-hour; all 18 search families rotate
    # through roughly 90 minutes. A quiet desk is intentional when nothing qualifies.
    per_run = 8
    chosen = [SCIENCE_QUERIES[(cycle * per_run + i) % len(SCIENCE_QUERIES)] for i in range(per_run)]
    report = {"queries": len(chosen), "successful_feeds": 0, "accepted": 0,
              "by_topic": {}, "by_source": {}, "warnings": []}

    def fetch(job):
        category, query, region_hint, hl, gl, ceid = job
        url = RSS_BASE + "?" + urlencode({"q": query, "hl": hl, "gl": gl, "ceid": ceid})
        try:
            req = Request(url, headers={
                "User-Agent": "Mozilla/5.0 (compatible; MyBusinessNews/1.0; selective science headline discovery)",
                "Accept": "application/rss+xml,application/xml,text/xml;q=0.9",
            })
            with urlopen(req, timeout=14) as response:
                xml = response.read(MAX_BYTES)
            return category, parse_feed(xml, category, region_hint), None
        except Exception as exc:
            return category, [], type(exc).__name__ + ": " + str(exc)[:100]

    found = {}
    with ThreadPoolExecutor(max_workers=4) as pool:
        for category, rows, error in pool.map(fetch, chosen):
            if error:
                report["warnings"].append(category + ": " + error)
                print("Science & Future discovery warning", category, error, file=sys.stderr, flush=True)
                continue
            report["successful_feeds"] += 1
            report["by_topic"][category] = report["by_topic"].get(category, 0) + len(rows)
            for row in rows:
                found[row["url"]] = row
                report["by_source"][row["source"]] = report["by_source"].get(row["source"], 0) + 1
    report["accepted"] = len(found)
    return list(found.values()), report


if __name__ == "__main__":
    rows, status = collect_science_future()
    print("Science & Future:", len(rows), "items", status, flush=True)
