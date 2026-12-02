"""Inc42 Google News RSS discovery tests."""
import sys
import unittest
from datetime import datetime, timezone
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import inc42

class Inc42Tests(unittest.TestCase):
    def test_accepts_inc42_startup_headline_and_keeps_source_attribution(self):
        now = datetime.now(timezone.utc)
        date = now.strftime("%a, %d %b %Y %H:%M:%S +0000")
        xml = ("""<rss><channel><item>
          <title>Indian startup raises $20 million in Series B funding - Inc42</title>
          <link>https://news.google.com/rss/articles/example</link>
          <pubDate>""" + date + """</pubDate>
          <source url="https://inc42.com/">Inc42</source>
        </item></channel></rss>""").encode("utf-8")
        rows = inc42.parse_feed(xml, now)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["source"], "Inc42 • Google News")
        self.assertEqual(rows[0]["domain"], "inc42.com")
        self.assertEqual(rows[0]["sector"], "Startups & Technology")
        self.assertEqual(rows[0]["desk"], "business")

    def test_rejects_other_publishers_and_undated_items(self):
        xml = b"""<rss><channel><item>
          <title>Startup raises funding for new technology - Inc42</title>
          <link>https://news.google.com/rss/articles/example</link>
          <source url="https://example.com/">Example</source>
        </item></channel></rss>"""
        self.assertEqual(inc42.parse_feed(xml), [])

if __name__ == "__main__":
    unittest.main()
