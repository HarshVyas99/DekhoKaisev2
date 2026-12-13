# DekhoKaise (`DekhoKaisev2`) — Setup, Run, Verification & Developer Guide

Deterministic, audio-first educational video and interactive explainer pipeline (`1080x1920`, `9:16`, `30 fps`) in **Hinglish** and **English** with Ligne Claire styling and zero open-ended multi-agent edit loops.

---

## 1. Architecture Overview

### Supported Formats
1. **`short` (`format: "short"`)**: Broad-audience 4-beat arc (`hook` → `reveal` → `mechanism` → `punchline`), ~40s total.
2. **`long` (`format: "long"`)**: Explanatory deep dive that opens with a brief deep-dive framing and walks through structured beats/acts (mechanics, edge cases, summary).
3. **`sandbox` (`sandbox/index.html`)**: Static interactive browser view (ready for Cloudflare Workers) with `English` / `Hinglish` toggles and live parameter controls.

### Audio-First Pipeline Flow
```text
episodes/<id>/episode.json (+ metadata.json, telemetry.json)
        │
        ├──► (CI / Kaggle GPU) kaggle_worker/omnivoice_worker.ipynb
        │         └── synthesizes missing episodes/<id>/audio/beat_XX.wav (24 kHz)
        │
        ▼
pipeline/synthesize_audio.py
  ├── reuses existing episodes/<id>/audio/beat_XX.wav first
  ├── falls back to edge-tts -> ffmpeg (24 kHz mono PCM .wav) if missing
  └── locks exact durations via ffprobe -> resolved_timeline.json
        │
        ▼
pipeline/render_short.py
  ├── Playwright captures 30 fps frames via window.renderAtTime(t) in base/scene.html
  ├── FFmpeg concatenates WAVs + muxes H.264/AAC -> final_short.mp4
  ├── cleans up frames/, audio_list.txt, full_narration.wav
  └── verifies streams/dimensions via ffprobe + generates qa_sheet.png
```

### Canvas & Ligne Claire Rules (`GEMINI.md`)
- **Canvas:** `1080 x 1920` (`9:16`, `30 fps`).
- **Active Safe Box:** `x: 72..910` (`838px` wide), `y: 240..1440` (`1200px` tall).
- **Colors:** Cream `#F7F3E9`, card `#FFFDF8`, charcoal ink `#1A1D24`, accents `#E85D3F` / `#1F6FEB` / `#1E8E5A`, muted `#D8D2C5`.
- **Styling:** `4.5px` hero ink strokes (`stroke-linecap: round; stroke-linejoin: round`), `6px 6px 0px #1A1D24` cel shadows, minimum `28px` font size, **max 2 `caption_lines` per beat**, no gradients or blur shadows.

---

## 2. Local Setup

### Prerequisites
- Python `3.11+`
- `ffmpeg` and `ffprobe` available in `PATH`
- Chromium dependencies for Playwright

### Install Dependencies
```bash
python -m venv .venv
# Windows PowerShell: .\.venv\Scripts\Activate.ps1
# Linux/macOS: source .venv/bin/activate

pip install -r requirements.txt
playwright install chromium --with-deps
```

### Configure API Keys (Episode Generation)
`pipeline/generate_episode.py` supports multi-key rotation and multi-provider failover across **Gemini** and **NVIDIA** (`https://integrate.api.nvidia.com/v1/chat/completions`):

| Variable | Purpose |
| :--- | :--- |
| `GEMINI_API_KEYS` | Comma-separated Gemini API keys (falls back to `GEMINI_API_KEY`) |
| `NVIDIA_API_KEYS` | Comma-separated NVIDIA API keys (falls back to `NVIDIA_API_KEY`) |

> [!NOTE]
> Google AI Studio enforces free-tier RPM/TPM/RPD limits **per Google Cloud project**, not per API key. To gain independent free-tier quotas in `GEMINI_API_KEYS`, use keys from **separate** Google Cloud projects.

---

## 3. GitHub Actions & Kaggle GPU Setup

### 1. One-Time Kaggle Model Cache (Speeds Up All Future Runs)
To avoid downloading `k2-fsa/OmniVoice` weights from Hugging Face on every Kaggle GPU run:
1. Upload and run `kaggle_worker/cache_omnivoice_model.ipynb` once on Kaggle (with internet enabled). It downloads `k2-fsa/OmniVoice` into `/kaggle/working/omnivoice_cache`.
2. In Kaggle, click **Save Version** → **Save Output as Dataset** (keep it **Private**, e.g. `<your-username>/dekhokaise-omnivoice-cache`).
3. Edit `kaggle_worker/kernel-metadata.json`:
   - Replace `YOUR_KAGGLE_USERNAME` in `"id"` and `"dataset_sources"` with your Kaggle username and dataset slug.
   - Keep `"is_private": "true"` so Kaggle run logs remain private.
