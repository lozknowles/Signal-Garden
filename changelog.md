# Changelog

## Unreleased

- Broadened the daily source collector so an empty `Sources/` folder falls back to recent research and note folders in the configured vault instead of producing an empty brief.
- Expanded `last30days` imports to run across a configurable topic mix before the daily brief is rendered, so AI, OCR, vision, home automation, and repo-focused evidence can land in the same report.
- Changed the daily Top 10 Trending Repos block to merge repo-bearing source notes with the trending fallback feed instead of showing a sparse cached sample.
- Added a dedicated Top 10 Trending Repos section to the daily PDF and HTML report so GitHub momentum is visible alongside the brief.
- Added an optional `last30days` burst-research provider that can import high-value community evidence as source notes when enabled in `areas.json`.
- Added a subprocess adapter, note rendering, fixtures, and tests for the `last30days` JSON report contract.
- Documented the new `integrations.last30days` config block in the README and aligned the sample configs with the new provider.
- Added a news-radar-inspired roadmap documenting deduplication, scoring, enrichment, discussion summaries, multilingual output, and delivery improvements for Signal Garden.
- Updated the README, architecture notes, and TODO list to keep the project docs aligned with the current comparison against Horizon.
- Added deduplicated radar catalogs with story scoring, canonical URL normalization, and top-item enrichment for source context and HN/Reddit discussion summaries.
- Added a dedicated Radar Triage section to the daily brief, HTML report, and dashboard so unique stories and high-priority clusters are visible at a glance.
- Added graphical radar score dials to the admin app and wired them through to the scoring thresholds and weights stored in `areas.json`.
- Added editable trusted-domain weights, a live radar score preview, and preset tuning modes for balanced, aggressive, and noise-filtering configurations.
- Added a before/after preview comparison so the admin app can show current radar settings against the default baseline for the same sample story.
- Added real source-note samples, named preset comparisons, and a "why changed" explainer to the live radar preview so tuning decisions are easier to trust.

## 0.2.0 - 2026-05-26

- Split reusable runtime helpers out of `research_agent.py` into `signal_garden_core/semantic.py`, `signal_garden_core/integrations.py`, and `signal_garden_core/pdf_export.py`.
- Added personal source ingestion for configured RSS/Atom feeds, direct blog URLs, and user-supplied X/Twitter feed bridge URLs.
- Added a local React admin app for editing config and dragging clips or personal sources into the Obsidian inbox.
- Added a Python runtime architecture diagram and updated the architecture guide to show `research_agent.py` as orchestration over `signal_garden_core/` modules.
- Added project version tracking with `VERSION`.
- Increased the default Open Notebook podcast poll window from 20 seconds to 240 seconds so the main report run can catch normal multi-minute podcast jobs.
- Updated the podcast monitor so completed Open Notebook jobs fill the handoff note with the episode ID, API audio URL, and downloaded MP3 path.
- Confirmed the 2026-05-26 report run generated the daily PDF and downloaded the completed podcast MP3.

## 2026-05-25

