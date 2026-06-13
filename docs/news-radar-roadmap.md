# News Radar Roadmap

This note captures the comparison between Signal Garden and Horizon, the AI-powered news radar at <https://github.com/Thysrael/Horizon>.

Signal Garden already has the durable research layer:

- local-first Obsidian storage
- semantic memory over concepts and relationships
- daily and weekly syntheses
- reading issues and audio handoff artifacts

Horizon is stronger at the radar layer:

- source breadth for news feeds and social platforms
- deduplication before briefing
- AI scoring and filtering
- background enrichment for important items
- conversation summaries
- bilingual briefings and multi-channel delivery

## Quick Wins

- Add story deduplication before synthesis.
- Add AI story scoring.
- Add a "new today" versus "already known" split.
- Add enrichment for high-priority stories.
- Add comment or discussion summaries where available.

## Medium Effort

- Add a radar-style triage dashboard.
- Add source-level tuning controls for thresholds, freshness, and weighting.
- Add optional bilingual briefing output.
- Add delivery channels such as email, webhook, or chat while keeping Obsidian as the source of truth.
- Add a setup wizard for easier first-run configuration.

## Larger Changes

- Make the pipeline explicitly modular: fetch, dedupe, score, enrich, summarize, publish.
- Add persistent story memory so follow-ups can attach to a story thread over time.
- Add an item graph connecting stories, people, companies, repositories, and concepts.
- Add source intelligence for trust, redundancy, freshness, and topic affinity.
- Add an emerging-topic detector that recognizes growing clusters rather than only individual high-value items.

## What Not To Copy Directly

- A news-site-first orientation that weakens the local-first research workflow.
- Pure firehose behavior without the semantic memory and synthesis layer.
- Extra publishing complexity that does not help the personal vault-centric workflow.

## Recommended Order

1. Deduplication and scoring.
2. Enrichment and discussion summaries.
3. Triage dashboard and source tuning.
4. Story memory and relationship graph.
5. Optional multilingual and multi-channel delivery.
