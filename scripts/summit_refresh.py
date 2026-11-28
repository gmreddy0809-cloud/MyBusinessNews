#!/usr/bin/env python3
"""Fast event-only refresh, preserving the other MyBusinessNews desks."""
import json
import os
from datetime import datetime, timezone
from pathlib import Path
from tempfile import NamedTemporaryFile

from global_summit import collect_global_summit
from merge_news_index import merge, SUMMIT_ID, SUMMIT_END

DEST=Path(__file__).resolve().parents[1]/"data"/"news.json"

def main():
    now=datetime.now(timezone.utc)
    if now>SUMMIT_END:
        print("Summit archive period completed; no change")
        return
    current=json.loads(DEST.read_text(encoding="utf-8"))
    try:
        articles,status=collect_global_summit()
    except Exception as exc:
        print("Summit source failed:",type(exc).__name__,str(exc)[:160])
        return
    if not status.get("successful_feeds"):
        print("All summit searches unavailable; retain original data")
        return
    candidate={"generated_at":now.isoformat(),"articles":articles}
    updated=merge(current,candidate)
    updated["source_status"]=dict(current.get("source_status") or {})
    updated["source_status"]["invest_telangana_global_summit"]=status
    updated["source_status"]["summit_fast_refresh"]={"checked_at":now.isoformat(),
        "accepted":len(articles),"successful_feeds":status["successful_feeds"]}
    with NamedTemporaryFile(mode="w",encoding="utf-8",dir=DEST.parent,delete=False) as output:
        json.dump(updated,output,ensure_ascii=False,separators=(",",":"))
        temp=Path(output.name)
    os.replace(temp,DEST)
    print("Summit refresh:",len(articles),"matches; total headlines",len(updated["articles"]))

if __name__=="__main__":
    main()
