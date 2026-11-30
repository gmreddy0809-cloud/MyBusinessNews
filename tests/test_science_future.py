"""Offline regression tests for the selective Science & Future desk."""
import sys
import unittest
from datetime import datetime, timezone

from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import science_future


class ScienceFutureTests(unittest.TestCase):
    def test_physical_ai_story_is_classified_and_source_credited(self):
        now = datetime(2026, 11, 30, 12, 0, tzinfo=timezone.utc)
        xml = b"""<rss><channel><item>
          <title>Indian startup demonstrates a new humanoid robot using physical AI - Example Science</title>
          <link>https://news.google.com/rss/articles/example</link>
          <pubDate>Mon, 30 Nov 2026 10:00:00 GMT</pubDate>
          <source url="https://example-science.com">Example Science</source>
        </item></channel></rss>"""
        rows = science_future.parse_feed(xml, "Robotics & Humanoids", "india", now)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["desk"], "science-future")
        self.assertEqual(rows[0]["region"], "india")
        self.assertEqual(rows[0]["source"], "Example Science • Google News")
        self.assertEqual(rows[0]["time_basis"], "google_rss")

    def test_hyderabad_research_gets_local_region(self):
        now = datetime(2026, 11, 30, 12, 0, tzinfo=timezone.utc)
        xml = b"""<rss><channel><item>
          <title>IIIT Hyderabad researchers develop AI-powered robot navigation system</title>
          <link>https://news.google.com/rss/articles/hyd</link>
          <pubDate>Mon, 30 Nov 2026 10:00:00 GMT</pubDate>
          <source url="https://research.example.org">Research Journal</source>
        </item></channel></rss>"""
        rows = science_future.parse_feed(xml, "AI & Physical AI", "hyderabad", now)
        self.assertEqual(rows[0]["region"], "hyderabad")

    def test_financial_and_low_signal_items_are_rejected(self):
        now = datetime(2026, 11, 30, 12, 0, tzinfo=timezone.utc)
        xml = b"""<rss><channel>
          <item><title>AI company shares surge after quarterly earnings</title>
            <link>https://news.google.com/rss/articles/stock</link>
            <pubDate>Mon, 30 Nov 2026 10:00:00 GMT</pubDate>
            <source url="https://markets.example.com">Markets Daily</source>
          </item>
          <item><title>Best AI tools: a beginner course and webinar guide</title>
            <link>https://news.google.com/rss/articles/course</link>
            <pubDate>Mon, 30 Nov 2026 10:00:00 GMT</pubDate>
            <source url="https://tools.example.com">Tools Daily</source>
          </item>
        </channel></rss>"""
        self.assertEqual(science_future.parse_feed(xml, "AI & Physical AI", "world", now), [])

    def test_wrong_link_host_is_rejected(self):
        now = datetime(2026, 11, 30, 12, 0, tzinfo=timezone.utc)
        xml = b"""<rss><channel><item>
          <title>Scientists report a major quantum computing research result</title>
          <link>https://example.com/article</link>
          <pubDate>Mon, 30 Nov 2026 10:00:00 GMT</pubDate>
          <source url="https://example.com">Example</source>
        </item></channel></rss>"""
        self.assertEqual(science_future.parse_feed(xml, "Quantum & Semiconductors", "world", now), [])


if __name__ == "__main__":
    unittest.main()
