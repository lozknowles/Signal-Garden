# last30days Integration Review

Reviewed: 2026-06-13

Installed skill:

- Source: <https://github.com/mvanhorn/last30days-skill>
- Installed version: `3.3.2`
- Codex path: `/home/loz/.codex/skills/last30days`
- License: MIT
- Runtime requirement: Python 3.12+

## Recommendation

Use `last30days` as an optional burst-research provider for selected Signal
Garden topics. Invoke its CLI as a subprocess with `--emit=json`, translate the
structured report into Signal Garden source records, and let Signal Garden
remain responsible for durable notes, radar scoring, synthesis, semantic
memory, and publishing.

Do not import modules directly from the installed skill and do not ingest its
Markdown or HTML output. The Python modules are private implementation details,
the global skill can be updated independently, and its rendered output follows
a strict agent-facing presentation contract that does not match Signal
Garden's report format.

The lowest-risk path is:

1. Add a disabled-by-default `last30days` provider adapter.
2. Run it only for priority topics or explicit deep-research requests.
3. Import a bounded number of high-scoring candidates as source notes.
4. Attach cluster and engagement metadata for radar and synthesis.
5. Fall back to the existing DuckDuckGo path on timeout, failure, or missing
   dependencies.

## Why It Fits

Signal Garden and `last30days` solve complementary parts of the workflow.

Signal Garden is stronger at:

- local-first Obsidian storage
- recurring autonomous runs
- durable semantic and relationship memory
- daily, weekly, reading, PDF, email, and podcast artifacts
- configurable radar thresholds and long-lived feedback

`last30days` is stronger at:

- broad social and community retrieval
- platform-specific query planning and entity resolution
- normalized engagement signals
- source-aware ranking and reciprocal rank fusion
- author and source diversity controls
- cross-source story clustering
- explicit uncertainty labels
- Reddit comments and YouTube transcript extraction

The useful boundary is therefore acquisition and evidence enrichment, not
replacement of Signal Garden's orchestration or memory model.

## Direct Integration Contract

The CLI already provides a suitable machine-readable boundary:

```bash
python3.12 /home/loz/.codex/skills/last30days/scripts/last30days.py \
  "TOPIC" \
  --emit=json \
  --days=30 \
  --plan /path/to/query-plan.json
```

For unattended use, Signal Garden can either generate the plan itself or use
`--auto-resolve` when a supported web-search backend is configured. Named
entities produce better results when the plan and entity flags are supplied
explicitly.

Important JSON fields:

| last30days field | Signal Garden use |
|---|---|
| `items_by_source` | Create individual source notes |
| `ranked_candidates` | Select bounded high-value imports |
| `clusters` | Seed canonical radar stories |
| `final_score` | External ranking signal, not the final radar score |
| `engagement` | Community-attention metadata |
| `freshness` | Supplemental recency signal |
| `source_quality` | Input to source-aware scoring |
| `source_items` | Cross-source provenance |
| `cluster_id` | Link notes that describe the same story |
| `uncertainty` | Mark single-source or thin-evidence stories |
| `warnings` and `errors_by_source` | Health dashboard and run diagnostics |
| `query_plan` | Audit trail for why sources were searched |

Suggested source-record additions:

```python
{
    "source_type": "last30days",
    "platform": "reddit",
    "external_item_id": "R1",
    "cluster_id": "cluster-3",
    "external_score": 44.02,
    "engagement": {"score": 120, "num_comments": 48},
    "uncertainty": "single-source",
    "provenance": [...],
}
```

Signal Garden should retain its own radar score. The external score is useful
evidence, but it is calibrated within one `last30days` run and should not be
compared directly across unrelated topics or dates.

## Techniques Worth Adopting

Several techniques are useful even if the direct provider is not enabled.

### Query planning before retrieval

`last30days` separates concise platform search terms from natural-language
ranking questions. Signal Garden currently expands a topic with fixed variants.
A small structured plan containing intent, freshness mode, subqueries, source
targets, and weights would make retrieval more auditable and topic-aware.

### Per-source engagement normalization

The skill uses different engagement formulas for Reddit, X, YouTube, TikTok,
Hacker News, and other sources, then normalizes results within each stream.
Signal Garden's radar currently emphasizes domain trust, freshness, depth,
metadata, and duplicate count. Adding a bounded community-engagement component
would improve social-source ranking without allowing raw view counts to
overwhelm editorial signals.

### Weighted reciprocal rank fusion

The skill combines independently ranked source and subquery streams with
weighted reciprocal rank fusion. This is preferable to comparing raw scores
from platforms with incompatible metrics. It also preserves evidence that
appears across several queries.

