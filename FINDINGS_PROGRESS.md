# DekhoKaise Findings Progress

Last updated: 2026-12-13

This tracker executes the remediation plan in [FINDINGS.md](FINDINGS.md). Finding IDs and evidence are indexed in [findings_registry.csv](findings_registry.csv).

## Status Summary

| State | Task count |
| --- | ---: |
| Not started | 19 |
| In progress | 0 |
| Completed | 3 |
| Failed | 0 |

## Not started

### P0 — Correctness, content, and useful QA

- [ ] **P0-001 — Build one authoritative audio/visual timeline**
  - **Findings:** F-001
  - **Files:** `pipeline/synthesize_audio.py`, `pipeline/render_short.py`
  - **Work:** Preserve raw narration duration, represent intentional pauses explicitly, and place or pad every WAV at its resolved beat timestamp.
  - **Done when:** Narration does not lead later visual beats by 0.3/0.6/0.9s and the final beat is not truncated.

- [ ] **P0-002 — Replace silent trimming with strict media verification**
  - **Findings:** F-001, F-007
  - **Files:** `pipeline/render_short.py`
  - **Work:** Remove `-shortest` as a mismatch mask; verify 30fps, stream durations, total duration, and audio/video alignment.
  - **Done when:** Output differs from the resolved timeline by no more than one frame and mismatches fail loudly.

- [ ] **P0-003 — Eliminate clipping, overflow, and invalid measured geometry**
  - **Findings:** F-002, F-003
  - **Files:** `base/scene.html`, `pipeline/render_short.py`
  - **Work:** Fit zoom to actual content, measure rendered nodes, fit/wrap text, and check post-transform bounds including shadows.
  - **Done when:** Merchant Bank and `merchant@upi` render completely, and stress fixtures report no unintended overflow or collisions.

- [ ] **P0-004 — Rewrite the UPI golden-master script and copy roles**
  - **Findings:** F-009, F-010
  - **Files:** `episodes/ep01_upi_qr/episode.json`, `pipeline/generate_episode.py`
  - **Work:** Teach scan → address → confirmation/PIN → debit → NPCI routing → credit; remove duplicate labels and jargon-led headlines.
  - **Done when:** The story resolves the hook accurately and every text channel contributes distinct information.

- [ ] **P0-005 — Invalidate stale OmniVoice audio by content hash**
  - **Findings:** F-012
  - **Files:** Kaggle/Colab workers, episode/audio manifest
  - **Work:** Hash narration/TTS text, model, reference voice, and voice configuration; regenerate only missing or stale beats.
  - **Done when:** Script edits cannot silently reuse old narration and unchanged beats remain cached.

- [ ] **P0-006 — Generate beat-aware QA artifacts**
  - **Findings:** F-006, F-007
  - **Files:** `pipeline/render_short.py`
  - **Work:** Capture every beat at start/middle/end and around transitions; label beat/time; remove timestamp-zero fallback.
  - **Done when:** No beat is omitted or unintentionally duplicated and extraction failure stops QA.

### P1 — Semantic template, motion, captions, and audio quality

- [ ] **P1-001 — Introduce renderer-owned semantic layouts**
  - **Findings:** F-002, F-003, F-004, F-005
  - **Files:** `pipeline/generate_episode.py`, `base/scene.html`, `base/theme.css`
  - **Work:** Add `hero`, `scan`, `reveal`, `flow`, `comparison`, `steps`, and `summary` layouts as appropriate; retire LLM-authored pixel coordinates after compatibility migration.
  - **Done when:** The LLM supplies semantic content while the renderer owns positioning, fitting, zoom, and collisions.

- [ ] **P1-002 — Add deterministic topic-specific SVG illustrations**
  - **Findings:** F-004
  - **Files:** `base/scene.html`, reusable visual asset modules
  - **Work:** Add QR, phone, payload, authorization, bank, router, and success-receipt drawings instead of representing every concept as a text card.
  - **Done when:** The UPI episode is understandable from its visual sequence and each beat has a meaningful visual hero.

- [ ] **P1-003 — Add intra-beat deterministic motion**
  - **Findings:** F-005
  - **Files:** `base/scene.html`, episode schema
  - **Work:** Drive scan sweeps, payload extraction, packet movement, connector drawing, and confirmation events from `localT`.
  - **Done when:** Scenes progress throughout narration and scrubbing the same timestamp always produces the same frame.

- [ ] **P1-004 — Redesign canvas composition and text hierarchy**
  - **Findings:** F-004, F-010
  - **Files:** `base/scene.html`, `base/theme.css`, `GEMINI.md`
  - **Work:** Separate text-safe from visual-safe regions, remove duplicated badges, enlarge useful visuals, and either animate the host meaningfully or remove it.
  - **Done when:** The layout no longer resembles nested cards around tiny diagrams and platform UI does not cover essential text.

