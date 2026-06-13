const { createElement: h, useEffect, useMemo, useState } = React;

const SOURCE_TYPES = [
  ["rss", "RSS / Atom feed"],
  ["url", "Blog or article URL"],
  ["x", "X feed bridge"],
  ["tweet", "Direct tweet URL"],
];

const RADAR_DEFAULTS = {
  thresholds: {
    hot: 5.5,
    strong: 3.5,
    watch: 2,
  },
  weights: {
    trusted_domains: {
      "arxiv.org": 2,
      "developer.android.com": 1.5,
      "developer.apple.com": 1.5,
      "docs.expo.dev": 1,
      "github.com": 1,
      "news.ycombinator.com": 1,
      "openai.com": 1.5,
      "reddit.com": 0.75,
      "reactnative.dev": 1.25,
      "web.dev": 1,
    },
    freshness: {
      "6h": 2,
      "24h": 1.5,
      "72h": 1,
    },
    depth: {
      full: 1.25,
      long: 0.75,
      medium: 0.5,
    },
    title: {
      signal: 0.75,
      generic: -0.25,
      descriptive: 0.25,
    },
    metadata: {
      description: 0.25,
      published: 0.25,
    },
    duplicate_bonus_max: 1.5,
    duplicate_bonus_scale: 0.55,
    topic: {
      new: 1,
      emerging: 0.75,
      active: 0.5,
    },
  },
};

const RADAR_PRESETS = {
  balanced: {
    label: "Balanced",
    description: "Close to the default scoring model.",
    apply: () => cloneRadarDefaults(),
  },
  aggressive: {
    label: "Aggressive",
    description: "More stories bubble up faster.",
    apply: () => {
      const preset = cloneRadarDefaults();
      preset.thresholds.hot = 4.2;
      preset.thresholds.strong = 2.8;
      preset.thresholds.watch = 1.4;
      preset.weights.freshness["6h"] = 2.5;
      preset.weights.freshness["24h"] = 1.8;
      preset.weights.duplicate_bonus_max = 2.25;
      preset.weights.duplicate_bonus_scale = 0.7;
      preset.weights.topic.new = 1.4;
      preset.weights.topic.emerging = 1.0;
      preset.weights.topic.active = 0.65;
      return preset;
    },
  },
  noise_filtering: {
    label: "Noise Filtering",
    description: "Raises the bar and favors trusted sources.",
    apply: () => {
      const preset = cloneRadarDefaults();
      preset.thresholds.hot = 6.5;
      preset.thresholds.strong = 4.6;
      preset.thresholds.watch = 2.6;
      preset.weights.freshness["6h"] = 1.8;
      preset.weights.freshness["24h"] = 1.2;
      preset.weights.duplicate_bonus_max = 1.2;
      preset.weights.duplicate_bonus_scale = 0.45;
      Object.keys(preset.weights.trusted_domains).forEach((domain) => {
        preset.weights.trusted_domains[domain] = clamp(
          Number(preset.weights.trusted_domains[domain] || 0) + 0.35,
          0,
          4
        );
      });
      preset.weights.title.signal = 0.85;
      preset.weights.title.generic = -0.35;
      preset.weights.topic.new = 0.7;
      preset.weights.topic.emerging = 0.5;
      preset.weights.topic.active = 0.35;
      return preset;
    },
  },
};

