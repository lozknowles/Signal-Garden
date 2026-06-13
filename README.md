# Signal Garden

Signal Garden is a local-first autonomous research and semantic memory system.

Current version: `0.2.0`

It searches for sources, writes notes into an Obsidian vault, synthesizes daily and weekly briefings, tracks concepts over time, and can turn the reading layer into a single-voice audio bulletin with Open Notebook.

It is not a polished SaaS product or production framework. It is a working reference project for people who want to clone, fork, study, and adapt a personal research agent.

For a view of where the project could evolve next, see [docs/news-radar-roadmap.md](docs/news-radar-roadmap.md).

![Signal Garden runtime schematic](docs/images/signal-garden-runtime-schematic.png)

## What It Does

- Runs an autonomous research loop from `areas.json`
- Saves source notes into an Obsidian vault
- Synthesizes daily briefs, weekly rollups, reading issues, and digging-deeper notes
- Tracks concept recency, frequency, and co-occurrence relationships
- Builds dashboard, health, source archive, and trend alert notes
- Generates styled daily HTML/PDF reports
- Includes a dedicated Top 10 Trending Repos section in the daily PDF and HTML report
- Deduplicates incoming stories, scores them, and surfaces a radar triage view in the brief and dashboard
- Exposes graphical radar score dials in the admin app for thresholds and weight tuning, plus live previewing against recent source notes and named presets
- Renders Active Areas and New Areas as visual report sections
- Supports manual clip ingestion from an Obsidian inbox
- Supports personal RSS, blog, and X feed/source ingestion
- Optionally syncs sources into Open Notebook and generates a single-voice podcast bulletin
- Optionally uploads the latest PDF and podcast MP3 to Google Drive

## Runtime Shape

At runtime, Signal Garden follows this loop:

1. Load research areas and queue priorities from `areas.json`.
2. Search the web and ingest any manual clips.
3. Ingest configured personal RSS, blog, and X feed/source links.
4. Save source notes into the Obsidian vault.
5. Synthesize a research update with GPT.
6. Extract concepts and update semantic memory.
7. Generate daily, weekly, dashboard, archive, alert, reading, and podcast handoff artifacts.
8. Feed concept momentum and queue feedback back into future research.

See [docs/architecture.md](docs/architecture.md) for a fuller walkthrough.

## Quickstart

These steps are intentionally local-first. The default setup assumes Windows because that is where the project was built, but the core Python scripts should be adaptable elsewhere once paths and external tools are configured.

1. Clone the repo.

```bash
git clone https://github.com/lozknowles/Signal-Garden.git
cd Signal-Garden
```

2. Create and activate a virtual environment.

```bash
python -m venv venv
venv\Scripts\activate
```

3. Install runtime dependencies.

```bash
pip install -r requirements.txt
```

If you also want the test runner and other local dev tooling:

```bash
pip install -r requirements-dev.txt
```

4. Make sure the external apps you want to use are installed and reachable.

Signal Garden writes into an Obsidian vault, and some workflows also depend on other local apps or services such as Hermes. Those are separate from Python dependencies and need to be installed and configured on your machine.

5. Copy the example environment file.

```bash
copy .env.example .env
```

6. Edit `.env`.

Minimum useful values:

```bash
OPENAI_API_KEY=your_api_key_here
SIGNAL_GARDEN_VAULT_PATH=C:\Path\To\Your\ObsidianVault
SIGNAL_GARDEN_CONFIG_PATH=areas.json
```

7. Review `areas.json`.

This file defines the folders, research topics, preferred sources, priority topics, and MOC categories that drive the research loop.

8. Run the agent.

```bash
python signal_garden.py run
```

9. Open your Obsidian vault.

Look for generated notes under folders such as `Daily`, `Weekly`, `Sources`, `MOCs`, `Memory`, `Reading`, `Audio`, `Archive`, and `Alerts`. If `Sources/` is empty, the daily brief now falls back to recent notes in research-oriented folders such as `Research`, `Reading`, `ConceptMemory`, `Memory`, `Areas`, and `Projects`.

## Configuration

The main configuration surfaces are:

- `.env` for local paths, API keys, email, Open Notebook, and Google Drive settings
- `areas.json` for topics, folder mappings, priority boosts, source preferences, and personal source feeds
- `areas.json` for topics, folder mappings, priority boosts, source preferences, radar score dials, and personal source feeds
- Obsidian inbox files for manual clips
- External desktop apps and local services such as Obsidian and Hermes, when you use workflows that depend on them

Important environment variables:

