---
name: dekhokaise-reel
description: Builds 4-beat Short or deep-dive Long episode.json specs and sandbox configs in Hinglish or English, locks real audio durations via ffprobe into resolved_timeline.json, renders 1080x1920 Ligne Claire MP4s via Playwright + FFmpeg, and generates qa_sheet.png and metadata.json. Use when creating or rendering DekhoKaise episodes.
---

# DekhoKaise Reel Workflow

1. **Create Episode Spec (`episodes/<id>/episode.json`):**
   - Set `format` (`"short"` or `"long"`) and `text_mode` (`"hinglish"` or `"english"`).
   - For `"short"`, use a 4-beat Hook -> Reveal -> Mechanism -> Punchline flow for general viewers.
   - For `"long"`, open with a brief deep-dive framing rather than a long teaser, then step through deeper mechanics, edge cases, and wrap-up.
   - Keep `caption_lines` to **at most 2 lines** per beat and keep all nodes/props/text inside `x: 72..910`, `y: 240..1440` (`1080x1920`).

2. **Audio-First Timeline Lock (`resolved_timeline.json`):**
   - Check `episodes/<id>/audio/beat_XX.wav` first; reuse existing GPU-generated `.wav` files without re-synthesizing them, and use fallback synthesis only when missing.
   - Measure every `.wav` with `ffprobe` to compute exact `start_sec`, `duration_sec`, and `end_sec`.

3. **Deterministic Render, QA Sheet & Metadata:**
   - Render frames at `30 fps` via `window.renderAtTime(t)` in `base/scene.html` and mux audio with FFmpeg into `final_short.mp4`, then remove temporary frame PNGs.
   - Verify `final_short.mp4` (`1080x1920`, `30 fps`, video + audio streams) with `ffprobe` and create a contact sheet `qa_sheet.png`.
   - Generate `metadata.json` containing a clear title, concise description, and 3–6 focused hashtags aligned with `text_mode`.