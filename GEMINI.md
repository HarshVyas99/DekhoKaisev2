# DekhoKaise v2 — Project Rulebook

- **Format:** `1080x1920` (`9:16`), `30 fps`, Ligne Claire Hinglish/Hindi educational explainers for Shorts/Reels.
- **Safe Box:** Keep all foreground UI, cards, captions, and host inside `x: 72..910` (`838px` wide) and `y: 240..1440` (`1200px` tall). Leave top `240px`, bottom `480px`, right `170px`, and left `72px` clear of foreground elements.
- **Style:** Cream paper `#F7F3E9`, card surface `#FFFDF8`, charcoal ink `#1A1D24`, `4.5px` hero ink borders, `6px 6px 0px #1A1D24` hard cel shadows, minimum `28px` font size, and at most **2 caption lines**. No gradients, blur shadows, or pixel art.
- **Single-Pass Rule:** Do not run open-ended multi-agent edit loops. Generate `episode.json` in one pass, lock audio durations into `resolved_timeline.json`, and render deterministically via `window.renderAtTime(t)`.