```bash
OPENAI_API_KEY=your_api_key_here
SIGNAL_GARDEN_VAULT_PATH=C:\Path\To\Your\ObsidianVault
SIGNAL_GARDEN_CONFIG_PATH=areas.json
SIGNAL_GARDEN_HEADER_IMAGE_PATH=header.png
ACTIVE_AREAS_MAP_IMAGE_PATH=header-map-clean.png
NEW_AREAS_MAP_IMAGE_PATH=header-map-new-areas.png
PERSONAL_SOURCE_INGEST_LIMIT=10
PERSONAL_SOURCE_FEED_ITEM_LIMIT=5
```

Do not commit `.env`. It is ignored by git.

## Common Commands

Common commands read paths from `.env`, or you can override them at the command line with `--vault` and, where relevant, `--config`.

Run research:

```bash
python signal_garden.py run
```

Open the local config admin panel:

```bash
python config_admin.py
```

Open the React admin app:

```bash
python signal_garden.py admin
```

Validate generated state:

```bash
python signal_garden.py validate
```

Dry-run lightweight repairs:

```bash
python signal_garden.py repair
```

Apply lightweight repairs:

```bash
python signal_garden.py repair --apply
```

Preview source-title migrations:

```bash
python migrate_source_note_titles.py
```

Poll and download a completed Open Notebook podcast:

```bash
python signal_garden.py podcast
```

Upload the latest daily PDF and podcast MP3:

```bash
python signal_garden.py upload --latest
```

Test email delivery without a full research run:

```bash
python signal_garden.py run --test-email
```

Run the smoke tests against the bundled sample vault fixture:

```bash
python -m unittest discover -s tests
```

## Runtime Modules

`research_agent.py` remains the main orchestration script for the end-to-end run: topic selection, source discovery, synthesis, report assembly, semantic updates, and artifact writing.

Reusable support code now lives in `signal_garden_core/`:

- `json_state.py` for JSON state reads and writes
- `obsidian.py` for note writing
- `source_notes.py` and `source_quality.py` for source metadata, digest input, and source filtering
- `semantic.py` for concept and relationship state normalization, momentum, velocity, and trend math
- `integrations.py` for Open Notebook, podcast bundle, and Google Drive helpers
- `last30days_provider.py` for optional burst-research imports from the `last30days` skill
- `pdf_export.py` for local HTML-to-PDF export
- `text.py` for note-title and topic-label normalization

## Semantic Memory

Signal Garden stores semantic state in the vault under `Memory/`:

- `concept_state.json` tracks recency-aware concept records
- `concept_relationships.json` tracks concept co-occurrence edges
- `concept_frequency.json` remains as a legacy count cache
- `queue_feedback.json` lets manual clips influence queue prioritization
- `manual_clip_state.json` prevents repeated ingestion of the same clip

## Roadmap

The current comparison against Horizon suggests a few high-value directions for Signal Garden:

- stronger story deduplication before synthesis
- AI ranking and filtering for incoming items
- enrichment and discussion summaries for high-priority stories
- a radar-style triage view for emerging topics and clusters
- optional multilingual briefing output

The detailed breakdown lives in [docs/news-radar-roadmap.md](docs/news-radar-roadmap.md).

The dashboard surfaces:

- active concepts
- fastest-rising concepts
- active relationships
- recent source clusters
- queue state
- latest reports and reading artifacts
- Open Notebook and podcast status

## Optional Open Notebook Podcast Flow

Open Notebook support is optional.

Signal Garden can write the audio script and Open Notebook handoff while Open Notebook is offline. To sync sources or submit a podcast generation job, Docker Desktop must be running and the Open Notebook stack must already be up.

Start the local stack:

```bash
docker compose -f open-notebook.docker-compose.yml up -d
```

Check that both services are available:

```bash
docker compose -f open-notebook.docker-compose.yml ps
```

Default URLs:

- App: `http://localhost:8502`
- API: `http://localhost:5055`

Opt in through `.env`:

```bash
OPEN_NOTEBOOK_SYNC_ENABLED=true
OPEN_NOTEBOOK_GENERATE_PODCAST=false
OPEN_NOTEBOOK_NOTEBOOK_NAME=Signal Garden
OPEN_NOTEBOOK_EPISODE_PROFILE=signal_forecast
OPEN_NOTEBOOK_SPEAKER_PROFILE=single_forecaster
OPEN_NOTEBOOK_PODCAST_POLL_SECONDS=240
```

Set `OPEN_NOTEBOOK_GENERATE_PODCAST=true` only when Open Notebook has working LLM and TTS credentials. That setting submits a real generation job.

