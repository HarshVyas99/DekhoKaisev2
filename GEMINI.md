# DekhoKaise (`dekhokaise-v2`) — Project Rulebook

## Core Architecture & Single-Pass Rule
- Build fast, deterministic educational videos and interactive explainers for `DekhoKaise` without open-ended multi-agent edit loops.
- Keep visual rendering deterministic in `base/scene.html` driven by `window.renderAtTime(t)` (in seconds) and `resolved_timeline.json`.
- Never use pixelated/retro-grid art or blocky pixel branding unless explicitly requested for a technical topic.

## Canvas & Safe Zones (`1080 x 1920`, `9:16`, `30 fps`)
- **Active Safe Box:** `x: 72..910` (`838px` wide), `y: 240..1440` (`1200px` tall).
- **Dead / UI Overlay Zones:** Top `y: 0..240px`, bottom `y: 1440..1920px`, right `x: 910..1080px`, left `x: 0..72px` must stay clear of foreground cards, captions, and host elements.

## Ligne Claire Visual & Typography Rules
- **Colors:** Cream paper `#F7F3E9`, card surface `#FFFDF8`, charcoal ink `#1A1D24`, primary accent `#E85D3F`, secondary accent `#1F6FEB`, success `#1E8E5A`, muted `#D8D2C5`.
- **Line & Shadow Discipline:** `4.5px` hero ink strokes (`stroke-linecap: round; stroke-linejoin: round`) and flat `6px 6px 0px #1A1D24` cel shadows. No gradients or Gaussian blur shadows.
- **Typography & Captions:** Minimum `28px` font size (`50–56px` headlines, `44–50px` captions, `32–38px` node labels). Never exceed **2 caption lines** per beat.

## Three Formats & Language Modes
- **Modes:** Support `hinglish` and `english` text/content modes (`text_mode`).
- **Short (`format: "short"`):** General-audience fast 4-beat arc (`hook`, `reveal`, `mechanism`, `punchline`).
- **Long (`format: "long"`):** Explanatory deep dive that opens with a brief deep-dive framing and walks through deeper mechanics, edge cases, and takeaways across structured acts/beats.
- **Sandbox (`format: "sandbox"` / `sandbox/`):** Hands-on interactive browser view for static hosting (e.g., Cloudflare Workers) with `hinglish` and `english` toggles and live parameter controls.

## Reliability, QA & Compliance
- Fail loudly on missing inputs, failed `ffprobe` checks, or API `429`/`5xx` errors; never silently swallow failures.
- Clean up temporary rendered frame PNGs after muxing so disk/repo stay tidy.
- Keep technical explanations accurate and grounded, and include clear AI/synthetic media disclosures where required by platform rules.