#!/usr/bin/env python3
"""Dedicated Invest Telangana Global Summit 2026 headline monitoring.

Google News is used for publisher-attributed headline discovery, not syndication.
Only dated links and source titles are indexed; no article bodies or images.
"""
import re
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone, timedelta
from urllib.parse import urlencode, urlparse
from urllib.request import Request, urlopen
from xml.etree import ElementTree as ET

from rss_sources import cleanup, feed_date

RSS = "https://news.google.com/rss/search"
QUERIES = (
    '"Invest Telangana Global Summit" when:30d',
    '"Telangana Rising" "summit" when:30d',
    '"Telangana Global Summit" when:30d',
    '"తెలంగాణ" "గ్లోబల్ సమ్మిట్" when:30d',
    '"ఇన్వెస్ట్ తెలంగాణ" when:30d',
    '("Bharat Future City" OR "Future City") (summit OR investors OR MoU OR expo) when:30d',
    '(Telangana OR Hyderabad) ("global summit" OR "summit 2026") (investments OR agreements OR policy) when:30d',
    '("Raksha Expo" OR "Startup Arena" OR "IndiaJoy") ("Telangana" OR "Global Summit") when:30d',
    '("Telangana Rising" OR "Invest Telangana") (MoU OR investment OR partnership OR projects OR agreements) when:30d',
    '("తెలంగాణ రైజింగ్" OR "తెలంగాణ గ్లోబల్") (పెట్టుబడులు OR ఒప్పందాలు OR కంపెనీలు OR సమ్మిట్) when:30d',
    '("Future City" OR "Telangana Rising") (delegates OR minister OR sessions OR keynote) when:30d',
)
EVENT = re.compile(r'(?i)telangana.{0,35}(global summit|rising|investment summit)|invest telangana|global summit.{0,35}telangana|భారత్ ఫ్యూచర్ సిటీ|ఇన్వెస్ట్ తెలంగాణ|తెలంగాణ రైజింగ్|తెలంగాణ.{0,20}(గ్లోబల్.?సమ్మిట్|రైజింగ్)|గ్లోబల్.?సమ్మిట్.{0,20}తెలంగాణ|bharat future city|raksha expo|startup arena')
CONTEXT = re.compile(r'(?i)summit|2026|invest|investment|mou|agreement|pledge|expo|industry|policy|భారత్ ఫ్యూచర్|సమ్మిట్|పెట్టుబడ|ఒప్పంద|పారిశ్రామిక')
BUSINESS = re.compile(r'(?i)invest|funding|capital|mou|agreement|deal|contract|startup|industrial|industry|manufactur|business|policy|company|companies|corporate|pharma|aerospace|defence|data cent|technology|employment|job creation|gdp|expansion|project|expo|పెట్టుబడ|ఒప్పంద|కంపెనీ|సంస్థ|పరిశ్రమ|పారిశ్రామిక|ఉద్యోగ|విస్తరణ|ప్రాజెక్టు|నిధులు')
YEAR_2025 = re.compile(r'(?i)(global summit|rising summit).{0,15}2025|2025.{0,15}(global summit|rising summit)')

def parse_feed(xml, now=None):
    now = now or datetime.now(timezone.utc)
    try:root = ET.fromstring(xml)
    except ET.ParseError:return []
    rows=[]
    for node in root.findall(".//item"):
        src=node.find("source")
        if src is None:continue
        publisher=cleanup("".join(src.itertext()))
        domain=(urlparse(src.attrib.get("url","")).hostname or "").lower().removeprefix("www.")
        if not publisher or not domain:continue
        title=cleanup(node.findtext("title"))
        if title.lower().endswith(" - "+publisher.lower()):
            title=title[:-(len(publisher)+3)].strip()
        if not 12<=len(title)<=280 or not EVENT.search(title) or not CONTEXT.search(title):continue
        if YEAR_2025.search(title) and not re.search(r'2026|this year|ఈసారి',title,re.I):continue
        link=cleanup(node.findtext("link"))
        parsed=urlparse(link)
        if parsed.scheme!="https" or parsed.hostname!="news.google.com":continue
        stamp=feed_date(node.findtext("pubDate"))
        if not stamp or stamp < datetime(2026,11,1,tzinfo=timezone.utc) or stamp > now+timedelta(hours=2):continue
        commercial=bool(BUSINESS.search(title))
        desk="regional-business" if commercial else "regional-general"
        rows.append({
            "id":link,"url":link,"title":title,"source":publisher+" • Google News",
            "domain":domain,"region":"hyderabad" if re.search("hyderabad|హైదరాబాద్",title,re.I) else "telangana",
            "sector":"Other Business" if commercial else "Regional General News",
            "desk":desk,"regional_business":commercial,"summit_event":"invest-telangana-global-summit-2026",
            "seen":stamp.isoformat(),"time_basis":"google_rss","origin":"google-news-rss",
            "language":"Telugu/English","sourcecountry":"India","link_type":"google-news-redirect"
        })
    return rows

def collect_global_summit(cycle=None):
    if cycle is None:cycle=int(datetime.now(timezone.utc).timestamp()//1800)
    # Cover all eight targeted searches per cycle; one failed search cannot stop others.
    selected = list(QUERIES)
    status={"queries":len(selected),"successful_feeds":0,"accepted":0,"by_source":{},"warnings":[]}
    found={}
    def fetch(q):
        url=RSS+"?"+urlencode({"q":q,"hl":"en-IN","gl":"IN","ceid":"IN:en"})
        try:
            req=Request(url,headers={"User-Agent":"Mozilla/5.0 (compatible; MyBusinessNews/1.0; news headline reader)","Accept":"application/rss+xml,application/xml,text/xml;q=0.9"})
            with urlopen(req,timeout=13) as response:payload=response.read(1_600_000)
            return parse_feed(payload),None
        except Exception as exc:
            return [],type(exc).__name__+": "+str(exc)[:100]
    with ThreadPoolExecutor(max_workers=4) as pool:
        for query,(rows,error) in zip(selected,pool.map(fetch,selected)):
            if error:
                status["warnings"].append(query+": "+error)
                print("Summit news discovery warning",query,error,file=sys.stderr)
                continue
            status["successful_feeds"]+=1
            for item in rows:
                found[item["url"]]=item
                status["by_source"][item["source"]]=status["by_source"].get(item["source"],0)+1
    status["accepted"]=len(found)
    return list(found.values()),status

if __name__=="__main__":
    print(collect_global_summit()[1])