- Added public-readiness documentation: a clone/fork-oriented README, architecture guide, MIT license, and configurable vault/config/image paths.
- Added a weekly `Reading/Reading Issue - YYYY-MM-DD` note that turns recent source rankings into Deep Reads, Practical Reads, New Area, Wildcard, and Follow-up sections.
- Added an `Audio/Audio Script - YYYY-MM-DD` note that converts the reading issue into a text-to-speech-friendly host script.
- Added an `Audio/Open Notebook Podcast Handoff - YYYY-MM-DD` note with source URLs, local source links, a custom podcast prompt, and placeholders for the generated Open Notebook audio link or downloaded file.
- Added `Reports/Open Notebook Podcast Bundle - YYYY-MM-DD.json` for future Open Notebook REST API automation.
- Added opt-in Open Notebook API automation for creating/finding a Signal Garden notebook, syncing source URLs, and submitting podcast jobs when enabled.
- Added a Podcast section to the daily PDF with Open Notebook job/status links, handoff links, source bundle links, and a direct audio download link when an episode ID is available.
- Added `open-notebook.docker-compose.yml` as a local Open Notebook starter template.
- Added manual clip ingestion from `Inbox/manual_clips.json` and `Inbox/Manual Clips.md`, with processed URLs tracked in `Memory/manual_clip_state.json`.
- Added `Reading` and `Audio` to the managed Obsidian folder list and linked the latest issue/script from the dashboard.
- Added a daily source fallback so empty 24-hour reports can use the active topic's last 72 hours, then a broader 72-hour overview.
- Documented the local `config_admin.py` maintenance app and captured the top future-improvement priorities in the README and agent guide.
- Added `validate_signal_garden.py`, `repair_signal_garden.py`, and `monitor_open_notebook_podcast.py`.
- Added `upload_drive_artifacts.py` plus opt-in Google Drive upload hooks for the daily PDF and podcast MP3.
- Added relationship alerts, weekly trend comparison tables, queue feedback from manual clips, durable podcast download support, and `MOCs/Signal Garden Health`.
- Expanded source-quality scoring and upgraded the config admin with priority topics, boosts, and a guided area-family creator.
- Reworked the daily PDF Active Areas and New Areas sections into dynamic visual garden maps, with optional clean artwork supplied through `AREA_MAP_IMAGE_PATH`.
- Changed the Open Notebook podcast prompt to a single-voice Signal Garden bulletin style: precise, sparse, and closer to a shipping forecast than a radio discussion.
- Added a dedicated `header-map-new-areas.png` backdrop for the New Areas report section.

## 2026-05-23

- Reworked the daily brief into a multi-area daily overview so new areas of interest can appear alongside recurring themes from the last 24 hours.
- Passed topic coverage through the daily brief, digging-deeper note, email digest, and weekly rollup ranking paths so emerging areas influence follow-up recommendations.
- Kept the active-areas and new-areas sections prominent in the brief so the report is less dominated by a single long-running topic.
- Reserved one `Next Recommended Reading` slot for a `New Area` and labeled it explicitly in the brief, PDF, email digest, and digging-deeper note.
- Added open-source OCR as a first-class research area, gave it a short configurable queue boost that resets from `areas.json` when the config changes, and added a weekly GitHub trending repositories section to the weekly rollup.

## 2026-05-22

- Added recency-weighted concept state so Signal Garden can track both freshness and recurrence.
- Added concept relationship tracking based on co-occurrence during research synthesis cycles.
- Updated the dashboard to surface active concepts, fastest-rising concepts, and relationship edges.
- Added a daily brief note with source attribution and direct links back to full articles.
- Added a styled daily PDF export in `Reports/` alongside the markdown brief.
- Updated project documentation to describe the new semantic memory files and operating model.
- Added source quality scoring, source clustering, and recency-aware digging-deeper triage.
- Added a clickable PDF table of contents plus a branded header image with embedded publish date.
- Added a weekly rollup note in `Weekly/` based on the last 7 days of source notes.
- Added a searchable source archive note in `Archive/` and a local `config_admin.py` panel for editing `areas.json`.
- Tightened the config admin validation for `moc_categories` and made the dashboard archive link explicit.
- Normalized auto-generated source note titles so overly long article titles are shortened before becoming Obsidian node labels.
- Added a dry-run-first source title migration utility and surfaced the full article title alongside the short archive label.
- Added an `Alerts/` area and an interim trend alert note that fires when a concept sustains momentum between 30-minute runs.
- Added optional SMTP email delivery for the daily PDF with once-per-day deduplication to avoid scheduler spam.
- Added inline `Next Recommended Reading` links to the daily PDF email body and exposed the mail settings in `.env`.
- Added `Digging Deeper` links to the daily PDF email body, a `--test-email` mode, and stricter interim alert thresholds.
- Expanded the research queue with mobile development topics covering native vs web, Android, iOS, AR, speech, GPX, and image-based location workflows.
- Added mobile-specific canonical concepts and a `Mobile Development` MOC category so the semantic layer can recognize those topics in reports and alerts.
- Scoped the daily brief to the active topic so older queued themes no longer drown out the current report.
- Added site-targeted mobile search hints and broader mobile-doc domain coverage so mobile runs can surface real Android, iOS, PWA, AR, speech, GPX, and location articles instead of falling back to generic AI results.
- Normalized topic matching when collecting recent source notes so topic-scoped reporting is more resilient to casing and spacing differences.
- Added a mobile platform balance section so Android and iOS stay visible together instead of one quietly taking over the brief.