4. On every subsequent run, `kaggle_worker/omnivoice_worker.ipynb` automatically detects the attached `/kaggle/input/...` cache, sets `HF_HUB_OFFLINE=1`, and loads `OmniVoice` locally in seconds. (If no cache dataset is attached, it falls back to downloading `k2-fsa/OmniVoice`.)

### 2. Configure Secrets & Public-Repo Safety
- **Public Repo Audit:** No API keys or tokens are stored in the repository. `.gitignore` excludes `.env`, `*.env`, `kaggle.json`, and `telemetry.json`.
- **Log & Artifact Protection:** `pipeline/generate_episode.py` sends Gemini keys via the `x-goog-api-key` header (not URL query strings), and `omnivoice_worker.ipynb` redacts `GH_TOKEN` from `git` error messages.
- **Workflow Safety:** Workflows only trigger on `push` and `workflow_dispatch` (do not add `pull_request_target` on a public repo).
- **GitHub Repository Secrets:**
  - `KAGGLE_USERNAME`, `KAGGLE_KEY` (used by `.github/workflows/trigger-kaggle-audio.yml`)
  - `GEMINI_API_KEY` / `GEMINI_API_KEYS` and/or `NVIDIA_API_KEY` / `NVIDIA_API_KEYS` (used by `.github/workflows/render-reel.yml`)
  - `STORAGE_GH_TOKEN`: Fine-grained PAT with **Contents: Read and write** scoped to your private output repo
  - `STORAGE_REPO`: Private output repo slug (e.g. `HarshVyas99/DekhoKaise-outputs`, initialized with at least one commit)
- **Kaggle User Secrets (in Kaggle Notebook Settings):**
  - `GH_TOKEN`: GitHub Personal Access Token with repo write permission so `omnivoice_worker.ipynb` can push `episodes/**/audio/*.wav`.
  - Optional Kaggle env vars: `DEKHOKAISE_REPO` (defaults to `HarshVyas99/DekhoKaisev2`), `OMNIVOICE_REF_WAV`, `OMNIVOICE_INSTRUCT`.

### 3. Workflows
- **`.github/workflows/trigger-kaggle-audio.yml`**: Triggers on push to `episodes/**/episode.json` (or `workflow_dispatch`), pushes `kaggle_worker/` to run GPU `OmniVoice` synthesis, and polls `kaggle kernels status` for up to 6 minutes (aborting if still `QUEUED` so you can switch to the Colab fallback).
- **`colab_worker/omnivoice_colab.ipynb`**: Manual Google Colab T4 GPU fallback when Kaggle's GPU queue is backed up. Open in Colab, add `GH_TOKEN` in Colab Secrets, and run all cells to synthesize missing `beat_XX.wav` files and push to `main`.
- **`.github/workflows/render-reel.yml`**: Triggers on push to `episodes/**/audio/*.wav` (or `workflow_dispatch` with `topic`, `episode_id`, `format`, `text_mode`), builds `resolved_timeline.json`, renders `final_short.mp4` + `qa_sheet.png`, and uploads `final_short.mp4`, `qa_sheet.png`, `metadata.json`, and `telemetry.json` to a GitHub Release tagged `<episode_id>` in `STORAGE_REPO`.

---

## 4. Running the Pipeline

### Step 1: Check Router & Model Availability (Dry Run)
```bash
python pipeline/generate_episode.py \
  --topic "How UPI QR works" \
  --episode-id ep01_upi_qr \
  --format short \
  --dry-run-router \
  --check-availability
```

### Step 2: Generate `episode.json`, `metadata.json`, and `telemetry.json`
```bash
python pipeline/generate_episode.py \
  --topic "How UPI QR works" \
  --episode-id ep01_upi_qr \
  --format short \
  --text-mode hinglish \
  --out episodes/ep01_upi_qr/episode.json
```
Optional flags:
- `--model <model_id>`: Force a specific model first in the candidate chain (e.g. `z-ai/glm5` or `gemini-flash-latest`).
- `--telemetry-out <path>`: Custom path for `telemetry.json` (defaults to sibling `telemetry.json` next to `--out`).

### Step 3: Synthesize Audio & Lock Timeline
```bash
python pipeline/synthesize_audio.py \
  --episode episodes/ep01_upi_qr/episode.json \
  --out episodes/ep01_upi_qr/resolved_timeline.json
```
- Existing non-empty `episodes/<id>/audio/beat_XX.wav` files (e.g. from Kaggle `OmniVoice`) are reused without re-synthesizing.
- Missing beats use `edge-tts` (`hi-IN-MadhurNeural` for `hinglish`, `en-IN-PrabhatNeural` for `english`) and are transcoded to 24 kHz mono PCM `.wav` via `ffmpeg`.

### Step 4: Render MP4 & QA Contact Sheet
```bash
python pipeline/render_short.py \
  --html base/scene.html \
  --timeline episodes/ep01_upi_qr/resolved_timeline.json \
  --out episodes/ep01_upi_qr/final_short.mp4 \
  --qa-out episodes/ep01_upi_qr/qa_sheet.png
```

