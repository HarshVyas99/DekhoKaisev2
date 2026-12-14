# DekhoKaise Artifact and Codebase Findings

**Review date:** 2026-12-13  
**Artifacts reviewed:** Uploaded `final_short.mp4` and `qa_sheet.png`  
**Code reviewed:** Episode generation and schema, HTML/CSS renderers, timeline builder, MP4/QA renderer, Kaggle and Colab OmniVoice workers, GitHub Actions workflows, sandbox, WAV assets, and project documentation  
**Execution constraint:** GitHub Actions for orchestration/rendering and Kaggle/Colab for OmniVoice synthesis remain the chosen approach  
**Audio policy:** OmniVoice only. Edge TTS fallback is not wanted and must not be added

Detailed execution status lives in [FINDINGS_PROGRESS.md](FINDINGS_PROGRESS.md); the sortable index lives in [findings_registry.csv](findings_registry.csv).

## Executive Summary

The supplied MP4 is a functioning slideshow prototype, but it is not ready to serve as the reusable reel template. The primary causes are architectural rather than computational:

1. Visual and narration timelines are constructed differently, causing cumulative sync drift.
2. The LLM controls raw coordinates while the renderer clamps and zooms them without post-transform bounds checks.
3. Every concept is represented as a small generic text card in the same large rectangular stage.
4. Visual progression stops after a short entrance, leaving most frames static.
5. The UPI script omits essential authorization and banking steps.
6. QA samples the wrong times and validates little beyond stream presence and dimensions.

The recommended response is to fix timing and factual correctness first, then build one semantic, renderer-owned UPI golden master before scaling to more topics.

## Artifact Measurements

### Media

- Video: **1080×1920**, **30fps**, H.264, **623 frames**
- Audio: AAC, mono, **24kHz**
- Final duration: approximately **20.79s**
- Resolved visual timeline implied by the WAVs: **21.99s**
- Audio peak: approximately **−5.93dBFS**
- No sample clipping was detected in the decoded output
- Approximately **92% of adjacent frame pairs** were effectively static in a downsampled pixel comparison
- Approximate narration pacing: **180–211 words per minute**

These are objective stream/waveform/frame checks. Voice timbre and pronunciation still require a subjective listening pass.

### Timing Evidence

| Beat | WAV duration | Visual duration | Visual start | Actual narration start | Narration error |
| --- | ---: | ---: | ---: | ---: | ---: |
| Hook | 5.20s | 5.50s | 0.00s | 0.00s | 0.00s |
| Reveal | 5.13s | 5.43s | 5.50s | 5.20s | 0.30s early |
| Mechanism | 6.13s | 6.43s | 10.93s | 10.33s | 0.60s early |
| Punchline | 4.33s | 4.63s | 17.36s | 16.46s | 0.90s early |

### Visible Defects

- Merchant Bank is clipped in the mechanism scene.
- `merchant@upi` escapes the VPA card.
- The stage is mostly empty and the actual diagrams are very small.
- The same header/stage/caption composition is used for every beat.
- `HOOK + HOOK` and `REVEAL + REVEAL` duplicate information.
- The QA sheet samples Hook twice and Mechanism twice.
- Most visual content ends near `y=1440`, leaving a large unused lower region.
- The UPI topic lacks recognizable QR, phone, authorization, debit/credit, and receipt visuals.

---

## P0 — Correctness and Release-Blocking Findings

### F-001 — Audio and visual timelines drift and the MP4 is truncated

**Severity:** Critical  
**Status:** Open  
**Tasks:** P0-001, P0-002

`pipeline/synthesize_audio.py:38-46` adds 0.3 seconds to each visual beat. `pipeline/render_short.py:113-129` concatenates the original WAVs without those pauses. The mux command at `pipeline/render_short.py:131-140` then uses `-shortest`, concealing the disagreement by trimming the intended visual timeline.

**Required change:** Create one authoritative timeline. Store raw narration duration separately from beat duration and materialize intentional pre/post-roll silence into the audio or place each WAV at its resolved timestamp. Remove `-shortest` as a mismatch mask.

**Acceptance:** Beat boundaries and final stream durations agree within one frame; intentional offsets are represented explicitly in both media streams.