Podcast generation can take a few minutes. `OPEN_NOTEBOOK_PODCAST_POLL_SECONDS` controls how long the main report run waits for Open Notebook to expose an episode ID before falling back to the later `python signal_garden.py podcast` monitor command.

The default podcast prompt aims for a single-presenter audio bulletin: calm, precise, sparse, and closer to a shipping forecast than a radio discussion.

## Optional Google Drive Upload

Google Drive upload is optional.

Use a local Google Drive sync folder:

```bash
GOOGLE_DRIVE_UPLOAD_ENABLED=true
GOOGLE_DRIVE_LOCAL_FOLDER=C:\Path\To\Google Drive\Signal Garden
```

Or use `rclone`:

```bash
GOOGLE_DRIVE_UPLOAD_ENABLED=true
GOOGLE_DRIVE_RCLONE_REMOTE=gdrive:Signal Garden
```

Then run:

```bash
python upload_drive_artifacts.py --latest
```

## Optional last30days Import

Signal Garden can optionally import burst-research results from the installed
`last30days` skill. The integration is disabled by default and is controlled
through `areas.json` under `integrations.last30days`.

Recommended defaults:

```json
{
  "integrations": {
    "last30days": {
      "enabled": false,
      "trigger": "priority_topics",
      "python": "python3.12",
      "script_path": "/home/loz/.codex/skills/last30days/scripts/last30days.py",
      "lookback_days": 30,
      "timeout_seconds": 300,
      "max_candidates": 12,
      "minimum_score": 45
    }
  }
}
```

When enabled, Signal Garden runs `last30days` as a subprocess with
`--emit=json`, converts the top candidates into source notes, and keeps the
existing vault and radar pipeline in charge of storage and prioritization.
You can also supply a `topic_mix` list so one run can gather evidence across
multiple related areas such as AI, OCR, vision processing, home automation,
and open-source repository momentum before the brief is rendered.

## Optional Email Delivery

To email the daily PDF, configure SMTP in `.env`:

```bash
PDF_EMAIL_ENABLED=true
PDF_EMAIL_TO=you@example.com
PDF_EMAIL_FROM=signal-garden@example.com
PDF_EMAIL_SUBJECT_PREFIX=Signal Garden Daily Brief
SMTP_HOST=smtp.gmail.com
SMTP_PORT=587
SMTP_USERNAME=signal-garden@example.com
SMTP_PASSWORD=your_smtp_password
SMTP_USE_TLS=true
PDF_EMAIL_BODY_INCLUDE_NEXT_READING=true
PDF_EMAIL_MAX_NEXT_READING=3
```

Signal Garden sends at most one daily PDF email per day.

## Manual Clips

To add read-later links, place them in either:

- `Inbox/manual_clips.json`
- `Inbox/Manual Clips.md`

JSON entries can be simple strings or objects:

```json
[
  {
    "url": "https://example.com/article",
    "topic": "Augmented Reality",
    "reason": "Useful source for the next brief"
  }
]
```

Manual clips are fetched during the next run, saved as source notes, and tracked so the same URL is not repeatedly ingested.

## Personal Sources

To follow individual writers, blogs, feeds, newsletters with public archives, or X/Twitter bridge feeds, add `personal_sources` to `areas.json`:

```json
{
  "personal_sources": {
    "rss_feeds": [
      {
        "title": "Example Research Blog",
        "url": "https://example.com/feed.xml",
        "topic": "AI Agents"
      }
    ],
    "blog_urls": [
      {
        "title": "Important essay",
        "url": "https://example.com/essay",
        "topic": "Local-First AI"
      }
    ],
    "x_feeds": [
      {
        "title": "Researcher posts",
        "feed_url": "https://your-rss-bridge.example/@researcher/rss",
        "topic": "AI Agents"
      }
    ]
  }
}
```

You can also place a local override list in `Inbox/personal_sources.json` with a top-level `sources` array. X profiles are best ingested through a feed/API bridge or direct tweet URLs; Signal Garden does not rely on brittle unauthenticated X scraping.

The React admin app provides drag-and-drop zones for both `Inbox/manual_clips.json` and `Inbox/personal_sources.json`:

```bash
python signal_garden.py admin
```

Then open `http://127.0.0.1:8765`.

## Known Limitations

This project is useful, but it is not production ready.

If you fork this, treat it as a working garden rather than a boxed product. The known rough edges are tracked in [TODO.md](TODO.md), including further orchestration cleanup, first-run setup, cross-platform hardening, and source-search resilience.

## Public Roadmap

See [TODO.md](TODO.md) for the current public-readiness backlog and follow-up hardening list.

## License

MIT. See [LICENSE](LICENSE).