function extractUrls(text) {
  return [...(text || "").matchAll(/https?:\/\/[^\s<>"']+/g)].map((match) =>
    match[0].replace(/[.,);]+$/, "")
  );
}

function clamp(value, min, max) {
  return Math.min(max, Math.max(min, value));
}

function cloneRadarDefaults() {
  return JSON.parse(JSON.stringify(RADAR_DEFAULTS));
}

function mergeRadarConfig(config = {}) {
  const merged = cloneRadarDefaults();
  const incoming = config.radar || {};

  Object.assign(merged.thresholds, incoming.thresholds || {});

  const incomingWeights = incoming.weights || {};
  Object.assign(merged.weights.trusted_domains, incomingWeights.trusted_domains || {});
  Object.assign(merged.weights.freshness, incomingWeights.freshness || {});
  Object.assign(merged.weights.depth, incomingWeights.depth || {});
  Object.assign(merged.weights.title, incomingWeights.title || {});
  Object.assign(merged.weights.metadata, incomingWeights.metadata || {});
  Object.assign(merged.weights.topic, incomingWeights.topic || {});

  if (incomingWeights.duplicate_bonus_max !== undefined) {
    merged.weights.duplicate_bonus_max = incomingWeights.duplicate_bonus_max;
  }
  if (incomingWeights.duplicate_bonus_scale !== undefined) {
    merged.weights.duplicate_bonus_scale = incomingWeights.duplicate_bonus_scale;
  }

  return merged;
}

function updateNestedConfig(config, path, value) {
  const next = JSON.parse(JSON.stringify(config));
  let cursor = next;

  for (let index = 0; index < path.length - 1; index += 1) {
    const key = path[index];
    cursor[key] = cursor[key] && typeof cursor[key] === "object" ? { ...cursor[key] } : {};
    cursor = cursor[key];
  }

  cursor[path[path.length - 1]] = value;
  return next;
}

async function api(path, options = {}) {
  const response = await fetch(path, {
    headers: { "Content-Type": "application/json" },
    ...options,
  });
  const payload = await response.json();
  if (!response.ok) throw new Error(payload.error || "Request failed");
  return payload;
}

function useAdminState() {
  const [state, setState] = useState(null);
  const [status, setStatus] = useState(null);

  const reload = async () => {
    const payload = await api("/api/state");
    setState(payload);
  };

  useEffect(() => {
    reload().catch((error) =>
      setStatus({ type: "error", message: error.message })
    );
  }, []);

  return { state, setState, status, setStatus, reload };
}

function DropZone({ className, title, hint, onDropText }) {
  const [active, setActive] = useState(false);

  const handleDrop = async (event) => {
    event.preventDefault();
    setActive(false);
    const text =
      event.dataTransfer.getData("text/uri-list") ||
      event.dataTransfer.getData("text/plain");
    await onDropText(text);
  };

  return h(
    "div",
    {
      className: `dropzone ${className || ""} ${active ? "active" : ""}`,
      onDragEnter: (event) => {
        event.preventDefault();
        setActive(true);
      },
      onDragOver: (event) => event.preventDefault(),
      onDragLeave: () => setActive(false),
      onDrop: handleDrop,
    },
    h("div", null, h("div", { className: "drop-title" }, title), h("p", { className: "drop-hint" }, hint)),
    h("span", { className: "pill" }, "Drop URLs, selected text, or snippets")
  );
}

function Status({ status }) {
  if (!status) return null;
  return h("div", { className: `status ${status.type}` }, status.message);
}

function ListEditor({ title, values, onChange }) {
  const [draft, setDraft] = useState("");

  const add = () => {
    const value = draft.trim();
    if (!value || values.includes(value)) return;
    onChange([...values, value]);
    setDraft("");
  };

  return h(
    "section",
    { className: "panel" },
    h("h2", null, title),
    h(
      "div",
      { className: "list" },
      values.map((value, index) =>
        h(
          "div",
          { className: "row", key: `${value}-${index}` },
          h("div", { className: "row-title" }, value),
          h(
            "button",
            {
              className: "button",
              onClick: () => onChange(values.filter((_, i) => i !== index)),
            },
            "Remove"
          )
        )
      )
    ),
    h(
      "div",
      { className: "grid", style: { marginTop: 12 } },
      h("input", {
        className: "input",
        value: draft,
        onChange: (event) => setDraft(event.target.value),
        onKeyDown: (event) => {
          if (event.key === "Enter") add();
        },
      }),
      h("button", { className: "button primary", onClick: add }, "Add")
    )
  );
}

function SliderDial({ label, hint, value, min, max, step, onChange, unit = "" }) {
  const displayValue = Number.isFinite(value) ? value : Number(value || 0);

  return h(
    "div",
    { className: "dial" },
    h(
      "div",
      { className: "dial-head" },
      h("div", { className: "dial-label" }, label),
      h("div", { className: "dial-value" }, `${displayValue}${unit}`)
    ),
    h("input", {
      className: "dial-range",
      type: "range",
      min,
      max,
      step,
      value: displayValue,
      onChange: (event) => onChange(Number(event.target.value)),
    }),
    hint ? h("div", { className: "dial-hint" }, hint) : null
  );
}

function DomainWeightsEditor({ weights, onChange }) {
  const [domainDraft, setDomainDraft] = useState("");
  const [weightDraft, setWeightDraft] = useState("1");
  const entries = Object.entries(weights || {}).sort(([a], [b]) =>
    a.localeCompare(b)
  );

  const addDomain = () => {
    const domain = domainDraft.trim().toLowerCase();
    if (!domain) return;

    const weight = Number(weightDraft);
    const next = { ...(weights || {}) };
    next[domain] = Number.isFinite(weight) ? weight : 1;
    onChange(next);
    setDomainDraft("");
    setWeightDraft("1");
  };

  return h(
    "section",
    { className: "panel" },
    h("h2", null, "Trusted Domains"),
    h(
      "p",
      { className: "small" },
      "Edit the per-domain boosts that feed the radar score. Higher numbers push stories up more often."
    ),
    h(
      "div",
      { className: "trusted-domain-list" },
      entries.map(([domain, weight]) =>
        h(
          "div",
          { className: "trusted-domain-row", key: domain },
          h("input", {
            className: "input",
            value: domain,
            disabled: true,
          }),
          h("input", {
            className: "input",
            type: "number",
            step: 0.05,
            min: 0,
            max: 4,
            value: weight,
            onChange: (event) =>
              onChange({
                ...(weights || {}),
                [domain]: Number(event.target.value),
              }),
          }),
          h(
            "button",
            {
              className: "button",
              onClick: () => {
                const next = { ...(weights || {}) };
                delete next[domain];
                onChange(next);
              },
            },
            "Remove"
          )
        )
      )
    ),
    h(
      "div",
      { className: "trusted-domain-add" },
      h("input", {
        className: "input",
        value: domainDraft,
        onChange: (event) => setDomainDraft(event.target.value),
        placeholder: "domain.com",
      }),
      h("input", {
        className: "input",
        type: "number",
        step: 0.05,
        min: 0,
        max: 4,
        value: weightDraft,
        onChange: (event) => setWeightDraft(event.target.value),
      }),
      h("button", { className: "button primary", onClick: addDomain }, "Add Domain")
    )
  );
}

function buildPreviewStory(sample) {
  const now = new Date().toISOString();
  if (!sample) {
    return {
      id: "synthetic-preview",
      title: "A new open source news radar ships",
      note_title: "A new open source news radar ships",
      full_title: "A new open source news radar ships",
      url: "https://news.ycombinator.com/item?id=123456",
      domain: "news.ycombinator.com",
      published: now,
      retrieved_at: now,
      description: "An announcement worth watching.",
      content_excerpt:
        "The project introduces deduplication, scoring, and live tuning.",
      word_count: 900,
      duplicate_count: 2,
      topic: "AI agents",
    };
  }

  return {
    id: sample.id || sample.note_title || sample.title || "preview-sample",
    title: sample.title || sample.note_title || sample.full_title || "Preview sample",
    note_title: sample.note_title || sample.title || sample.full_title || "Preview sample",
    full_title: sample.full_title || sample.title || sample.note_title || "Preview sample",
    url: sample.url || "https://example.com/preview",
    domain: sample.domain || "example.com",
    published: sample.published || now,
    retrieved_at: sample.retrieved_at || now,
    description: sample.description || "A recent source note from the vault.",
    content_excerpt:
      sample.content_excerpt || sample.description || "A recent source note from the vault.",
    word_count: Number(sample.word_count) || 600,
    duplicate_count: Number(sample.duplicate_count) || 1,
    topic: sample.topic || "",
  };
}

function formatPreviewSignals(signals) {
  return Array.isArray(signals) && signals.length ? signals.join(", ") : "none";
}

function formatSignedDelta(value) {
  const number = Number(value || 0);
  return `${number >= 0 ? "+" : ""}${number.toFixed(2)}`;
}

function RadarPreview({
  config,
  samples,
  selectedSampleId,
  onSampleChange,
  comparePreset,
  onComparePresetChange,
}) {
  const selectedSample = useMemo(
    () =>
      (samples || []).find((sample) => String(sample.id || "") === String(selectedSampleId || "")) ||
      null,
    [samples, selectedSampleId]
  );

  const [story, setStory] = useState(() => buildPreviewStory(selectedSample));
  const [preview, setPreview] = useState(null);
  const [error, setError] = useState("");

  useEffect(() => {
    setStory(buildPreviewStory(selectedSample));
  }, [selectedSample]);

  useEffect(() => {
    let cancelled = false;
    const timer = setTimeout(async () => {
      try {
        const payload = await api("/api/radar-preview", {
          method: "POST",
          body: JSON.stringify({
            config,
            story,
            compare_preset: comparePreset,
          }),
        });
        if (!cancelled) {
          setPreview(payload);
          setError("");
        }
      } catch (err) {
        if (!cancelled) {
          setError(err.message);
        }
      }
    }, 250);

    return () => {
      cancelled = true;
      clearTimeout(timer);
    };
  }, [config, story, comparePreset]);

  const updateStory = (patch) => {
    setStory({ ...story, ...patch });
  };

  const previewSampleOptions = [
    { value: "", label: "Synthetic sample" },
    ...(samples || []).map((sample) => ({
      value: String(sample.id || sample.note_title || sample.title || ""),
      label: `${sample.note_title || sample.title || sample.full_title || "Untitled"}${sample.domain ? ` · ${sample.domain}` : ""}`,
    })),
  ];
  const comparePresetOptions = [
    { value: "default", label: "Default" },
    ...Object.entries(RADAR_PRESETS).map(([key, preset]) => ({
      value: key,
      label: preset.label,
    })),
  ];

  return h(
    "section",
    { className: "panel" },
    h(
      "div",
      { className: "panel-head" },
      h("h2", null, "Live Preview"),
      h(
        "label",
        { className: "preview-compare-select" },
        h("span", null, "Compare against"),
        h(
          "select",
          {
            className: "select",
            value: comparePreset,
            onChange: (event) => onComparePresetChange(event.target.value),
          },
          comparePresetOptions.map((option) =>
            h("option", { key: option.value, value: option.value }, option.label)
          )
        )
      )
    ),
    h(
      "p",
      { className: "small" },
      "Tweak the story below, or pick a recent source note, and watch the scorer re-rank it with the current radar settings."
    ),
    h(
      "div",
      { className: "preview-controls" },
      h(
        "label",
        { className: "field" },
        h("span", null, "Preview sample"),
        h(
          "select",
          {
            className: "select",
            value: selectedSampleId,
            onChange: (event) => onSampleChange(event.target.value),
          },
          previewSampleOptions.map((option) =>
            h("option", { key: option.value || "synthetic", value: option.value }, option.label)
          )
        )
      ),
      h(
        "div",
        { className: "small preview-sample-meta" },
        selectedSample
          ? `${selectedSample.note_title || selectedSample.title || "Sample"}${selectedSample.domain ? ` · ${selectedSample.domain}` : ""}${selectedSample.retrieved_at ? ` · Retrieved ${selectedSample.retrieved_at}` : ""}`
          : "Synthetic sample from the preview editor."
      )
    ),
    h(
      "div",
      { className: "grid" },
      h(
        "label",
        { className: "field" },
        h("span", null, "Title"),
        h("input", {
          className: "input",
          value: story.title,
          onChange: (event) =>
            updateStory({
              title: event.target.value,
              note_title: event.target.value,
              full_title: event.target.value,
            }),
        })
      ),
      h(
        "label",
        { className: "field" },
        h("span", null, "Domain"),
        h("input", {
          className: "input",
          value: story.domain,
          onChange: (event) => updateStory({ domain: event.target.value }),
        })
      ),
      h(
        "label",
        { className: "field" },
        h("span", null, "URL"),
        h("input", {
          className: "input",
          value: story.url,
          onChange: (event) => updateStory({ url: event.target.value }),
        })
      ),
      h(
        "label",
        { className: "field" },
        h("span", null, "Duplicate Count"),
        h("input", {
          className: "input",
          type: "number",
          min: 1,
          step: 1,
          value: story.duplicate_count,
          onChange: (event) =>
            updateStory({ duplicate_count: Number(event.target.value) || 1 }),
        })
      ),
    ),
    h(
      "div",
      { className: "grid", style: { marginTop: 14 } },
      h(
        "label",
        { className: "field" },
        h("span", null, "Description"),
        h("textarea", {
          className: "textarea",
          style: { minHeight: 88 },
          value: story.description,
          onChange: (event) => updateStory({ description: event.target.value }),
        })
      ),
      h(
        "label",
        { className: "field" },
        h("span", null, "Excerpt"),
        h("textarea", {
          className: "textarea",
          style: { minHeight: 88 },
          value: story.content_excerpt,
          onChange: (event) => updateStory({ content_excerpt: event.target.value }),
        })
      )
    ),
    h(
      "div",
      { className: "preview-box" },
      error
        ? h("div", { className: "status error" }, error)
        : preview
        ? h(
            React.Fragment,
            null,
            h("div", { className: "preview-score" }, `${preview.label} · ${preview.score}`),
            h("div", { className: "small" }, `Signals: ${formatPreviewSignals(preview.signals)}`),
            h("div", { className: "small" }, `Hot / Strong / Watch thresholds: ${preview.thresholds?.hot} / ${preview.thresholds?.strong} / ${preview.thresholds?.watch}`),
            h(
              "div",
              { className: "preview-compare" },
              h(
                "div",
                { className: "compare-card" },
                h("div", { className: "compare-title" }, "Current"),
                h("div", { className: "compare-score" }, `${preview.label} · ${preview.score}`),
                h("div", { className: "small" }, formatPreviewSignals(preview.signals))
              ),
              h(
                "div",
                { className: "compare-card compare-default" },
                h("div", { className: "compare-title" }, preview.baseline?.label || "Baseline"),
                h("div", { className: "compare-score" }, `${preview.baseline?.score ?? "0.00"}`),
                h("div", { className: "small" }, formatPreviewSignals(preview.baseline?.signals))
              ),
              h(
                "div",
                { className: "compare-card compare-delta" },
                h("div", { className: "compare-title" }, "Delta"),
                h("div", { className: "compare-score" }, formatSignedDelta(preview.baseline?.delta)),
                h("div", { className: "small" }, "Positive means the current settings push this story higher.")
              )
            ),
            h(
              "div",
              { className: "why-changed" },
              h("div", { className: "why-title" }, "Why changed"),
              h("div", { className: "why-summary" }, preview.explanation?.summary || "No explanation available."),
              h(
                "div",
                { className: "why-grid" },
                h(
                  "div",
                  { className: "why-card" },
                  h("div", { className: "compare-title" }, "Added signals"),
                  h("div", { className: "why-list" }, formatPreviewSignals(preview.explanation?.added_signals))
                ),
                h(
                  "div",
                  { className: "why-card" },
                  h("div", { className: "compare-title" }, "Removed signals"),
                  h("div", { className: "why-list" }, formatPreviewSignals(preview.explanation?.removed_signals))
                )
              )
            )
          )
        : h("div", { className: "small" }, "Previewing radar score...")
    )
  );
}

function Overview({ state }) {
  const config = state.config || {};
  return h(
    "section",
    { className: "panel" },
    h("h2", null, "Overview"),
    h(
      "div",
      { className: "grid" },
      h("div", null, h("h3", null, "Topics"), h("p", null, config.research_topics?.length || 0)),
      h("div", null, h("h3", null, "Preferred Sources"), h("p", null, config.preferred_sources?.length || 0)),
      h("div", null, h("h3", null, "Manual Clips"), h("p", null, Array.isArray(state.manual_clips) ? state.manual_clips.length : 0)),
      h("div", null, h("h3", null, "Personal Sources"), h("p", null, state.personal_sources?.sources?.length || 0))
    )
  );
}

function Inbox({ state, setState, setStatus }) {
  const [topic, setTopic] = useState("");
  const [sourceType, setSourceType] = useState("rss");

  const addManualClips = async (text) => {
    const urls = extractUrls(text);
    if (!urls.length) {
      setStatus({ type: "error", message: "No URL found in dropped text." });
      return;
    }

    const payload = await api("/api/manual-clips", {
      method: "POST",
      body: JSON.stringify({
        items: urls.map((url) => ({ url, topic, reason: text.trim() })),
      }),
    });
    setState({ ...state, manual_clips: payload.manual_clips });
    setStatus({ type: "ok", message: `Saved ${urls.length} manual clip(s).` });
  };

  const addPersonalSources = async (text) => {
    const urls = extractUrls(text);
    if (!urls.length) {
      setStatus({ type: "error", message: "No URL found in dropped text." });
      return;
    }

    const payload = await api("/api/personal-sources", {
      method: "POST",
      body: JSON.stringify({
        items: urls.map((url) => ({
          type: sourceType,
          url,
          feed_url: url,
          topic,
          reason: text.trim(),
        })),
      }),
    });
    setState({ ...state, personal_sources: payload.personal_sources });
    setStatus({ type: "ok", message: `Saved ${urls.length} personal source(s).` });
  };

  return h(
    React.Fragment,
    null,
    h(
      "section",
      { className: "panel" },
      h("h2", null, "Drop Settings"),
      h(
        "div",
        { className: "grid" },
        h(
          "label",
          { className: "field" },
          h("span", null, "Topic"),
          h("input", {
            className: "input",
            value: topic,
            onChange: (event) => setTopic(event.target.value),
            placeholder: "Optional topic override",
          })
        ),
        h(
          "label",
          { className: "field" },
          h("span", null, "Personal source type"),
          h(
            "select",
            {
              className: "select",
              value: sourceType,
              onChange: (event) => setSourceType(event.target.value),
            },
            SOURCE_TYPES.map(([value, label]) =>
              h("option", { key: value, value }, label)
            )
          )
        )
      )
    ),
    h(
      "div",
      { className: "grid" },
      h(DropZone, {
        className: "manual",
        title: "Manual Clips",
        hint: "Drop one-off read-later links, article snippets, or selected text. These are saved to Inbox/manual_clips.json.",
        onDropText: addManualClips,
      }),
      h(DropZone, {
        className: "personal",
        title: "Personal Sources",
        hint: "Drop RSS/Atom feeds, blog URLs, direct tweet URLs, or X feed bridge URLs. These are saved to Inbox/personal_sources.json.",
        onDropText: addPersonalSources,
      })
    ),
    h(
      "section",
      { className: "panel" },
      h("h2", null, "Saved Inbox Items"),
      h("h3", null, "Manual Clips"),
      h(
        "div",
        { className: "list" },
        (state.manual_clips || []).slice(-8).map((clip, index) =>
          h("div", { className: "row", key: `${clip.url}-${index}` }, h("div", null, h("div", { className: "row-title" }, clip.url), h("div", { className: "small" }, clip.topic || "No topic")))
        )
      ),
      h("h3", { style: { marginTop: 18 } }, "Personal Sources"),
      h(
        "div",
        { className: "list" },
        (state.personal_sources?.sources || []).slice(-8).map((source, index) =>
          h("div", { className: "row", key: `${source.url || source.feed_url}-${index}` }, h("div", null, h("div", { className: "row-title" }, source.url || source.feed_url), h("div", { className: "small" }, `${source.type || "url"} · ${source.topic || "No topic"}`)))
        )
      )
    )
  );
}

function Config({ state, setState, setStatus }) {
  const [config, setConfig] = useState(state.config || {});
  const [raw, setRaw] = useState(JSON.stringify(state.config || {}, null, 2));
  const [previewSamples, setPreviewSamples] = useState([]);
  const [selectedSampleId, setSelectedSampleId] = useState("");
  const [comparePreset, setComparePreset] = useState("default");
  const radar = mergeRadarConfig(config);

  useEffect(() => {
    let cancelled = false;

    api("/api/radar-samples")
      .then((payload) => {
        if (cancelled) return;
        const nextSamples = Array.isArray(payload.samples) ? payload.samples : [];
        setPreviewSamples(nextSamples);
        setSelectedSampleId((current) => {
          if (current) return current;
          return nextSamples.length ? String(nextSamples[0].id || "") : "";
        });
      })
      .catch((error) => {
        if (!cancelled) {
          setStatus({ type: "error", message: error.message });
        }
      });

    return () => {
      cancelled = true;
    };
  }, [setStatus]);

  const updateList = (key, values) => {
    const next = { ...config, [key]: values };
    setConfig(next);
    setRaw(JSON.stringify(next, null, 2));
  };

  const updateConfig = (next) => {
    setConfig(next);
    setRaw(JSON.stringify(next, null, 2));
  };

  const updateRadar = (path, value) => {
    const next = updateNestedConfig(
      { ...config, radar: mergeRadarConfig(config) },
      ["radar", ...path],
      value
    );
    updateConfig(next);
  };

  const resetRadar = () => {
    const next = updateNestedConfig(config, ["radar"], cloneRadarDefaults());
    updateConfig(next);
    setStatus({ type: "ok", message: "Reset radar dials to defaults." });
  };

  const applyPreset = (presetKey) => {
    const preset = RADAR_PRESETS[presetKey];
    if (!preset) return;

    const next = updateNestedConfig(config, ["radar"], preset.apply());
    updateConfig(next);
    setStatus({ type: "ok", message: `Applied ${preset.label} radar preset.` });
  };

  const save = async () => {
    let parsed;
    try {
      parsed = JSON.parse(raw);
    } catch (error) {
      setStatus({ type: "error", message: error.message });
      return;
    }

    const payload = await api("/api/config", {
      method: "POST",
      body: JSON.stringify({ config: parsed }),
    });
    updateConfig(payload.config);
    setState({ ...state, config: payload.config });
    setStatus({ type: "ok", message: "Saved areas.json." });
  };

  return h(
    React.Fragment,
    null,
    h(
      "div",
      { className: "grid" },
      h(ListEditor, {
        title: "Research Topics",
        values: config.research_topics || [],
        onChange: (values) => updateList("research_topics", values),
      }),
      h(ListEditor, {
        title: "Preferred Sources",
        values: config.preferred_sources || [],
        onChange: (values) => updateList("preferred_sources", values),
      })
    ),
    h(
      "section",
      { className: "panel" },
      h("h2", null, "Radar Presets"),
      h(
        "p",
        { className: "small" },
        "Choose a starting point, then fine-tune the dials and domain weights below."
      ),
      h(
        "div",
        { className: "preset-grid" },
        Object.entries(RADAR_PRESETS).map(([key, preset]) =>
          h(
            "button",
            {
              key,
              className: "preset-card",
              onClick: () => applyPreset(key),
            },
            h("div", { className: "preset-title" }, preset.label),
            h("div", { className: "preset-description" }, preset.description)
          )
        )
      )
    ),
    h(
      "section",
      { className: "panel" },
      h(
        "div",
        { className: "panel-head" },
        h("h2", null, "Radar Score"),
        h("button", { className: "button", onClick: resetRadar }, "Reset Dials")
      ),
      h(
        "p",
        { className: "small" },
        "These dials tune the radar score used for deduped stories, source ranking, and the triage view."
      ),
      h(
        "div",
        { className: "dial-grid" },
        h(SliderDial, {
          label: "Hot threshold",
          hint: "Scores at or above this become the top tier.",
          value: radar.thresholds.hot,
          min: 0,
          max: 12,
          step: 0.1,
          onChange: (value) =>
            updateRadar(
              ["thresholds", "hot"],
              clamp(value, radar.thresholds.strong + 0.1, 12)
            ),
        }),
        h(SliderDial, {
          label: "Strong threshold",
          hint: "Items above this are worth immediate attention.",
          value: radar.thresholds.strong,
          min: 0,
          max: 10,
          step: 0.1,
          onChange: (value) =>
            updateRadar(
              ["thresholds", "strong"],
              clamp(
                value,
                radar.thresholds.watch + 0.1,
                radar.thresholds.hot - 0.1
              )
            ),
        }),
        h(SliderDial, {
          label: "Watch threshold",
          hint: "Below this, stories stay in the background lane.",
          value: radar.thresholds.watch,
          min: 0,
          max: 8,
          step: 0.1,
          onChange: (value) =>
            updateRadar(
              ["thresholds", "watch"],
              clamp(value, 0, radar.thresholds.strong - 0.1)
            ),
        }),
        h(SliderDial, {
          label: "Trusted-domain boost",
          hint: "How much a top-tier domain helps the score.",
          value: Object.values(radar.weights.trusted_domains).reduce(
            (sum, current) => sum + Number(current || 0),
            0
          ) / Math.max(Object.keys(radar.weights.trusted_domains).length, 1),
          min: 0,
          max: 4,
          step: 0.05,
          onChange: (value) => {
            const next = {};
            Object.keys(radar.weights.trusted_domains).forEach((domain) => {
              next[domain] = value;
            });
            updateRadar(["weights", "trusted_domains"], next);
          },
          unit: "",
        }),
        h(SliderDial, {
          label: "Freshness boost (6h)",
          hint: "Rewards stories that are very fresh.",
          value: radar.weights.freshness["6h"],
          min: 0,
          max: 4,
          step: 0.05,
          onChange: (value) => updateRadar(["weights", "freshness", "6h"], value),
        }),
        h(SliderDial, {
          label: "Freshness boost (24h)",
          hint: "Rewards stories from the last day.",
          value: radar.weights.freshness["24h"],
          min: 0,
          max: 3,
          step: 0.05,
          onChange: (value) => updateRadar(["weights", "freshness", "24h"], value),
        }),
        h(SliderDial, {
          label: "Duplicate bonus",
          hint: "How much repeated coverage should lift a story.",
          value: radar.weights.duplicate_bonus_max,
          min: 0,
          max: 4,
          step: 0.05,
          onChange: (value) => updateRadar(["weights", "duplicate_bonus_max"], value),
        }),
        h(SliderDial, {
          label: "Duplicate curve",
          hint: "How quickly repeated copies boost the score.",
          value: radar.weights.duplicate_bonus_scale,
          min: 0,
          max: 1.5,
          step: 0.01,
          onChange: (value) => updateRadar(["weights", "duplicate_bonus_scale"], value),
        })
      )
    ),
    h(DomainWeightsEditor, {
      weights: radar.weights.trusted_domains,
      onChange: (nextWeights) => updateRadar(["weights", "trusted_domains"], nextWeights),
    }),
    h(RadarPreview, {
      config: radar,
      samples: previewSamples,
      selectedSampleId,
      onSampleChange: setSelectedSampleId,
      comparePreset,
      onComparePresetChange: setComparePreset,
    }),
    h(
      "section",
      { className: "panel" },
      h("h2", null, "Raw areas.json"),
      h("textarea", {
        className: "textarea",
        style: { minHeight: 420, fontFamily: "Consolas, monospace" },
        value: raw,
        onChange: (event) => setRaw(event.target.value),
      }),
      h("div", { style: { marginTop: 12 } }, h("button", { className: "button primary", onClick: save }, "Save Config"))
    )
  );
}

function App() {
  const { state, setState, status, setStatus, reload } = useAdminState();
  const [tab, setTab] = useState("overview");

  const tabs = useMemo(
    () => [
      ["overview", "Overview"],
      ["inbox", "Clips & Sources"],
      ["config", "Config"],
    ],
    []
  );

  if (!state) {
    return h("div", { className: "shell" }, h("div", { className: "topbar" }, h("div", { className: "title" }, "Signal Garden Admin")), h("main", { className: "layout" }, h("section", { className: "panel" }, "Loading...")));
  }

  return h(
    "div",
    { className: "shell" },
    h(
      "header",
      { className: "topbar" },
      h("div", null, h("div", { className: "title" }, "Signal Garden Admin"), h("div", { className: "subtitle" }, "React control surface for research topics, personal sources, and inbox clips")),
      h("div", { className: "actions" }, h("button", { className: "button ghost", onClick: reload }, "Reload"))
    ),
    h(
      "main",
      { className: "layout" },
      h(
        "aside",
        { className: "sidebar" },
        h(
          "nav",
          { className: "nav" },
          tabs.map(([key, label]) =>
            h("button", { key, className: tab === key ? "active" : "", onClick: () => setTab(key) }, label)
          )
        ),
        h("div", { className: "pathbox" }, h("strong", null, "Vault"), h("div", null, state.paths?.vault), h("strong", null, "Config"), h("div", null, state.paths?.config))
      ),
      h(
        "section",
        { className: "content" },
        h(Status, { status }),
        tab === "overview" && h(Overview, { state }),
        tab === "inbox" && h(Inbox, { state, setState, setStatus }),
        tab === "config" && h(Config, { state, setState, setStatus })
      )
    )
  );
}

ReactDOM.createRoot(document.getElementById("root")).render(h(App));
