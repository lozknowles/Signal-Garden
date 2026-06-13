from datetime import datetime
from html import unescape as html_unescape
from math import log1p
from pathlib import Path
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit
import re

import requests

from signal_garden_core.source_notes import (
    normalize_datetime_for_diff,
    parse_iso_datetime,
)
from signal_garden_core.source_quality import source_rejection_reason
from signal_garden_core.text import normalize_topic_label


TRACKING_PARAMS = {
    "fbclid",
    "gclid",
    "mc_cid",
    "mc_eid",
    "ref",
    "ref_src",
    "utm_campaign",
    "utm_content",
    "utm_medium",
    "utm_source",
    "utm_term",
}

DEFAULT_RADAR_CONFIG = {
    "thresholds": {
        "hot": 5.5,
        "strong": 3.5,
        "watch": 2.0,
    },
    "weights": {
        "trusted_domains": {
            "arxiv.org": 2.0,
            "developer.android.com": 1.5,
            "developer.apple.com": 1.5,
            "docs.expo.dev": 1.0,
            "github.com": 1.0,
            "news.ycombinator.com": 1.0,
            "openai.com": 1.5,
            "reddit.com": 0.75,
            "reactnative.dev": 1.25,
            "web.dev": 1.0,
        },
        "freshness": {
            "6h": 2.0,
            "24h": 1.5,
            "72h": 1.0,
        },
        "depth": {
            "full": 1.25,
            "long": 0.75,
            "medium": 0.5,
        },
        "title": {
            "signal": 0.75,
            "generic": -0.25,
            "descriptive": 0.25,
        },
        "metadata": {
            "description": 0.25,
            "published": 0.25,
        },
        "duplicate_bonus_max": 1.5,
        "duplicate_bonus_scale": 0.55,
        "topic": {
            "new": 1.0,
            "emerging": 0.75,
            "active": 0.5,
        },
    },
}

TITLE_POSITIVE_MARKERS = [
    "announces",
    "benchmark",
    "explained",
    "guide",
    "launch",
    "official",
    "paper",
    "release",
    "report",
    "research",
    "tutorial",
]

TITLE_NEGATIVE_MARKERS = [
    "what is",
    "why ",
    "definition",
]


def _coerce_float(value, fallback):
    try:
        return float(value)
    except Exception:
        return float(fallback)


def normalize_radar_config(config=None):
    radar_config = {}
    config = config or {}

    radar_config["thresholds"] = dict(
        DEFAULT_RADAR_CONFIG["thresholds"]
    )
    radar_config["thresholds"].update(
        {
            key: value
            for key, value in dict(
                config.get("thresholds", {})
            ).items()
            if value is not None
        }
    )

    hot = _coerce_float(radar_config["thresholds"].get("hot", 5.5), 5.5)
    strong = _coerce_float(radar_config["thresholds"].get("strong", 3.5), 3.5)
    watch = _coerce_float(radar_config["thresholds"].get("watch", 2.0), 2.0)

    hot = max(hot, 0.2)
    strong = max(strong, watch + 0.1)
    strong = min(strong, hot - 0.1)
    strong = max(strong, 0.1)
    watch = min(watch, strong - 0.1)
    watch = max(watch, 0.0)

    radar_config["thresholds"].update(
        {
            "hot": round(hot, 2),
            "strong": round(strong, 2),
            "watch": round(watch, 2),
        }
    )

    weights = DEFAULT_RADAR_CONFIG["weights"]
    incoming_weights = dict(config.get("weights", {}))

    radar_weights = {
        "trusted_domains": dict(weights["trusted_domains"]),
        "freshness": dict(weights["freshness"]),
        "depth": dict(weights["depth"]),
        "title": dict(weights["title"]),
        "metadata": dict(weights["metadata"]),
        "duplicate_bonus_max": weights["duplicate_bonus_max"],
        "duplicate_bonus_scale": weights["duplicate_bonus_scale"],
        "topic": dict(weights["topic"]),
    }

    if isinstance(incoming_weights.get("trusted_domains"), dict):
        radar_weights["trusted_domains"].update(
            {
                key: value
                for key, value in incoming_weights["trusted_domains"].items()
                if value is not None
            }
        )

    for section in [
        "freshness",
        "depth",
        "title",
        "metadata",
        "topic",
    ]:
        if isinstance(incoming_weights.get(section), dict):
            radar_weights[section].update(
                {
                    key: value
                    for key, value in incoming_weights[section].items()
                    if value is not None
                }
            )

    for key in [
        "duplicate_bonus_max",
        "duplicate_bonus_scale",
    ]:
        if incoming_weights.get(key) is not None:
            radar_weights[key] = incoming_weights[key]

    radar_config["weights"] = radar_weights

    return radar_config