### F-002 — Camera zoom clips mechanism nodes after coordinate clamping

**Severity:** High  
**Status:** Open  
**Tasks:** P0-003, P1-001

Nodes are clamped in unscaled coordinates at `base/scene.html:285-291`, then the whole stage is scaled at `base/scene.html:272-275`. In the supplied episode, Merchant Bank begins at `x=750`, has width 150, and the beat uses zoom 1.2. Its post-transform right edge is approximately 898px inside an 838px stage, before shadow allowances.

**Required change:** Fit zoom to measured content bounds and include borders/shadows. Temporarily cap zoom at 1.0 if necessary while semantic layout is implemented.

**Acceptance:** No content or shadow is clipped at any supported zoom or sampled animation time.

### F-003 — Text overflows cards and measured geometry disagrees with rendered geometry

**Severity:** High  
**Status:** Open  
**Tasks:** P0-003, P1-001, P2-005

`merchant@upi` visibly spills outside its card. Narrow cards have little usable text width after padding. `minHeight` lets actual content grow beyond the dimensions used for positioning and connectors.

**Required change:** Add text fitting/wrapping, use actual DOM measurements, and detect `scrollWidth`/`scrollHeight` overflow and pairwise collisions.

**Acceptance:** Normal and deliberately difficult fixtures produce no unintended overflow, clipping, collisions, or misaligned connectors.

### F-006 — QA contact-sheet sampling duplicates beats and can hide extraction failure

**Severity:** High  
**Status:** Open  
**Task:** P0-006

`pipeline/render_short.py:27-35` samples global percentages rather than beat boundaries. With this MP4, 5% and 22% both select Hook; 62% and 80% both select Mechanism. If extraction returns successfully without creating a PNG, `pipeline/render_short.py:44-53` substitutes timestamp zero and can create a literal duplicate.

**Required change:** Sample every beat at start/middle/end and around transitions; label beat/time and fail loudly on extraction errors.

**Acceptance:** Every beat and transition receives intentional coverage, with no silent fallback frames.

### F-007 — Automated media QA checks only stream presence and dimensions

**Severity:** High  
**Status:** Open  
**Tasks:** P0-002, P0-006, P2-005

`pipeline/render_short.py:9-24` does not verify fps, expected duration, audio/video agreement, beat alignment, overflow, collisions, actual caption lines, loudness, or intentional motion.

**Required change:** Add automated media, DOM-layout, and audio gates plus regression fixtures.

**Acceptance:** CI rejects the classes of defects present in the supplied artifacts before release upload.

### F-009 — UPI script omits authorization and oversimplifies payment responsibilities

**Severity:** High  
**Status:** Open  
**Task:** P0-004

The episode implies scan-to-instant-payment and omits payee/amount confirmation and UPI PIN. “QR contains account data” can imply sensitive bank-account details are embedded, while “NPCI router verify karta hai” collapses distinct payer-bank, NPCI, and payee-bank responsibilities.

**Required change:** Rewrite the golden master around:

1. Scan reads payment information; it does not itself transfer money.
2. QR provides a payment address such as VPA plus relevant payee metadata.
3. The user confirms payee/amount and authorizes with UPI PIN.
4. The payer side verifies and debits, NPCI routes, and the payee side credits.
5. Debit and credit confirmations resolve into success.

**Acceptance:** The narrative is accurate, complete for a broad-audience short, and resolves the opening question without jargon-first exposition.

### F-012 — Existing WAVs are reused even after narration changes

**Severity:** High  
**Status:** Open  
**Task:** P0-005

Both OmniVoice workers skip every existing nonempty WAV without checking whether narration, TTS text, model, or voice configuration changed. A content rewrite can therefore retain old speech or fail to trigger a useful new render.

**Required change:** Add a per-beat audio manifest hash covering narration/TTS text and all voice-affecting settings.

**Acceptance:** Changed narration invalidates only affected audio; unchanged beats remain cached.

---

## P1 — Template, Content Presentation, and Audio Findings

### F-004 — Generic tiny cards leave most of the visual stage empty

**Severity:** High  
**Status:** Open  
**Tasks:** P1-001, P1-002, P1-004

