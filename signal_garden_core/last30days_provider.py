from __future__ import annotations

import json
import subprocess
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlparse
from typing import Any


@dataclass(frozen=True)
class Last30DaysRunResult:
    """Structured output from the external last30days skill."""

    ok: bool
    report: dict[str, Any] | None
    stdout: str
    stderr: str
    returncode: int
    error: str | None = None


def default_script_path() -> Path:
    return Path("/home/loz/.codex/skills/last30days/scripts/last30days.py")


def build_command(
    topic: str,
    *,
    python_bin: str = "python3.12",
    script_path: str | Path | None = None,
    emit: str = "json",
    days: int = 30,
    plan: str | Path | None = None,
    extra_args: list[str] | None = None,
) -> list[str]:
    command = [
        python_bin,
        str(script_path or default_script_path()),
        topic,
        "--emit",
        emit,
        "--days",
        str(days),
    ]

    if plan:
        command.extend(["--plan", str(plan)])

    if extra_args:
        command.extend([str(arg) for arg in extra_args if str(arg).strip()])

    return command


def run_last30days(
    topic: str,
    *,
    python_bin: str = "python3.12",
    script_path: str | Path | None = None,
    emit: str = "json",
    days: int = 30,
    plan: str | Path | None = None,
    timeout_seconds: int = 300,
    extra_args: list[str] | None = None,
    cwd: str | Path | None = None,
) -> Last30DaysRunResult:
    command = build_command(
        topic,
        python_bin=python_bin,
        script_path=script_path,
        emit=emit,
        days=days,
        plan=plan,
        extra_args=extra_args,
    )

    completed = subprocess.run(
        command,
        cwd=str(cwd) if cwd is not None else None,
        capture_output=True,
        text=True,
        check=False,
        timeout=timeout_seconds,
    )

    payload = None
    error = None

    if completed.returncode == 0:
        try:
            payload = json.loads(completed.stdout)
        except json.JSONDecodeError as exc:
            error = f"Invalid JSON from last30days: {exc}"
    else:
        error = completed.stderr.strip() or f"last30days exited with code {completed.returncode}"

    return Last30DaysRunResult(
        ok=completed.returncode == 0 and payload is not None,
        report=payload,
        stdout=completed.stdout,
        stderr=completed.stderr,
        returncode=completed.returncode,
        error=error,
    )


def _first_non_empty(*values: object) -> str:
    for value in values:
        text = str(value or "").strip()
        if text:
            return text
    return ""


def _candidate_to_record(candidate: dict[str, Any], topic: str) -> dict[str, Any]:
    source_items = candidate.get("source_items") or []
    primary_item = source_items[0] if source_items else {}
    source_label = _first_non_empty(candidate.get("source"), primary_item.get("source"))
    title = _first_non_empty(candidate.get("title"), primary_item.get("title"), topic)
    url = _first_non_empty(candidate.get("url"), primary_item.get("url"))
    parsed_url = urlparse(url) if url else None
    note_title = title[:72]

    return {
        "title": note_title,
        "full_title": title,
        "note_title": note_title,
        "url": url,
        "domain": _first_non_empty(
            parsed_url.netloc.replace("www.", "") if parsed_url and parsed_url.netloc else "",
            primary_item.get("domain"),
            primary_item.get("container"),
        ),
        "retrieved_at": "",
        "topic": topic,
        "content": candidate.get("explanation") or candidate.get("snippet") or "",
        "source_type": "last30days",
        "source": source_label,
        "platforms": candidate.get("sources") or ([source_label] if source_label else []),
        "cluster_id": candidate.get("cluster_id") or "",
        "external_item_id": candidate.get("candidate_id") or candidate.get("item_id") or "",
        "external_score": candidate.get("final_score"),
        "engagement": primary_item.get("engagement") or {},
        "uncertainty": candidate.get("uncertainty"),
        "provenance": candidate.get("metadata", {}).get("provenance", []),
        "discussion_summary": primary_item.get("metadata", {}).get("discussion_summary", ""),
        "radar_context": primary_item.get("metadata", {}).get("radar_context", ""),
        "summary": candidate.get("snippet") or "",
        "metadata": {
            "external_source": "last30days",
            "candidate_id": candidate.get("candidate_id") or candidate.get("item_id") or "",
            "subquery_labels": candidate.get("subquery_labels") or [],
            "native_ranks": candidate.get("native_ranks") or {},
            "rrf_score": candidate.get("rrf_score"),
            "local_relevance": candidate.get("local_relevance"),
            "freshness": candidate.get("freshness"),
            "source_quality": candidate.get("source_quality"),
            "fun_score": candidate.get("fun_score"),
        },
    }