### Optional: Preview Scene Safe Box & Sandbox
- Open `base/scene.html?debug=1` in a browser to inspect the `x: 72..910`, `y: 240..1440` safe-box overlay.
- Open `sandbox/index.html` (or deploy `sandbox/` to Cloudflare Workers) to test the interactive `English` / `Hinglish` view.

---

## 5. Verification Checklist

1. **Syntax & Spec Validation:**
   ```bash
   python -m py_compile pipeline/generate_episode.py pipeline/synthesize_audio.py pipeline/render_short.py
   ```
2. **Router & Live Model Availability:**
   Run `--dry-run-router --check-availability` and confirm at least one candidate reports `available=True` and `keys > 0`.
3. **Output Media Verification:**
   `pipeline/render_short.py` automatically runs `ffprobe` to verify both `video` (`1080x1920`) and `audio` streams exist in `final_short.mp4`.
4. **Visual QA:**
   Open `episodes/<id>/qa_sheet.png` (6-frame contact sheet at 5%, 22%, 42%, 62%, 80%, 95%) and verify no text/cards clip outside the safe box and captions are `<= 2` lines.
5. **Telemetry Check:**
   Inspect `episodes/<id>/telemetry.json` for `success: true`, `availability`, `attempts`, and `total_duration_ms`.

---

## 6. Developer Help & Troubleshooting Guide

### How the Multi-Provider Router Works (`pipeline/generate_episode.py`)
1. **Model Selection by Format:**
   - `short`: `gemini-flash-lite-latest` → `gemini-flash-latest` → `nvidia/nemotron-3.5-lightning-30b-a3b` → `nvidia/nemotron-3.5-bolt-e4b` → `z-ai/glm5` → `nvidia/nemotron-3.5-super-vl-120b-a12b`.
   - `long`: `z-ai/glm5` → `nvidia/nemotron-3.5-super-vl-120b-a12b` → `gemini-flash-latest` → `gemini-flash-lite-latest` → `nvidia/nemotron-3.5-lightning-30b-a3b` → `nvidia/nemotron-3.5-bolt-e4b`.
2. **Pre-Flight Availability Check:**
   - Queries Gemini (`v1beta/models`) and NVIDIA (`v1/models`) once per provider.
   - Models confirmed absent from the provider's model list are skipped (`reason=unavailable`).
   - If **zero** candidate models are available across all configured providers, the script fails fast instead of hanging or retrying dead endpoints.
3. **Cooldown & Error Classification:**
   - Burst `429` (`rate_limit`): `15s` per-key cooldown, rotates immediately to next key/model.
   - Daily/quota `429` (`quota_exhausted`) or `401`/`403` (`auth_error`): `3600s` per-key cooldown.
   - `500`/`502`/`503`/`504`, timeouts, connection errors (`transient_error` / `connection_error`): `5s` cooldown.
   - `404` (`model_unavailable`): breaks out of the current model immediately and moves to the next model.
4. **Strict Schema Validation:**
   - `validate_episode()` rejects payloads with missing fields, `hashtags` outside `3..6` items, `caption_lines` exceeding `2` lines, `default_duration_sec <= 0`, or invalid `host_pose`.

### Common Issues & Resolutions

| Symptom | Likely Cause | Fix |
| :--- | :--- | :--- |
| `No API keys configured` | Neither Gemini nor NVIDIA env vars are set | Export `GEMINI_API_KEYS`/`GEMINI_API_KEY` or `NVIDIA_API_KEYS`/`NVIDIA_API_KEY` |
| `No available candidate models found` | All configured models were unavailable or keys failed auth | Run `--dry-run-router --check-availability` and inspect `telemetry.json` `availability` |
| `429 RESOURCE_EXHAUSTED` on Gemini | Project free-tier RPM/RPD limit hit (or multiple keys from same GCP project) | Check [AI Studio Rate Limits](https://aistudio.google.com/rate-limit), use keys from separate projects, or rely on NVIDIA failover |
| `ffmpeg` concat fails in `render_short.py` | Corrupted or mismatched `.wav` file in `episodes/<id>/audio/` | Delete the bad `beat_XX.wav` and re-run `synthesize_audio.py` (transcodes fallback to 24 kHz mono PCM) |
| Kaggle worker fails to push WAVs | Missing `GH_TOKEN` secret or wrong repo slug | Verify `GH_TOKEN` in Kaggle Secrets has `repo` write scope and `DEKHOKAISE_REPO` matches `HarshVyas99/DekhoKaisev2` |
| `render-reel.yml` picks wrong `EP_ID` on push | Shallow git checkout (`HEAD~1` missing) | Keep `fetch-depth: 2` on `actions/checkout@v4` in `.github/workflows/render-reel.yml` |
| Cards clipped or overflowing in `final_short.mp4` | Node `x`/`y`/`w`/`h` outside `838x750` stage | `base/scene.html` clamps nodes inside the stage, but keep `x` in `100..830` and `y` in `420..920` in `episode.json` |