The supplied episode’s cards occupy approximately **3.4–6.6%** of the fixed 838×750 stage. The schema supports only generic text nodes and edges, so QR, app, router, bank, and success all become variations of the same card.

**Required change:** Introduce renderer-owned semantic layouts and deterministic SVG kinds such as `qr`, `phone`, `payload`, `authorization`, `router`, `bank`, and `success`.

**Acceptance:** Every beat has a clear visual hero, meaningful occupancy, and topic-specific visual storytelling rather than labeled boxes in an empty rectangle.

### F-005 — Scenes are effectively static after their short entrance

**Severity:** High  
**Status:** Open  
**Tasks:** P1-001, P1-003

The camera entrance finishes in about 0.35 seconds and node reveals finish shortly afterward. `localT` is not used for subsequent visual storytelling.

**Required change:** Add deterministic events for scan sweeps, payload extraction, authorization, packet routing, debit/credit, and receipt resolution.

**Acceptance:** Every beat has purposeful progression and scrubbing a timestamp remains deterministic.

### F-008 — Captions are static beat panels and two array entries do not guarantee two rendered lines

**Severity:** Medium  
**Status:** Open  
**Tasks:** P1-005, P2-005

`caption_lines` remain unchanged for a whole beat. Validation counts array elements rather than rendered lines, so wrapping can exceed the stated two-line limit.

**Required change:** Separate concise teaching takeaways from phrase-timed narration subtitles and validate actual rendered lines.

**Acceptance:** Subtitles follow speech and every cue fits within two actual rendered lines.

### F-010 — Headline, badge, caption, and node copy is redundant and jargon-led

**Severity:** Medium  
**Status:** Open  
**Tasks:** P0-004, P1-004

The header displays both badge and act, producing exact duplicates in Hook and Reveal. Punchline repeats Success in the headline, caption, and node. “NPCI Router Magic” does not explain the mechanism.

**Required change:** Assign distinct roles: progress indicator, audience-first headline, concise takeaway, and diagram label.

**Acceptance:** No text channel merely repeats another, and technical terms appear only when needed and explained.

### F-011 — Independent TTS calls do not guarantee consistent voice or pronunciation

**Severity:** High  
**Status:** Open  
**Task:** P1-006

Both workers generate each beat independently. The default uses a general voice instruction rather than a fixed reference voice. `text_mode` is passed to `resolve_voice_kwargs()` but does not influence the instruction.

**Required change:** Use one approved, licensed reference voice and pinned configuration. Add `narration_tts` for pronunciation control separately from display copy.

**Acceptance:** A listening pass confirms consistent timbre, tone, and pronunciation of terms such as QR, UPI, VPA, and NPCI.

### F-013 — Narration pacing and final sound finishing are not controlled

**Severity:** Medium  
**Status:** Open  
**Tasks:** P1-006, P1-007

Measured pacing is approximately 180–211 WPM, fast for new technical Hinglish concepts. There is no loudness normalization, music, SFX, or ducking. Clipping is not the observed problem.

**Required change:** Tune script/TTS pacing, normally around 155–180 WPM where appropriate, and add two-pass loudness normalization plus restrained licensed sound design.

**Acceptance:** Speech is intelligible on phone speakers, approximately −16 LUFS with true peak around −1.5dBTP, and free of clipping.

### F-014 — Typography depends on fonts available on the runner

**Severity:** Medium  
**Status:** Open  
**Task:** P1-008

`base/theme.css:21` names Plus Jakarta Sans and Noto Sans Devanagari but the project does not bundle/load them or await `document.fonts.ready`. Local and CI output can therefore differ.

**Required change:** Bundle licensed WOFF2 fonts and wait for font readiness before frame capture.

**Acceptance:** Local and CI use identical fonts with no missing glyphs or fallback-driven layout shifts.

---

## P2 — Delivery and Maintainability Findings

### F-015 — Video/audio encoding and delivery settings are left to FFmpeg defaults

**Severity:** Low  
**Status:** Open  
**Task:** P2-001

`pipeline/render_short.py:131-140` selects H.264/AAC but does not specify CRF, preset, AAC bitrate, faststart, or color metadata.

**Required change:** After correctness and design fixes, select explicit line-art-friendly quality and delivery settings.

