# Signal Garden Architecture

Signal Garden is organized around a local runtime loop rather than a hosted service.

The core idea is simple:

1. Sources become notes.
2. Notes become synthesis.
3. Synthesis becomes semantic memory.
4. Semantic memory influences the next research run.

![Signal Garden Local Architecture](assets/signal-garden-local-architecture.png)

*Figure 1. Signal Garden runs as a local Python workflow around an Obsidian vault. Inputs flow through `research_agent.py`, semantic memory is written back as local JSON and notes, and optional integrations stay outside the core local loop.*

## Runtime Loop

![Signal Garden Runtime Loop](assets/signal-garden-runtime-loop.png)

*Figure 2. The runtime loop turns topics and source discovery into notes, synthesis, memory, reports, and prioritization feedback for the next run.*

### 1. Topic And Queue Selection

`areas.json` defines the active research areas, folders, preferred sources, and priority topics.

The agent chooses a topic from the queue, applies priority boosts, and keeps a record of which areas are active or newly emerging.

### 2. Source Discovery

The agent searches the web, checks manual clips from the Obsidian inbox, and ingests configured personal sources such as RSS/Atom feeds, direct blog URLs, and X/Twitter feed bridge URLs.

Manual clips can be placed in:

- `Inbox/manual_clips.json`
- `Inbox/Manual Clips.md`

Personal sources can be configured in `areas.json` under `personal_sources`, or locally in `Inbox/personal_sources.json`.

### 3. Source Ingestion

Fetched sources are cleaned where possible, summarized into source notes, and written into the Obsidian vault.

The vault remains the main durable store. Signal Garden does not require a hosted database for its own memory.

### 4. GPT Synthesis

The agent uses GPT to synthesize a research update from the current source set.

The synthesis tries to answer:

- what matters now
- what is increasing
- what is connected
- what should be researched next

### 5. Semantic Memory

Signal Garden writes semantic state under `Memory/`:

- `concept_state.json`
- `concept_relationships.json`
- `concept_frequency.json`
- `queue_feedback.json`
- `manual_clip_state.json`
- `personal_source_state.json`

Concept state tracks recency and recurrence. Relationship state tracks co-occurrence between concepts.

### 6. Artifacts

The runtime writes human-facing artifacts back into the vault:

- `Daily/`
- `Weekly/`
- `Reading/`
- `Audio/`
- `Archive/`
- `Alerts/`
- `MOCs/`
- `Reports/`

The styled daily HTML/PDF report is generated from the same synthesized data as the Obsidian notes.

### 7. Optional Podcast Layer

When enabled, Signal Garden creates an Open Notebook source bundle and can submit a podcast generation job.

The intended podcast style is a single-voice bulletin: precise, sparse, and source-grounded.

The completed MP3 can be downloaded into `Reports/` and optionally uploaded to Google Drive.

![Signal Garden PDF and Podcast Flow](assets/signal-garden-pdf-podcast-flow.png)

*Figure 3. The daily PDF is produced directly by the local Python runtime, while the podcast path is optional: Signal Garden writes an audio script and source bundle, then Docker-hosted OpenBookLM / Open Notebook can turn that handoff into a podcast MP3.*

### 8. Feedback

Concept momentum, relationship movement, source quality, and manual clip feedback all influence future prioritization.

That feedback loop is what makes Signal Garden more than a one-shot summarizer.

The daily run now also builds a deduplicated radar catalog so the brief and dashboard can show canonical stories, scores, and top-enriched items instead of repeating the same link several times.

Radar thresholds and weights are configurable from the admin UI and stored under the `radar` block in `areas.json`.
The admin app also previews the radar score against recent source notes and named presets, with a short explanation of what changed.

### 9. Radar Improvements In View

The current signal-processing shape is already close to a news radar, but the next useful steps are:

- dedupe repeated stories before synthesis
- rank and filter items by importance before they reach the brief
- enrich the top items with context and discussion
- split "new today" from "already known"
- expose a dashboard for clusters, queue pressure, and emerging topics

See [news-radar-roadmap.md](news-radar-roadmap.md) for the full comparison-driven backlog.

## Main Scripts

- `research_agent.py`: end-to-end research, synthesis, memory, reporting, and optional podcast handoff
- `config_admin_web.py`: local React admin app and small API for `areas.json`, manual clips, and personal sources
- `config_admin.py`: legacy Tkinter maintenance UI for `areas.json`
- `validate_signal_garden.py`: read-only validation of generated state
- `repair_signal_garden.py`: dry-run-first lightweight state repair
- `monitor_open_notebook_podcast.py`: polls Open Notebook and downloads completed audio
- `upload_drive_artifacts.py`: uploads latest report and podcast artifacts
- `migrate_source_note_titles.py`: previews and applies source-title cleanup

## Core Modules

![Signal Garden Python Runtime](assets/signal-garden-python-runtime.png)

*Figure 4. `research_agent.py` remains the orchestration layer for the run, while reusable runtime helpers now live in `signal_garden_core/`. This keeps the current execution model stable while moving state, source, integration, semantic, and export behavior behind smaller module boundaries.*

Shared behavior has been split out of `research_agent.py` into `signal_garden_core/`:

- `json_state.py`: JSON loading and saving helpers
- `integrations.py`: Open Notebook, podcast bundle, and Google Drive helper functions
- `obsidian.py`: Obsidian note-writing helper
- `pdf_export.py`: HTML-to-PDF export through local Edge
- `semantic.py`: concept and relationship state normalization, velocity, momentum, and trend math
- `source_notes.py`: source-note metadata parsing and digest rendering
- `source_quality.py`: reusable source rejection and quality checks
- `text.py`: note-title and topic-label normalization

`research_agent.py` is still the main orchestration layer, but the support code for validation, repair, source handling, semantic state, optional integrations, and PDF export now has clearer ownership boundaries.

## Current Design Trade-Offs

Signal Garden favors local control and hackability over product polish.

That means:

- Obsidian is the durable knowledge layer.
- JSON files are used for semantic memory.
- The Python code is modularized around `signal_garden_core/`, while `research_agent.py` still carries the end-to-end run sequence.
- Optional integrations are deliberately opt-in.

For a fork, the best first improvements are path cleanup, broader tests, and continuing to slim the orchestration layer without changing the local-first runtime model.
