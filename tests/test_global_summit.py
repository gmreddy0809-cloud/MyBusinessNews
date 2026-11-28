import sys
import unittest
from datetime import datetime, timezone
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from global_summit import parse_feed
NOW=datetime(2026,11,28,12,tzinfo=timezone.utc)
def item(title,date="Sat, 28 Nov 2026 09:00:00 GMT"):
    return ('<item><title>'+title+'</title><link>https://news.google.com/rss/articles/abc</link><pubDate>'+
            date+'</pubDate><source url="https://telanganatoday.com">Telangana Today</source></item>')
class GlobalSummitTests(unittest.TestCase):
    def test_business_and_general_summit_routing(self):
        xml=('<rss><channel>'+item("Invest Telangana Global Summit 2026 attracts investment MoU")+
             item("Telangana Global Summit preparations underway")+'</channel></rss>').encode()
        rows=parse_feed(xml,NOW)
        self.assertEqual(len(rows),2)
        self.assertEqual(rows[0]["desk"],"regional-business")
        self.assertEqual(rows[1]["desk"],"regional-general")
        self.assertTrue(all(r["summit_event"]=="invest-telangana-global-summit-2026" for r in rows))
    def test_old_and_unrelated_items_excluded(self):
        xml=('<rss><channel>'+item("Invest Telangana Global Summit 2026 investments","Sat, 14 Nov 2026 09:00:00 GMT")+
             item("Hyderabad cricket match score")+'</channel></rss>').encode()
        self.assertEqual(parse_feed(xml,NOW),[])
if __name__=="__main__":unittest.main()
