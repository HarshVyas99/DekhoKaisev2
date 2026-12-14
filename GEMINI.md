# DekhoKaise (`dekhokaise-v2`) — Project Rulebook

## Core Architecture & Single-Pass Rule
- Build fast, deterministic educational videos and interactive explainers for `DekhoKaise` without open-ended multi-agent edit loops.
- Keep visual rendering deterministic in `base/scene.html`, driven by `window.renderAtTime(t)` in seconds and `resolved_timeline.json`.
- Keep **GitHub Actions for orchestration/rendering** and **Kaggle or Colab for GPU OmniVoice synthesis**. A GPU renderer is not required.
- **OmniVoice is the only speech-synthesis path. Do not add or document an Edge TTS fallback.** Missing or invalid OmniVoice WAVs must fail loudly.
- Never use pixelated/retro-grid art or blocky pixel branding unless explicitly requested for a technical topic.
- Treat [FINDINGS.md](FINDINGS.md) and [FINDINGS_PROGRESS.md](FINDINGS_PROGRESS.md) as the remediation plan and execution tracker. Do not describe planned capabilities as already implemented.

## Episode Semantics & Renderer Ownership
- Current episodes use LLM-authored node coordinates; this is a legacy compatibility path with known clipping and overflow defects.
- Move episode generation toward semantic scenes: `layout`, entities, visual `kind`, labels, states, and deterministic `events`.
- The renderer—not the LLM—must own pixel positions, node dimensions, text fitting, camera zoom, connector paths, spacing, and collision avoidance.
- Support reusable layouts such as `hero`, `scan`, `reveal`, `flow`, `comparison`, `steps`, and `summary` rather than forcing every topic into identical cards.
- Prefer deterministic inline SVG illustrations for topic-specific objects such as QR codes, phones, payment payloads, banks, routers, and receipts.
- Consolidate renderer schemas. `base/whiteboard.html` must not silently discard a valid canonical scene.

## Canvas & Safe Zones (`1080 x 1920`, `9:16`, `30 fps`)
- Preserve the full canvas and target frame rate.
- **Legacy Critical Safe Box:** `x: 72..910` (`838px` wide), `y: 240..1440` (`1200px` tall). Existing scenes must remain inside it after all transforms, borders, and shadows until the template migration is complete.
- Replace the single oversized foreground restriction with separately defined **text-safe** and **visual-safe** regions during the template redesign.
- Essential copy, subtitles, and meaningful symbols must avoid platform UI. Backgrounds and nonessential illustrations may extend beyond text-safe bounds.
- Do not use safe-zone rules to justify tiny heroes inside large empty containers. Every beat needs a clear visual focal point and useful occupancy.

## Ligne Claire Visual & Typography Rules
- **Colors:** Cream paper `#F7F3E9`, card surface `#FFFDF8`, charcoal ink `#1A1D24`, primary accent `#E85D3F`, secondary accent `#1F6FEB`, success `#1E8E5A`, muted `#D8D2C5`.
- **Line & Shadow Discipline:** `4.5px` hero ink strokes (`stroke-linecap: round; stroke-linejoin: round`) and flat `6px 6px 0px #1A1D24` cel shadows. No gradients or Gaussian blur shadows.
- **Typography:** Minimum `28px` font size (`50–56px` headlines, `44–50px` captions, `32–38px` node labels), subject to deliberate template exceptions for metadata only.
- Bundle licensed fonts and await `document.fonts.ready` before capture. Local and CI renders must use the same fonts with no missing glyphs.
- Never exceed **two actual rendered subtitle/caption lines**. Two JSON array entries are not sufficient validation because each entry can wrap.
- Fit or wrap text intentionally. Unintended overflow, collisions, clipped shadows, and silently clamped invalid layouts are release-blocking defects.