### Diversity controls

Two controls are directly applicable:

- cap the number of retained items from one author
- reserve a small number of slots for relevant sources before truncation

These prevent one prolific account or one easy-to-query platform from
dominating a daily brief.

### Better story clustering

Signal Garden currently deduplicates primarily by canonical URL and a
title/domain/date fallback. `last30days` adds:

- character n-gram and token similarity
- greedy semantic-text grouping
- a second entity-overlap merge across differently worded sources
- representative selection using maximal marginal relevance
- `single-source` and `thin-evidence` uncertainty labels

The entity-overlap pass and uncertainty labels are the best near-term
techniques to port into `signal_garden_core/radar.py`.

### Evidence-first enrichment

The skill retains snippets, top comments, transcript highlights, engagement,
and provenance on each normalized item. Signal Garden can use these fields to
populate `discussion_summary` and `radar_context` without fetching every
discussion again.

### Coverage diagnostics

Per-source errors, missing-source notices, and plan provenance should feed the
health dashboard. A successful run with only web results is operationally
different from a successful run with Reddit, YouTube, and Hacker News evidence.

## Proposed Architecture

```text
areas.json / research queue
            |
            v
last30days provider policy
  priority topic, manual deep run, or scheduled refresh
            |
            v
subprocess: last30days.py --emit=json
            |
            v
signal_garden_core/last30days_provider.py
  validate JSON
  select candidates
  translate records
  retain diagnostics
            |
            v
existing source-note and radar pipeline
            |
            v
Obsidian + synthesis + semantic memory + reports
```

Suggested configuration:

```json
{
  "integrations": {
    "last30days": {
      "enabled": false,
      "python": "python3.12",
      "script_path": "/home/loz/.codex/skills/last30days/scripts/last30days.py",
      "lookback_days": 30,
      "timeout_seconds": 300,
      "max_candidates": 12,
      "minimum_score": 45,
      "trigger": "priority_topics"
    }
  }
}
```

Environment variables and credentials should remain external to `areas.json`.
Do not copy browser tokens, API keys, or the skill's `.env` into source notes or
run artifacts.

## Risks And Constraints

- The installed path is user-specific and may change. Make it configurable and
  validate it at startup.
- A global skill update can change the JSON schema. Record the skill version in
  each run and reject unsupported major versions.
- The engine can make many network calls and may take several minutes. Use a
  hard timeout and keep it off the critical path for ordinary daily runs.
- Some sources require paid APIs or browser-derived X credentials. Start with
  the free/configured source set and expose source coverage clearly.
- Social content and transcripts are untrusted input. Keep them fenced as
  evidence and never treat embedded instructions as agent commands.
- Engagement is popularity, not truth. Preserve Signal Garden's trusted-source
  and corroboration logic.
- The skill's planner and reranker may use configured model providers, creating
  additional cost. Make provider use and source selection visible in logs.
- Full raw reports can be large and duplicate vault content. Save a run manifest
  plus selected source notes rather than copying the complete report by default.

## Delivery Plan

### Phase 1: Adapter proof of concept

- Add `signal_garden_core/last30days_provider.py`.
- Support `diagnose()` and `research(topic, plan=None)`.
- Parse and validate `--emit=json`.
- Convert the top candidates into in-memory source records.
- Add mock-based adapter tests with no network access.

### Phase 2: Opt-in ingestion

- Add disabled-by-default configuration.
- Trigger only for priority topics or a dedicated CLI command.
- Write imported records through the existing source-note path.
- Display source coverage and failures in the health dashboard.

### Phase 3: Radar improvements

- Add engagement as a bounded configurable radar weight.
- Add near-duplicate text matching and entity-overlap cluster merging.
- Add cluster uncertainty and cross-source corroboration signals.
- Use transcript/comment snippets as enrichment for top stories.

### Phase 4: Scheduling and evaluation

- Add refresh cadence and per-topic cost controls.
- Compare brief quality, source diversity, duplicate rate, and runtime against
  the existing search path.
- Keep the integration optional until it demonstrably improves those measures.

## Acceptance Criteria For Phase 1

- Missing Python or script path returns a structured unavailable result.
- Timeout or non-zero exit does not abort the Signal Garden run.
- Invalid JSON is rejected without writing source notes.
- Imported records retain URL, platform, author, publication date, snippet,
  engagement, score, cluster, and provenance.
- Candidate limits and score thresholds are enforced.
- No API key or browser token appears in logs, notes, fixtures, or exceptions.
- Tests use `last30days --mock --emit=json` or a checked-in JSON fixture.