def radar_preset_config(name="balanced"):
    preset = normalize_radar_config({})
    preset_name = str(name or "balanced").strip().lower()

    if preset_name == "aggressive":
        preset["thresholds"].update(
            {
                "hot": 4.2,
                "strong": 2.8,
                "watch": 1.4,
            }
        )
        preset["weights"]["freshness"]["6h"] = 2.5
        preset["weights"]["freshness"]["24h"] = 1.8
        preset["weights"]["duplicate_bonus_max"] = 2.25
        preset["weights"]["duplicate_bonus_scale"] = 0.7
        preset["weights"]["topic"].update(
            {
                "new": 1.4,
                "emerging": 1.0,
                "active": 0.65,
            }
        )
    elif preset_name in {"noise_filtering", "noise-filtering", "noise"}:
        preset["thresholds"].update(
            {
                "hot": 6.5,
                "strong": 4.6,
                "watch": 2.6,
            }
        )
        preset["weights"]["freshness"]["6h"] = 1.8
        preset["weights"]["freshness"]["24h"] = 1.2
        preset["weights"]["duplicate_bonus_max"] = 1.2
        preset["weights"]["duplicate_bonus_scale"] = 0.45
        for domain in list(preset["weights"]["trusted_domains"].keys()):
            preset["weights"]["trusted_domains"][domain] = min(
                4.0,
                _coerce_float(
                    preset["weights"]["trusted_domains"][domain],
                    0
                ) + 0.35
            )
        preset["weights"]["title"].update(
            {
                "signal": 0.85,
                "generic": -0.35,
            }
        )
        preset["weights"]["topic"].update(
            {
                "new": 0.7,
                "emerging": 0.5,
                "active": 0.35,
            }
        )

    return normalize_radar_config(preset)


def canonicalize_story_url(url):
    if not url:
        return ""

    parsed = urlsplit(str(url).strip())

    if not parsed.scheme or not parsed.netloc:
        return str(url).strip()

    filtered_query = [
        (key, value)
        for key, value in parse_qsl(parsed.query, keep_blank_values=True)
        if key.lower() not in TRACKING_PARAMS
    ]

    normalized = parsed._replace(
        fragment="",
        query=urlencode(filtered_query, doseq=True)
    )

    return urlunsplit(normalized)


def story_title_signature(record):
    title = (
        record.get("full_title")
        or record.get("title")
        or record.get("note_title")
        or ""
    )
    return re.sub(
        r"[^a-z0-9]+",
        " ",
        str(title).lower()
    ).strip()


def story_dedup_key(record):
    canonical_url = canonicalize_story_url(record.get("url", ""))

    if canonical_url:
        return f"url:{canonical_url}"

    title_signature = story_title_signature(record)
    domain = (record.get("domain", "") or "").lower().strip()
    anchor = (
        parse_iso_datetime(record.get("published", ""))
        or parse_iso_datetime(record.get("retrieved_at", ""))
    )
    anchor_key = (
        anchor.date().isoformat()
        if anchor
        else ""
    )

    return "|".join(
        [
            f"title:{title_signature}",
            f"domain:{domain}",
            f"anchor:{anchor_key}"
        ]
    )


def _story_text_blob(record):
    return " ".join(
        [
            record.get("title", ""),
            record.get("full_title", ""),
            record.get("note_title", ""),
            record.get("description", ""),
            record.get("content_excerpt", "")
        ]
    ).lower()


def _story_depth_score(record, weights=None):
    weights = weights or DEFAULT_RADAR_CONFIG["weights"]["depth"]
    content_excerpt = record.get("content_excerpt", "") or ""
    word_count = record.get("word_count")

    try:
        word_count = int(word_count)
    except Exception:
        word_count = len(content_excerpt.split())

    if word_count >= 1800:
        return _coerce_float(weights.get("full", 1.25), 1.25), "depth:full"
    if word_count >= 900:
        return _coerce_float(weights.get("long", 0.75), 0.75), "depth:long"
    if word_count >= 400 or len(content_excerpt) >= 500:
        return _coerce_float(weights.get("medium", 0.5), 0.5), "depth:medium"

    return 0.0, ""