## Content, Narrative & Motion Rules
- **Modes:** Support `hinglish` and `english` text/content modes (`text_mode`).
- **Short (`format: "short"`):** General-audience four-beat arc (`hook`, `reveal`, `mechanism`, `punchline`). Duration should follow natural narration rather than forcing every beat to ten seconds.
- **Long (`format: "long"`):** Explanatory deep dive that opens with brief framing and walks through deeper mechanics, edge cases, and takeaways across structured acts/beats.
- **Sandbox (`format: "sandbox"` / `sandbox/`):** Hands-on interactive browser view with language toggles and live parameter controls.
- Keep explanations accurate and complete for the promised audience. Distinguish related steps instead of collapsing them into vague claims such as “magic” or “instant”.
- Give each text channel a distinct role: progress/brand, audience-first headline, concise teaching takeaway, diagram label, and narration subtitle. Avoid duplicated badge/act text and repeated success copy.
- Introduce technical terms only when needed and explain them in audience-first language.
- Use `localT` for meaningful intra-beat events such as scanning, revealing, routing, comparison, and confirmation. Avoid unintentional multi-second static holds.
- All animation must be a pure deterministic function of timeline time; do not depend on wall-clock CSS/JavaScript animation state.
- For the UPI golden master, distinguish **scan → payment address → payee/amount confirmation and UPI PIN → payer verification/debit → NPCI routing → payee credit → success confirmation**. Do not imply that scanning alone sends money or that a QR exposes bank-account numbers.

## OmniVoice Audio & Timeline Rules
- Generate `beat_XX.wav` only through `kaggle_worker/omnivoice_worker.ipynb` or `colab_worker/omnivoice_colab.ipynb`.
- `pipeline/synthesize_audio.py` is a timeline builder, not a speech synthesizer. It must require every OmniVoice WAV and fail if audio is missing or invalid.
- Use one approved, licensed reference voice and pinned model/voice settings across beats. Record voice provenance in an audio manifest.
- Add content-aware caching: hash narration/TTS text, model, reference voice, and voice-affecting settings. Never reuse stale audio merely because a nonempty WAV exists.
- Separate display narration from `narration_tts` where pronunciation control is needed; do not contaminate on-screen copy with TTS spelling hacks.
- Target intelligible educational pacing, normally around **155–180 WPM** for technical Hinglish where appropriate, with deliberate pauses.
- Store raw speech duration separately from beat duration. Materialize intentional pre/post-roll silence in the audio stream or place audio at explicit resolved timestamps.
- Audio and visual beat boundaries must agree within one frame unless an intentional offset is explicitly represented in both streams.
- Do not use `-shortest` to conceal audio/video disagreement. Final stream durations must match the resolved timeline within one frame.
- Finish narration to approximately **−16 LUFS integrated** and **−1.5dBTP**, without clipping. Music and SFX are optional, licensed, restrained, and ducked beneath speech.

## Reliability, QA & Compliance
- Fail loudly on missing inputs, missing QA frames, invalid fonts/assets, failed `ffprobe` checks, API `429`/`5xx` errors, and stale or mismatched audio; never silently substitute timestamp zero or swallow failures.
- Verify `1080x1920`, `30fps`, H.264/AAC streams, final duration, audio/video agreement, and beat alignment.
- Generate beat-aware QA samples at start/middle/end and around transitions, labeled with beat and timestamp. Every beat must receive intentional coverage.
- Check actual post-transform DOM bounds, text overflow, node collisions, connector geometry, and rendered caption line counts, including borders and shadows.
- Maintain stress fixtures for long labels, three-node flows, maximum zoom, Hinglish text, missing frames, timing drift, and caption wrapping.
- Set explicit reviewed encoding and web-delivery settings after correctness and visual fixes; preserve clear thin lines and enable faststart.
- Keep one Kaggle dispatch path and render every changed episode exactly once. Prevent competing audio runs and first-episode-only selection.
- Clean up temporary rendered frame PNGs after muxing so disk/repository state stays tidy.
- Keep technical explanations grounded and include clear AI/synthetic media disclosures where required by platform rules.

## Documentation Tracking
- [FINDINGS.md](FINDINGS.md): evidence, root causes, recommendations, target UPI storyboard, and acceptance criteria.
- [findings_registry.csv](findings_registry.csv): sortable finding index.
- [FINDINGS_PROGRESS.md](FINDINGS_PROGRESS.md): Not started, In progress, Completed, and Failed task states.
- When implementation begins, move the relevant task to **In progress**. On merge, mark it **Completed** only after its acceptance checks pass. Record errors and mitigation under **Failed** rather than hiding unsuccessful work.