def import_last30days_report(
    report: dict[str, Any],
    *,
    topic: str | None = None,
    max_candidates: int = 12,
    minimum_score: float = 0.0,
) -> dict[str, Any]:
    topic_label = topic or str(report.get("topic") or "").strip() or "last30days"
    candidates = [
        candidate
        for candidate in report.get("ranked_candidates", [])
        if float(candidate.get("final_score") or 0.0) >= minimum_score
    ][:max_candidates]

    source_records = [
        _candidate_to_record(candidate, topic_label)
        for candidate in candidates
    ]

    diagnostics = {
        "topic": topic_label,
        "range_from": report.get("range_from", ""),
        "range_to": report.get("range_to", ""),
        "generated_at": report.get("generated_at", ""),
        "plan_source": report.get("artifacts", {}).get("plan_source", ""),
        "warnings": list(report.get("warnings") or []),
        "errors_by_source": dict(report.get("errors_by_source") or {}),
        "clusters": len(report.get("clusters") or []),
        "candidates": len(source_records),
        "sources": sorted(
            {
                source
                for candidate in report.get("ranked_candidates", [])
                for source in (candidate.get("sources") or [])
            }
        ),
    }

    return {
        "topic": topic_label,
        "source_records": source_records,
        "diagnostics": diagnostics,
    }


def render_last30days_note_body(record: dict[str, Any]) -> str:
    title = _first_non_empty(record.get("full_title"), record.get("title"), "last30days item")
    source = _first_non_empty(record.get("source"), "last30days")
    score = record.get("external_score")
    cluster_id = _first_non_empty(record.get("cluster_id"), "unclustered")
    snippet = _first_non_empty(record.get("summary"), record.get("content"), "")
    provenance = record.get("provenance") or []
    engagement = record.get("engagement") or {}

    lines = [
        f"# {title}",
        "",
        f"- Source: {source}",
        f"- Cluster: {cluster_id}",
    ]

    if score is not None:
        lines.append(f"- Score: {float(score):.2f}")

    if engagement:
        engagement_bits = []
        for key in ("score", "num_comments", "views", "likes", "reposts", "comments", "points", "postCount"):
            value = engagement.get(key)
            if value is not None:
                engagement_bits.append(f"{key}={value}")
        if engagement_bits:
            lines.append(f"- Engagement: {', '.join(engagement_bits)}")

    if record.get("uncertainty"):
        lines.append(f"- Uncertainty: {record.get('uncertainty')}")

    if record.get("platforms"):
        lines.append(f"- Platforms: {', '.join(str(item) for item in record.get('platforms', []) if str(item).strip())}")

    if snippet:
        lines.extend(["", snippet])

    if provenance:
        lines.extend(["", "## Provenance"])
        for entry in provenance[:5]:
            source_name = _first_non_empty(entry.get("source"), "source")
            native_rank = entry.get("native_rank")
            subquery_label = _first_non_empty(entry.get("subquery_label"), "primary")
            item_id = _first_non_empty(entry.get("item_id"), "")
            piece = f"- {source_name} / {subquery_label}"
            if native_rank is not None:
                piece += f" rank {native_rank}"
            if item_id:
                piece += f" ({item_id})"
            lines.append(piece)

    return "\n".join(lines).strip() + "\n"
