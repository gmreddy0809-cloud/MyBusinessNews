import sys
import unittest
from datetime import datetime, timezone, timedelta
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from merge_news_index import merge, SUMMIT_ID, SUMMIT_END

def article(url, seen, summit=False):
    row={"url":url,"id":url,"title":"Telangana Global Summit agreement","seen":seen,"desk":"regional-business"}
    if summit:row["summit_event"]=SUMMIT_ID
    return row

class SummitRetentionTests(unittest.TestCase):
    def test_cutoff_end_is_december_12_in_ist(self):
        self.assertEqual(SUMMIT_END.isoformat(),"2026-12-12T18:29:59+00:00")

    def test_archive_flag_survives_duplicate_merging(self):
        recent=datetime.now(timezone.utc).isoformat()
        old={"generated_at":recent,"articles":[article("https://example.com/a",recent,True)]}
        incoming={"generated_at":recent,"articles":[article("https://example.com/a",recent,False)]}
        result=merge(old,incoming)["articles"]
        if datetime.now(timezone.utc)<=SUMMIT_END:
            self.assertEqual(result[0]["summit_event"],SUMMIT_ID)
        else:
            self.assertEqual(result,[])

    def test_non_summit_old_article_expires(self):
        old_stamp=(datetime.now(timezone.utc)-timedelta(days=8)).isoformat()
        obj={"generated_at":datetime.now(timezone.utc).isoformat(),"articles":[article("https://example.com/old",old_stamp)]}
        self.assertEqual(merge(obj,obj)["articles"],[])

if __name__=="__main__":unittest.main()