- [ ] **P1-005 — Add narration-timed subtitles and real line validation**
  - **Findings:** F-008
  - **Files:** Episode schema, audio alignment stage, `base/scene.html`, QA
  - **Work:** Separate concise teaching takeaways from phrase-level subtitles and validate actual rendered lines.
  - **Done when:** Subtitles track speech and every cue fits within two rendered lines at 1080×1920.

- [ ] **P1-006 — Standardize OmniVoice voice, pronunciation, and pacing**
  - **Findings:** F-011, F-013
  - **Files:** Kaggle/Colab workers, episode schema, audio manifest
  - **Work:** Use an approved reference voice and pinned settings; add `narration_tts`; target intelligible technical Hinglish pacing.
  - **Done when:** A listening pass confirms consistent timbre/pronunciation and pacing is appropriate, normally around 155–180 WPM.

- [ ] **P1-007 — Add loudness normalization and restrained sound design**
  - **Findings:** F-013
  - **Files:** `pipeline/render_short.py`, licensed audio assets/configuration
  - **Work:** Normalize finished speech, optionally mix licensed music/SFX, and duck music beneath narration.
  - **Done when:** Speech measures approximately −16 LUFS with true peak around −1.5 dBTP and remains clear on phone speakers.

- [ ] **P1-008 — Bundle and verify fonts**
  - **Findings:** F-014
  - **Files:** `base/theme.css`, font assets, `pipeline/render_short.py`
  - **Work:** Bundle licensed WOFF2 fonts and await `document.fonts.ready` before capture.
  - **Done when:** Local and CI output use identical fonts with no missing glyphs or fallback layout shifts.

### P2 — Regression coverage, delivery, and pipeline reliability

- [ ] **P2-001 — Set explicit encoding and faststart settings**
  - **Findings:** F-015
  - **Files:** `pipeline/render_short.py`
  - **Work:** Select reviewed H.264 quality/preset, AAC bitrate/sample rate, color metadata, and `+faststart`.
  - **Done when:** Thin lines and small text remain clear at reasonable file size and the MP4 is web-ready.

- [ ] **P2-002 — Consolidate the incompatible whiteboard renderer**
  - **Findings:** F-016
  - **Files:** `base/whiteboard.html`, `base/scene.html`, canonical schema
  - **Work:** Merge the whiteboard into semantic layouts or provide a tested compatibility adapter.
  - **Done when:** No supported renderer silently produces an empty board from a valid episode.

- [ ] **P2-003 — Make Kaggle dispatch single-path and idempotent**
  - **Findings:** F-017
  - **Files:** `.github/workflows/render-reel.yml`, `.github/workflows/trigger-kaggle-audio.yml`
  - **Work:** Prevent the episode commit and explicit kernel push from launching competing runs.
  - **Done when:** One episode revision creates one intended audio run and no racing audio pushes.

- [ ] **P2-004 — Render every changed episode**
  - **Findings:** F-018
  - **Files:** `.github/workflows/render-reel.yml`
  - **Work:** Use a changed-episode matrix or explicit per-episode dispatch instead of `head -n 1` selection.
  - **Done when:** Every newly synthesized episode is rendered and uploaded exactly once.

- [ ] **P2-005 — Add automated regression fixtures and tests**
  - **Findings:** F-003, F-006, F-007, F-008
  - **Files:** Test suite, QA/render modules, CI
  - **Work:** Cover long labels, three-node flows, maximum zoom, Hinglish text, missing frames, timing drift, and actual caption wrapping.
  - **Done when:** The defects in the supplied `final_short.mp4` and `qa_sheet.png` fail automated tests before release.

## In progress

_No tasks are currently in progress._

## Completed

- [x] **DOC-001 — Create the finding registry, detailed report, and progress tracker**
  - **Findings:** All
  - **Files:** `findings_registry.csv`, `FINDINGS.md`, `FINDINGS_PROGRESS.md`
  - **Completed:** 2026-12-13

- [x] **DOC-002 — Update the project rulebook for the remediation direction**
  - **Findings:** F-001 through F-018 as applicable
  - **Files:** `GEMINI.md`
  - **Completed:** 2026-12-13

- [x] **DOC-003 — Correct audio documentation and explicitly reject Edge TTS fallback**
  - **Findings:** F-019
  - **Files:** `README.md`, `GEMINI.md`
  - **Result:** OmniVoice through Kaggle/Colab is the only documented speech-synthesis path; missing audio must fail loudly.
  - **Completed:** 2026-12-13

## Failed

_No tasks have failed. If a task fails, move it here with the error, attempted change, rollback/mitigation, and next action._
