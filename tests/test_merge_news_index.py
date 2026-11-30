"""Regression: news links survive later, older, or partial refreshes."""
import sys
import unittest
from datetime import datetime, timezone, timedelta
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from merge_news_index import merge

class MergeNewsTests(unittest.TestCase):
    def test_a_partial_refresh_cannot_erase_prior_news(self):
        now=datetime.now(timezone.utc)
        old={"generated_at":(now-timedelta(hours=1)).isoformat(),"articles":[
            {"url":"https://example.com/old","title":"Earlier Hyderabad GCC","seen":(now-timedelta(hours=3)).isoformat(),"desk":"regional-business"},
            {"url":"https://example.com/shared","title":"Verified business result","seen":(now-timedelta(minutes=65)).isoformat(),"snippet_te":"తెలుగు సారాంశం"},
        ]}
        late_job={"generated_at":(now-timedelta(hours=2)).isoformat(),"articles":[
            {"url":"https://example.com/shared","title":"Old feed headline","seen":(now-timedelta(hours=2,minutes=10)).isoformat()},
            {"url":"https://example.com/new","title":"New business announcement","seen":(now-timedelta(hours=2,minutes=5)).isoformat()},
        ]}
        result=merge(old,late_job)
        self.assertEqual(len(result["articles"]),3)
        self.assertEqual(result["generated_at"],old["generated_at"])
        rows={x["url"]:x for x in result["articles"]}
        self.assertEqual(rows["https://example.com/shared"]["title"],"Verified business result")
        self.assertEqual(rows["https://example.com/shared"]["snippet_te"],"తెలుగు సారాంశం")
    def test_latest_refresh_does_not_remove_old_desk(self):
        now=datetime.now(timezone.utc)
        before={"generated_at":(now-timedelta(hours=2)).isoformat(),"articles":[
            {"url":"https://example.com/ap","title":"AP general","desk":"regional-general","seen":(now-timedelta(hours=3)).isoformat()}
        ]}
        new={"generated_at":(now-timedelta(hours=1)).isoformat(),"articles":[
            {"url":"https://example.com/pf","title":"PF update","desk":"personal-finance","seen":(now-timedelta(minutes=80)).isoformat()}
        ]}
        result=merge(before,new)
        self.assertEqual(len(result["articles"]),2)
        self.assertEqual(result["generated_at"],new["generated_at"])

if __name__=="__main__":unittest.main()