def _story_freshness_score(record, weights=None):
    weights = weights or DEFAULT_RADAR_CONFIG["weights"]["freshness"]
    published = parse_iso_datetime(record.get("published", ""))
    retrieved_at = parse_iso_datetime(record.get("retrieved_at", ""))
    age_anchor = published or retrieved_at

    if not age_anchor:
        return 0.0, ""

    age_anchor = normalize_datetime_for_diff(age_anchor)
    age_hours = max(
        (
            normalize_datetime_for_diff(
                datetime.now()
            ) - age_anchor
        ).total_seconds() / 3600,
        0
    )

    if age_hours <= 6:
        return _coerce_float(weights.get("6h", 2.0), 2.0), "fresh:6h"
    if age_hours <= 24:
        return _coerce_float(weights.get("24h", 1.5), 1.5), "fresh:24h"
    if age_hours <= 72:
        return _coerce_float(weights.get("72h", 1.0), 1.0), "fresh:72h"

    return 0.0, ""


def _story_title_score(record, weights=None):
    weights = weights or DEFAULT_RADAR_CONFIG["weights"]["title"]
    title_blob = (
        record.get("full_title", "")
        or record.get("title", "")
        or record.get("note_title", "")
    ).lower()

    score = 0.0
    signals = []

    if any(marker in title_blob for marker in TITLE_POSITIVE_MARKERS):
        score += _coerce_float(weights.get("signal", 0.75), 0.75)
        signals.append("title:signal")

    if any(marker in title_blob for marker in TITLE_NEGATIVE_MARKERS):
        score += _coerce_float(weights.get("generic", -0.25), -0.25)
        signals.append("title:generic")

    if len(record.get("note_title", "") or record.get("title", "")) > 60:
        score += _coerce_float(weights.get("descriptive", 0.25), 0.25)
        signals.append("title:descriptive")

    return score, signals


def score_story_record(
    record,
    duplicate_count=1,
    topic_coverage_lookup=None,
    radar_config=None
):
    radar_config = normalize_radar_config(radar_config)
    thresholds = radar_config["thresholds"]
    weights = radar_config["weights"]

    if source_rejection_reason(record):
        return -100.0, ["reject:source"]

    score = 0.0
    signals = []
    domain = (record.get("domain", "") or "").lower()

    for pattern, bonus in weights["trusted_domains"].items():
        if pattern in domain:
            score += bonus
            signals.append(f"trusted:{pattern}")
            break

    freshness_score, freshness_signal = _story_freshness_score(
        record,
        weights["freshness"]
    )
    if freshness_signal:
        score += freshness_score
        signals.append(freshness_signal)

    depth_score, depth_signal = _story_depth_score(
        record,
        weights["depth"]
    )
    if depth_signal:
        score += depth_score
        signals.append(depth_signal)

    title_score, title_signals = _story_title_score(
        record,
        weights["title"]
    )
    score += title_score
    signals.extend(title_signals)

    if record.get("description"):
        score += _coerce_float(weights["metadata"].get("description", 0.25), 0.25)
        signals.append("has:description")

    if record.get("published"):
        score += _coerce_float(weights["metadata"].get("published", 0.25), 0.25)
        signals.append("has:published")

    if duplicate_count > 1:
        duplicate_bonus = min(
            float(weights["duplicate_bonus_max"]),
            log1p(duplicate_count - 1) * float(weights["duplicate_bonus_scale"])
        )
        score += duplicate_bonus
        signals.append(f"duplicates:{duplicate_count}")

    if topic_coverage_lookup:
        topic_key = normalize_topic_label(record.get("topic", ""))
        topic_count = topic_coverage_lookup.get(topic_key)

        if topic_count is not None:
            if topic_count <= 1:
                score += float(weights["topic"]["new"])
                signals.append("topic:new")
            elif topic_count == 2:
                score += float(weights["topic"]["emerging"])
                signals.append("topic:emerging")
            elif topic_count == 3:
                score += float(weights["topic"]["active"])
                signals.append("topic:active")

    if score >= float(thresholds["hot"]):
        label = "Hot"
    elif score >= float(thresholds["strong"]):
        label = "Strong"
    elif score >= float(thresholds["watch"]):
        label = "Watch"
    else:
        label = "Background"

    return round(score, 2), [signal for signal in signals if signal]


