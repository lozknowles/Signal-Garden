import os
import tempfile
from datetime import datetime
from pathlib import Path
import unittest
from unittest import mock

from config_admin_web import extract_urls, normalize_clip, normalize_personal_source
from signal_garden_core.source_notes import (
    build_recent_source_digest,
    extract_source_note_record,
    normalize_datetime_for_diff,
    parse_iso_datetime,
)
from signal_garden_core.source_quality import (
    is_commercial_mobile_retail_source,
    source_rejection_reason,
)
from signal_garden_core.semantic import (
    concept_trend_delta,
    normalize_concept_record,
    normalize_relationship_record,
)
from signal_garden_core.radar import (
    build_story_radar_catalog,
    canonicalize_story_url,
    fetch_discussion_summary,
    explain_radar_difference,
    load_recent_radar_preview_samples,
    normalize_radar_config,
    radar_preset_config,
    score_story_record,
)
from signal_garden_core.personal_sources import (
    load_personal_sources,
    parse_feed_items,
)
from signal_garden_core.text import normalize_note_title, normalize_topic_label


PROJECT_PATH = Path(__file__).resolve().parents[1]
FIXTURE_PATH = PROJECT_PATH / "tests" / "fixtures"


class CoreModuleTests(unittest.TestCase):
    def test_text_helpers_preserve_research_agent_rules(self):
        self.assertEqual(normalize_topic_label("  AI   Agents "), "ai agents")
        self.assertEqual(normalize_note_title("A/B:C*D?"), "ABCD")

    def test_source_note_record_extracts_fixture_metadata(self):
        record = extract_source_note_record(
            FIXTURE_PATH / "sample_vault" / "Sources" / "Sample Source.md"
        )

        self.assertEqual(record["title"], "Sample Source")
        self.assertEqual(record["url"], "https://example.com/research")
        self.assertEqual(record["domain"], "example.com")
        self.assertIn("Sample Source", build_recent_source_digest([record]))

    def test_datetime_helpers_parse_api_and_local_values(self):
        parsed = parse_iso_datetime("2026-05-25T09:00:00Z")

        self.assertIsNotNone(parsed)
        self.assertIsNone(normalize_datetime_for_diff(None))
        self.assertIsInstance(
            normalize_datetime_for_diff(datetime(2026, 5, 25, 9, 0, 0)),
            datetime,
        )

    def test_mobile_retail_sources_are_rejected(self):
        record = {
            "domain": "tescomobile.com",
            "title": "Mobile Phones, Phone Contracts & SIM Only Deals",
            "description": "Commercial phone and SIM package sales page.",
        }

        self.assertTrue(is_commercial_mobile_retail_source(record))
        self.assertEqual(source_rejection_reason(record), "commercial-mobile-retail")

    def test_semantic_helpers_normalize_legacy_state(self):
        concept = normalize_concept_record(3)
        relationship = normalize_relationship_record({"weight": "2", "sightings": ["2026-05-25"]})

        self.assertEqual(concept["seen_count"], 3)
        self.assertEqual(relationship["weight"], 2)
        self.assertIn("delta", concept_trend_delta({"sightings": ["2026-05-25"]}))

    def test_personal_sources_parse_rss_feed_items(self):
        rss = """<?xml version="1.0"?>
        <rss version="2.0">
          <channel>
            <title>Example Feed</title>
            <item>
              <title>Useful post</title>
              <link>https://example.com/useful-post</link>
              <pubDate>Tue, 26 May 2026 08:00:00 GMT</pubDate>
              <description>A useful personal source.</description>
            </item>
          </channel>
        </rss>"""

        items = parse_feed_items(rss, {"title": "Example Feed"}, limit=2)

        self.assertEqual(items[0]["title"], "Useful post")
        self.assertEqual(items[0]["url"], "https://example.com/useful-post")

    def test_personal_sources_load_from_config(self):
        config = {
            "personal_sources": {
                "rss_feeds": [
                    {
                        "title": "Example Feed",
                        "url": "https://example.com/feed.xml",
                        "topic": "AI Agents"
                    }
                ],
                "blog_urls": [
                    "https://example.com/blog"
                ]
            }
        }

        sources = load_personal_sources(
            config,
            FIXTURE_PATH / "missing_inbox"
        )

        self.assertEqual(len(sources), 2)
        self.assertEqual(sources[0]["type"], "rss")

    def test_admin_helpers_extract_dropped_urls(self):
        text = "Read https://example.com/post and https://example.com/feed.xml."

        self.assertEqual(
            extract_urls(text),
            [
                "https://example.com/post",
                "https://example.com/feed.xml"
            ]
        )
        self.assertEqual(
            normalize_clip({"url": "https://example.com/a"})[0]["url"],
            "https://example.com/a"
        )
        self.assertEqual(
            normalize_personal_source(
                {
                    "type": "rss",
                    "feed_url": "https://example.com/feed.xml"
                }
            )[0]["feed_url"],
            "https://example.com/feed.xml"
        )

    def test_radar_helpers_canonicalize_and_dedupe_tracking_urls(self):
        record_a = {
            "id": "A",
            "title": "Signal Garden horizon",
            "note_title": "Signal Garden horizon",
            "full_title": "Signal Garden horizon",
            "url": "https://example.com/story?utm_source=newsletter&fbclid=abc",
            "domain": "example.com",
            "retrieved_at": "2026-05-26T10:00:00",
            "published": "2026-05-26T08:00:00",
            "description": "A useful article.",
            "content_excerpt": "A useful article about the radar.",
            "word_count": 800,
        }
        record_b = {
            "id": "B",
            "title": "Signal Garden horizon",
            "note_title": "Signal Garden horizon",
            "full_title": "Signal Garden horizon",
            "url": "https://example.com/story?utm_medium=email",
            "domain": "example.com",
            "retrieved_at": "2026-05-26T10:30:00",
            "published": "2026-05-26T08:00:00",
            "description": "A useful article.",
            "content_excerpt": "A useful article about the radar.",
            "word_count": 800,
        }

        self.assertEqual(
            canonicalize_story_url(record_a["url"]),
            "https://example.com/story"
        )

        radar_catalog = build_story_radar_catalog([record_a, record_b])

        self.assertEqual(len(radar_catalog), 1)
        self.assertEqual(radar_catalog[0]["duplicate_count"], 2)
        self.assertGreater(radar_catalog[0]["radar_score"], 0)
        self.assertIn(radar_catalog[0]["radar_label"], {"Background", "Watch"})

    def test_radar_scoring_rewards_fresh_and_discussed_items(self):
        now = datetime.now()
        record = {
            "id": "HN-1",
            "title": "Launch day for a useful tool",
            "note_title": "Launch day for a useful tool",
            "full_title": "Launch day for a useful tool",
            "url": "https://news.ycombinator.com/item?id=12345",
            "domain": "news.ycombinator.com",
            "retrieved_at": now.isoformat(),
            "published": now.isoformat(),
            "description": "Launch notes and context.",
            "content_excerpt": "A deep and useful explanation of the launch.",
            "word_count": 1200,
        }

        score, signals = score_story_record(record, duplicate_count=3)

        self.assertGreater(score, 5)
        self.assertIn("duplicates:3", signals)
        self.assertTrue(
            any(signal.startswith("fresh:") for signal in signals)
        )
        self.assertIn("trusted:news.ycombinator.com", signals)

    def test_radar_discussion_summary_extracts_top_hn_comments(self):
        class FakeResponse:
            def __init__(self, payload):
                self.payload = payload

            def raise_for_status(self):
                return None

            def json(self):
                return self.payload

        hn_item = {
            "kids": [101, 102, 103]
        }
        comments = {
            101: {"text": "<p>First comment.</p>"},
            102: {"text": "<p>Second comment.</p>"},
            103: {"text": "<p>Third comment.</p>"},
        }

        def fake_get(url, timeout=10, headers=None):
            if url.endswith("/v0/item/12345.json"):
                return FakeResponse(hn_item)

            comment_id = int(url.rsplit("/", 1)[-1].split(".")[0])
            return FakeResponse(comments[comment_id])

        with mock.patch(
            "signal_garden_core.radar.requests.get",
            side_effect=fake_get
        ):
            summary = fetch_discussion_summary(
                {
                    "url": "https://news.ycombinator.com/item?id=12345",
                    "domain": "news.ycombinator.com",
                }
            )

        self.assertIn("HN discussion:", summary)
        self.assertIn("First comment.", summary)

    def test_radar_threshold_dials_change_story_label(self):
        record = {
            "id": "Dial-1",
            "title": "Launch notes for a useful project",
            "note_title": "Launch notes for a useful project",
            "full_title": "Launch notes for a useful project",
            "url": "https://example.com/project",
            "domain": "github.com",
            "retrieved_at": datetime.now().isoformat(),
            "published": datetime.now().isoformat(),
            "description": "A concise launch announcement.",
            "content_excerpt": "This is a longer launch announcement with useful context.",
            "word_count": 1200,
        }

        low_threshold_catalog = build_story_radar_catalog(
            [record],
            radar_config={
                "thresholds": {
                    "hot": 0.5,
                    "strong": 0.25,
                    "watch": 0.1,
                }
            }
        )

        high_threshold_catalog = build_story_radar_catalog(
            [record],
            radar_config={
                "thresholds": {
                    "hot": 20,
                    "strong": 15,
                    "watch": 10,
                }
            }
        )

        self.assertEqual(low_threshold_catalog[0]["radar_label"], "Hot")
        self.assertEqual(high_threshold_catalog[0]["radar_label"], "Background")

    def test_radar_config_accepts_direct_block_and_custom_domain_weight(self):
        normalized = normalize_radar_config({
            "thresholds": {
                "hot": 7,
                "strong": 4,
                "watch": 2,
            },
            "weights": {
                "trusted_domains": {
                    "example.com": 3.0,
                }
            }
        })

        self.assertEqual(normalized["thresholds"]["hot"], 7.0)
        self.assertEqual(normalized["weights"]["trusted_domains"]["example.com"], 3.0)

        score, signals = score_story_record(
            {
                "id": "Custom-1",
                "title": "Example domain story",
                "note_title": "Example domain story",
                "full_title": "Example domain story",
                "url": "https://example.com/story",
                "domain": "example.com",
                "retrieved_at": datetime.now().isoformat(),
                "published": datetime.now().isoformat(),
                "description": "A useful story.",
                "content_excerpt": "A useful story with enough detail to be interesting.",
                "word_count": 900,
            },
            radar_config=normalized,
        )

        self.assertGreaterEqual(score, 4)
        self.assertIn("trusted:example.com", signals)

    def test_radar_preview_baseline_is_distinct_from_custom_settings(self):
        story = {
            "id": "Preview-1",
            "title": "Launch day for the news radar",
            "note_title": "Launch day for the news radar",
            "full_title": "Launch day for the news radar",
            "url": "https://example.com/radar",
            "domain": "example.com",
            "retrieved_at": datetime.now().isoformat(),
            "published": datetime.now().isoformat(),
            "description": "A launch announcement.",
            "content_excerpt": "The launch announcement includes the radar update.",
            "word_count": 600,
        }
        default_config = normalize_radar_config({})
        custom_config = normalize_radar_config({
            "thresholds": {
                "hot": 1.0,
                "strong": 0.8,
                "watch": 0.5,
            },
            "weights": {
                "trusted_domains": {
                    "example.com": 3.5,
                }
            }
        })

        baseline_score, _ = score_story_record(story, radar_config=default_config)
        custom_score, _ = score_story_record(story, radar_config=custom_config)

        self.assertNotEqual(custom_score, baseline_score)
        self.assertGreater(custom_score, baseline_score)

    def test_radar_preset_helpers_support_named_compare_and_explanations(self):
        balanced = radar_preset_config("balanced")
        aggressive = radar_preset_config("aggressive")

        self.assertEqual(balanced["thresholds"]["hot"], 5.5)
        self.assertLess(aggressive["thresholds"]["hot"], balanced["thresholds"]["hot"])

        explanation = explain_radar_difference(
            4.25,
            ["trusted:example.com", "fresh:6h", "duplicates:2"],
            3.0,
            ["trusted:example.com", "fresh:24h"],
        )

        self.assertEqual(explanation["delta"], 1.25)
        self.assertIn("higher by 1.25", explanation["summary"])
        self.assertIn("fresh:6h", explanation["added_signals"])
        self.assertIn("fresh:24h", explanation["removed_signals"])

    def test_recent_radar_preview_samples_only_return_fresh_source_notes(self):
        with tempfile.TemporaryDirectory() as tempdir:
            sources_dir = Path(tempdir) / "Sources"
            sources_dir.mkdir(parents=True)

            fresh_note = sources_dir / "Fresh Note.md"
            fresh_note.write_text(
                """---
title: Fresh Note
full_title: Fresh Note
url: https://example.com/fresh
domain: example.com
retrieved_at: '2026-05-25T09:00:00'
topic: AI Agents
source_type: web
tags:
- source
---

# Fresh Note

Fresh source note content.
""",
                encoding="utf-8",
            )
            old_note = sources_dir / "Old Note.md"
            old_note.write_text(
                """---
title: Old Note
full_title: Old Note
url: https://example.com/old
domain: example.com
retrieved_at: '2026-05-25T09:00:00'
topic: AI Agents
source_type: web
tags:
- source
---

# Old Note

Old source note content.
""",
                encoding="utf-8",
            )

            now = datetime.now().timestamp()
            os.utime(fresh_note, (now, now))
            os.utime(old_note, (now - 9 * 24 * 3600, now - 9 * 24 * 3600))

            samples = load_recent_radar_preview_samples(tempdir, hours=72, limit=10)

        self.assertEqual(len(samples), 1)
        self.assertEqual(samples[0]["title"], "Fresh Note")


if __name__ == "__main__":
    unittest.main()