**Acceptance:** Text and thin lines remain clear at reasonable size; output is 1080×1920, 30fps, H.264/AAC, and web-ready.

### F-016 — Alternate whiteboard renderer is schema-incompatible with generated episodes

**Severity:** Medium  
**Status:** Open  
**Task:** P2-002

`base/whiteboard.html` expects `whiteboard`, `label`, `sublabel`, and `arrows`; the canonical generator/main renderer use `scene`, `title`, `detail`, and `edges`. A normal timeline can therefore produce an empty whiteboard.

**Required change:** Consolidate on the semantic scene system or add a tested adapter.

**Acceptance:** Every supported renderer consumes the canonical schema without silently dropping the scene.

### F-017 — Topic dispatch can start duplicate Kaggle audio runs

**Severity:** Medium  
**Status:** Open  
**Task:** P2-003

`render-reel.yml` commits `episode.json` and explicitly pushes the Kaggle kernel. The commit also triggers `trigger-kaggle-audio.yml`, allowing competing runs and pushes.

**Required change:** Use one dispatch path and make audio runs idempotent per episode revision.

**Acceptance:** One episode revision creates one intended audio run.

### F-018 — A multi-episode audio commit renders only the first selected episode

**Severity:** Medium  
**Status:** Open  
**Task:** P2-004

Workers iterate all episodes, but `render-reel.yml:94` selects the first changed WAV using `head -n 1`.

**Required change:** Render all changed episodes or use a per-episode matrix/dispatch.

**Acceptance:** Every episode with newly committed audio is rendered and uploaded exactly once.

---

## Documentation Finding Resolved During This Review

### F-019 — README documented an Edge TTS fallback that does not exist

**Severity:** Medium  
**Status:** Closed  
**Task:** DOC-003

The previous README described Edge TTS synthesis, but `pipeline/synthesize_audio.py:30-36` requires OmniVoice WAVs and `requirements.txt` contains no Edge TTS dependency.

**Resolution:** The documentation now explicitly defines **OmniVoice through Kaggle/Colab as the only speech-synthesis path**. Missing audio must fail loudly. No Edge TTS fallback should be added.

---

## Target UPI Golden Master

| Beat | Narrative purpose | Visual treatment |
| --- | --- | --- |
| Hook | “QR scan hua… par kya paisa abhi chala gaya?” | Phone scans merchant QR; pause before payment; takeaway **Scan ≠ Payment**. |
| Reveal | QR contains a payment address and relevant payee metadata, not money. | Scan beam opens QR into VPA/payee tokens; no payment packet moves yet. |
| Mechanism | Confirm payee/amount and UPI PIN → payer verifies/debits → NPCI routes → payee credits. | One payment packet moves through numbered, narration-linked steps. |
| Payoff | Payment completes when debit and credit are confirmed. | Debit ✓ and Credit ✓ resolve into a success receipt; repeat the useful mental model, not generic “magic”. |

Target duration should follow natural narration, approximately **28–35 seconds** for this story, rather than forcing each beat to ten seconds.

## Target Template Rules

- Keep the 1080×1920 canvas and Ligne Claire identity.
- Separate **text-safe** from **visual-safe** areas; backgrounds and nonessential illustrations may extend beyond text-safe bounds.
- Replace duplicated badges with small brand/progress information.
- Use a large visual storytelling area rather than nested cards.
- Let the renderer compute layout, zoom, text fitting, and collisions.
- Use concise teaching takeaways plus timed narration subtitles.
- Use deterministic motion tied to `localT`.
- Either make the host expressive and narratively useful or remove it.

## Definition of Done for the Golden Master

- Audio/visual beat starts and final durations agree within one frame.
- Every UPI step from scan through debit/credit is accurate and visually represented.
- No text, card, illustration, border, or shadow clips unintentionally.
- No subtitle exceeds two actual rendered lines.
- Every beat has a clear visual hero and purposeful motion.
- Voice and pronunciation pass a listening review; finished loudness meets the audio target.
- QA covers every beat and transition and fails on extraction/media/layout errors.
- New narration cannot reuse stale WAVs.
- GitHub Actions, Kaggle, and Colab remain the execution approach; no Edge TTS fallback is introduced.