def explain_radar_difference(current_score, current_signals, baseline_score, baseline_signals):
    current_signals = current_signals or []
    baseline_signals = baseline_signals or []
    added_signals = [
        signal for signal in current_signals
        if signal not in baseline_signals
    ]
    removed_signals = [
        signal for signal in baseline_signals
        if signal not in current_signals
    ]
    delta = round(float(current_score) - float(baseline_score), 2)

    if delta > 0:
        direction = "higher"
    elif delta < 0:
        direction = "lower"
    else:
        direction = "unchanged"

    if added_signals and removed_signals:
        summary = (
            f"The current settings score this story {direction} by {abs(delta):.2f} "
            f"because they add {', '.join(added_signals[:4])} and drop "
            f"{', '.join(removed_signals[:4])}."
        )
    elif added_signals:
        summary = (
            f"The current settings score this story {direction} by {abs(delta):.2f} "
            f"thanks to {', '.join(added_signals[:4])}."
        )
    elif removed_signals:
        summary = (
            f"The current settings score this story {direction} by {abs(delta):.2f} "
            f"because {', '.join(removed_signals[:4])} are no longer contributing."
        )
    else:
        summary = (
            f"The current settings score this story {direction} by {abs(delta):.2f} "
            f"without changing the visible signals."
        )

    return {
        "delta": delta,
        "added_signals": added_signals,
        "removed_signals": removed_signals,
        "summary": summary,
    }


def _clean_text(text, limit=260):
    cleaned = re.sub(r"<[^>]+>", " ", html_unescape(str(text or "")))
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    if len(cleaned) > limit:
        cleaned = cleaned[: limit - 1].rstrip() + "…"
    return cleaned


def _extract_hn_item_id(url):
    match = re.search(r"[?&]id=(\d+)", str(url))
    return match.group(1) if match else ""


def _fetch_hn_discussion_summary(record, max_comments=3):
    item_id = _extract_hn_item_id(record.get("url", ""))
    if not item_id:
        return ""

    try:
        response = requests.get(
            f"https://hacker-news.firebaseio.com/v0/item/{item_id}.json",
            timeout=10,
            headers={
                "User-Agent": "Signal Garden"
            }
        )
        response.raise_for_status()
        item = response.json()
    except Exception:
        return ""

    comment_ids = item.get("kids", [])[: max_comments * 3]
    snippets = []

    for comment_id in comment_ids:
        if len(snippets) >= max_comments:
            break

        try:
            response = requests.get(
                f"https://hacker-news.firebaseio.com/v0/item/{comment_id}.json",
                timeout=10,
                headers={
                    "User-Agent": "Signal Garden"
                }
            )
            response.raise_for_status()
            comment = response.json()
        except Exception:
            continue

        text = _clean_text(comment.get("text", ""))
        if not text:
            continue

        snippets.append(text)

    if not snippets:
        return ""

    return "HN discussion: " + " | ".join(snippets)


def _fetch_reddit_discussion_summary(record, max_comments=3):
    url = canonicalize_story_url(record.get("url", ""))
    if not url:
        return ""

    if "reddit.com" not in url.lower():
        return ""

    api_url = url.rstrip("/") + ".json?raw_json=1&limit=10"

    try:
        response = requests.get(
            api_url,
            timeout=10,
            headers={
                "User-Agent": "Signal Garden"
            }
        )
        response.raise_for_status()
        payload = response.json()
    except Exception:
        return ""

    if not isinstance(payload, list) or len(payload) < 2:
        return ""

    children = (
        payload[1]
        .get("data", {})
        .get("children", [])
    )
    comments = []

    for child in children:
        data = child.get("data", {})
        body = _clean_text(data.get("body", ""))
        if not body:
            continue
        comments.append(
            (
                int(data.get("score", 0) or 0),
                body
            )
        )

    comments.sort(
        key=lambda item: item[0],
        reverse=True
    )

    snippets = [
        comment
        for _, comment in comments[:max_comments]
    ]

    if not snippets:
        return ""

    return "Reddit discussion: " + " | ".join(snippets)


def fetch_discussion_summary(record, max_comments=3):
    domain = (record.get("domain", "") or "").lower()
    url = record.get("url", "").lower()

    if "news.ycombinator.com" in domain or "news.ycombinator.com" in url:
        return _fetch_hn_discussion_summary(record, max_comments=max_comments)

    if "reddit.com" in domain or "reddit.com" in url:
        return _fetch_reddit_discussion_summary(record, max_comments=max_comments)

    return ""


def summarize_story_context(record, max_length=260):
    title = (record.get("title", "") or record.get("note_title", "")).strip()
    description = (record.get("description", "") or "").strip()
    excerpt = (record.get("content_excerpt", "") or "").strip()

    parts = []
    if title:
        parts.append(title)
    if description and description != title:
        parts.append(description)
    elif excerpt:
        first_sentence = re.split(r"(?<=[.!?])\s+", excerpt)[0]
        if first_sentence and first_sentence != title:
            parts.append(first_sentence)

    if not parts:
        return ""

    text = " ".join(parts)
    text = re.sub(r"\s+", " ", text).strip()
    if len(text) > max_length:
        text = text[: max_length - 1].rstrip() + "…"

    return text


def build_story_radar_catalog(
    source_records,
    topic_coverage_lookup=None,
    enrich_limit=8,
    radar_config=None
):
    radar_config = normalize_radar_config(radar_config)
    groups = {}

    for record in source_records:
        key = story_dedup_key(record)
        group = groups.setdefault(
            key,
            {
                "key": key,
                "records": [],
                "domains": set(),
                "topics": set(),
            }
        )
        group["records"].append(record)

        if record.get("domain"):
            group["domains"].add(record.get("domain"))

        if record.get("topic"):
            group["topics"].add(record.get("topic"))

    radar_catalog = []

    for group in groups.values():
        records = group["records"]
        ranked_records = sorted(
            records,
            key=lambda record: (
                score_story_record(
                    record,
                    duplicate_count=len(records),
                    topic_coverage_lookup=topic_coverage_lookup,
                    radar_config=radar_config
                )[0],
                record.get("retrieved_at", "")
            ),
            reverse=True
        )

        canonical = dict(ranked_records[0])
        duplicate_ids = [
            record.get("id", "")
            for record in records
            if record.get("id", "")
        ]
        duplicate_titles = [
            record.get("title", "") or record.get("note_title", "")
            for record in records
            if record.get("title", "") or record.get("note_title", "")
        ]
        duplicate_urls = [
            canonicalize_story_url(record.get("url", ""))
            for record in records
            if canonicalize_story_url(record.get("url", ""))
        ]
        duplicate_domains = sorted(
            {
                record.get("domain", "")
                for record in records
                if record.get("domain", "")
            }
        )

        score, signals = score_story_record(
            canonical,
            duplicate_count=len(records),
            topic_coverage_lookup=topic_coverage_lookup,
            radar_config=radar_config
        )

        canonical.update(
            {
                "story_key": group["key"],
                "story_count": len(records),
                "story_variants": [
                    {
                        "id": record.get("id", ""),
                        "title": record.get("title", "") or record.get("note_title", ""),
                        "domain": record.get("domain", ""),
                        "url": canonicalize_story_url(record.get("url", "")),
                        "retrieved_at": record.get("retrieved_at", "")
                    }
                    for record in records
                ],
                "duplicate_ids": duplicate_ids,
                "duplicate_titles": duplicate_titles,
                "duplicate_urls": duplicate_urls,
                "duplicate_domains": duplicate_domains,
                "duplicate_count": len(records),
                "radar_score": score,
                "radar_signals": signals,
                "radar_label": (
                    "Hot" if score >= float(radar_config["thresholds"]["hot"]) else
                    "Strong" if score >= float(radar_config["thresholds"]["strong"]) else
                    "Watch" if score >= float(radar_config["thresholds"]["watch"]) else
                    "Background"
                ),
                "radar_context": summarize_story_context(canonical),
                "discussion_summary": "",
            }
        )

        radar_catalog.append(canonical)

    radar_catalog.sort(
        key=lambda item: (
            item.get("radar_score", 0.0),
            item.get("retrieved_at", "")
        ),
        reverse=True
    )

    for record in radar_catalog[:max(enrich_limit, 0)]:
        discussion_summary = fetch_discussion_summary(record)
        if discussion_summary:
            record["discussion_summary"] = discussion_summary

    return radar_catalog


def load_recent_radar_preview_samples(vault_path, hours=168, limit=12):
    sources_dir = Path(vault_path) / "Sources"
    if not sources_dir.exists():
        return []

    cutoff = datetime.now().timestamp() - (hours * 3600)
    samples = []

    for note_path in sorted(sources_dir.glob("*.md")):
        try:
            if note_path.stat().st_mtime < cutoff:
                continue
        except Exception:
            continue

        try:
            from signal_garden_core.source_notes import extract_source_note_record
        except Exception:
            continue

        record = extract_source_note_record(note_path)
        if not record or source_rejection_reason(record):
            continue

        samples.append(
            {
                "id": record.get("id", note_path.stem),
                "title": record.get("title", "") or record.get("note_title", "") or note_path.stem,
                "note_title": record.get("note_title", "") or record.get("title", "") or note_path.stem,
                "full_title": record.get("full_title", "") or record.get("title", "") or note_path.stem,
                "url": record.get("url", ""),
                "domain": record.get("domain", ""),
                "published": record.get("published", ""),
                "retrieved_at": record.get("retrieved_at", ""),
                "description": record.get("description", ""),
                "content_excerpt": record.get("content_excerpt", ""),
                "word_count": record.get("word_count"),
                "topic": record.get("topic", ""),
            }
        )

    samples.sort(
        key=lambda item: (
            item.get("retrieved_at", ""),
            item.get("published", "")
        ),
        reverse=True
    )

    return samples[:limit]
