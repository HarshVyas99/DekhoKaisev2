import argparse
import json
import os
import re
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

NVIDIA_ENDPOINT = "https://integrate.api.nvidia.com/v1/chat/completions"
NVIDIA_MODELS_ENDPOINT = "https://integrate.api.nvidia.com/v1/models"
GEMINI_MODELS_ENDPOINT = "https://generativelanguage.googleapis.com/v1beta/models"

SCHEMA = {
    "type": "OBJECT",
    "properties": {
        "episode_id": {"type": "STRING"},
        "format": {"type": "STRING", "enum": ["short", "long"]},
        "text_mode": {"type": "STRING", "enum": ["hinglish", "english"]},
        "title": {"type": "STRING"},
        "description": {"type": "STRING"},
        "hashtags": {"type": "ARRAY", "items": {"type": "STRING"}},
        "beats": {
            "type": "ARRAY",
            "items": {
                "type": "OBJECT",
                "properties": {
                    "id": {"type": "STRING"},
                    "act": {"type": "STRING"},
                    "phase": {"type": "STRING"},
                    "default_duration_sec": {"type": "NUMBER"},
                    "badge": {"type": "STRING"},
                    "headline": {"type": "STRING"},
                    "narration": {"type": "STRING"},
                    "caption_lines": {"type": "ARRAY", "items": {"type": "STRING"}},
                    "host_pose": {"type": "STRING", "enum": ["talking", "thinking", "pointing_up", "surprised"]},
                    "camera_zoom": {"type": "NUMBER"},
                    "scene": {
                        "type": "OBJECT",
                        "properties": {
                            "nodes": {
                                "type": "ARRAY",
                                "items": {
                                    "type": "OBJECT",
                                    "properties": {
                                        "id": {"type": "STRING"},
                                        "title": {"type": "STRING"},
                                        "detail": {"type": "STRING"},
                                        "x": {"type": "NUMBER"},
                                        "y": {"type": "NUMBER"},
                                        "w": {"type": "NUMBER"},
                                        "h": {"type": "NUMBER"},
                                        "state": {"type": "STRING", "enum": ["neutral", "active", "alert", "info", "success", "muted"]},
                                    },
                                    "required": ["id", "title", "x", "y", "w", "h", "state"],
                                },
                            },
                            "edges": {
                                "type": "ARRAY",
                                "items": {
                                    "type": "OBJECT",
                                    "properties": {
                                        "from": {"type": "STRING"},
                                        "to": {"type": "STRING"},
                                        "state": {"type": "STRING", "enum": ["highlight", "success", "muted"]},
                                    },
                                    "required": ["from", "to", "state"],
                                },
                            },
                        },
                        "required": ["nodes", "edges"],
                    },
                },
                "required": [
                    "id", "act", "phase", "default_duration_sec", "badge",
                    "headline", "narration", "caption_lines", "host_pose", "scene",
                ],
            },
        },
    },
    "required": ["episode_id", "format", "text_mode", "title", "description", "hashtags", "beats"],
}

SHORT_CANDIDATES: list[tuple[str, str]] = [
    ("gemini", "gemini-flash-lite-latest"),
    ("gemini", "gemini-flash-latest"),
    ("nvidia", "nvidia/nemotron-3.5-lightning-30b-a3b"),
    ("nvidia", "nvidia/nemotron-3.5-bolt-e4b"),
    ("nvidia", "z-ai/glm5"),
    ("nvidia", "nvidia/nemotron-3.5-super-vl-120b-a12b"),
]

LONG_CANDIDATES: list[tuple[str, str]] = [
    ("nvidia", "z-ai/glm5"),
    ("nvidia", "nvidia/nemotron-3.5-super-vl-120b-a12b"),
    ("gemini", "gemini-flash-latest"),
    ("gemini", "gemini-flash-lite-latest"),
    ("nvidia", "nvidia/nemotron-3.5-lightning-30b-a3b"),
    ("nvidia", "nvidia/nemotron-3.5-bolt-e4b"),
]

VALID_POSES = {"talking", "thinking", "pointing_up", "surprised"}


def parse_api_keys(plural_var: str, single_var: str) -> list[str]:
    raw = os.environ.get(plural_var, "").strip()
    if not raw:
        raw = os.environ.get(single_var, "").strip()
    return [k.strip() for k in raw.split(",") if k.strip()]


def build_candidates(fmt: str, model_override: str) -> list[tuple[str, str]]:
    base = list(SHORT_CANDIDATES if fmt == "short" else LONG_CANDIDATES)
    if model_override:
        provider = "gemini" if model_override.startswith("gemini") else "nvidia"
        override = (provider, model_override)
        base = [override] + [c for c in base if c != override]
    return base


def strip_code_fences(text: str) -> str:
    cleaned = text.strip()
    fence_match = re.match(r"^```(?:json)?\s*\n(.*?)\n```\s*$", cleaned, flags=re.DOTALL | re.IGNORECASE)
    if fence_match:
        return fence_match.group(1).strip()
    return cleaned


def validate_episode(data: Any) -> dict[str, Any]:
    if not isinstance(data, dict):
        raise ValueError("Episode payload must be a JSON object")

    required_top = ("episode_id", "format", "text_mode", "title", "description", "hashtags", "beats")
    for field in required_top:
        if field not in data:
            raise ValueError(f"Missing required top-level field: {field}")

    if data["format"] not in ("short", "long"):
        raise ValueError(f"Invalid format: {data['format']}")
    if data["text_mode"] not in ("hinglish", "english"):
        raise ValueError(f"Invalid text_mode: {data['text_mode']}")
    if not isinstance(data["title"], str) or not data["title"].strip():
        raise ValueError("title must be a non-empty string")
    if not isinstance(data["description"], str) or not data["description"].strip():
        raise ValueError("description must be a non-empty string")

    hashtags = data["hashtags"]
    if not isinstance(hashtags, list) or not (3 <= len(hashtags) <= 6) or any(not isinstance(h, str) or not h.strip() for h in hashtags):
        raise ValueError("hashtags must be a list of 3 to 6 non-empty strings")

    beats = data["beats"]
    if not isinstance(beats, list) or not beats:
        raise ValueError("beats must be a non-empty list")

    req_beat = (
        "id", "act", "phase", "default_duration_sec", "badge",
        "headline", "narration", "caption_lines", "host_pose", "scene",
    )
    for idx, beat in enumerate(beats):
        if not isinstance(beat, dict):
            raise ValueError(f"beat[{idx}] must be an object")
        for field in req_beat:
            if field not in beat:
                raise ValueError(f"beat[{idx}] missing required field: {field}")
        dur = beat["default_duration_sec"]
        if not isinstance(dur, (int, float)) or dur <= 0:
            raise ValueError(f"beat[{idx}].default_duration_sec must be > 0")
        captions = beat["caption_lines"]
        if not isinstance(captions, list) or not (1 <= len(captions) <= 2) or any(not isinstance(c, str) for c in captions):
            raise ValueError(f"beat[{idx}].caption_lines must contain 1 to 2 strings")
        if beat["host_pose"] not in VALID_POSES:
            raise ValueError(f"beat[{idx}].host_pose invalid: {beat['host_pose']}")
        scene = beat["scene"]
        if not isinstance(scene, dict) or not isinstance(scene.get("nodes"), list) or not isinstance(scene.get("edges"), list):
            raise ValueError(f"beat[{idx}].scene must contain 'nodes' and 'edges' lists")

    return data


def classify_error(exc: Exception) -> tuple[str, float]:
    status_code = getattr(exc, "code", None) or getattr(exc, "status_code", None)
    msg = str(exc).lower()

    if status_code == 429 or "429" in msg or "rate limit" in msg or "resource_exhausted" in msg:
        if any(tok in msg for tok in ("daily", "quota", "exhausted", "limit: 0", "billing")):
            return "quota_exhausted", 3600.0
        return "rate_limit", 15.0

    if status_code in (401, 403) or any(tok in msg for tok in ("unauthorized", "forbidden", "invalid api key", "api_key_invalid")):
        return "auth_error", 3600.0

    if status_code == 404 or "not found" in msg or "is not supported" in msg:
        return "model_unavailable", 0.0

    if status_code == 400 or "http 400" in msg or "bad request" in msg:
        return "bad_request", 0.0

    if status_code in (500, 502, 503, 504) or any(
        tok in msg for tok in ("500", "502", "503", "504", "timeout", "timed out", "connection", "temporarily unavailable")
    ):
        return "transient_error", 5.0

    if not isinstance(exc, urllib.error.HTTPError) and isinstance(exc, (urllib.error.URLError, TimeoutError, ConnectionError)):
        return "connection_error", 5.0

    return "non_retryable", 0.0


def fetch_available_models(provider: str, api_key: str) -> set[str]:
    if provider == "gemini":
        req = urllib.request.Request(
            f"{GEMINI_MODELS_ENDPOINT}?pageSize=200",
            headers={"x-goog-api-key": api_key},
            method="GET",
        )
        with urllib.request.urlopen(req, timeout=20) as resp:
            body = json.loads(resp.read().decode("utf-8"))
        return {
            m["name"].removeprefix("models/")
            for m in body.get("models", [])
            if "name" in m and "generateContent" in m.get("supportedGenerationMethods", [])
        }

    req = urllib.request.Request(
        NVIDIA_MODELS_ENDPOINT,
        headers={"Authorization": f"Bearer {api_key}"},
        method="GET",
    )
    with urllib.request.urlopen(req, timeout=20) as resp:
        body = json.loads(resp.read().decode("utf-8"))
    return {m["id"] for m in body.get("data", []) if "id" in m}


def check_provider_availability(
    candidates: list[tuple[str, str]],
    keys_by_provider: dict[str, list[str]],
    telemetry: dict[str, Any],
) -> dict[str, set[str] | None]:
    available_by_provider: dict[str, set[str] | None] = {}
    needed_providers = {p for p, _ in candidates if keys_by_provider.get(p)}

    for provider in sorted(needed_providers):
        keys = keys_by_provider[provider]
        t0 = time.monotonic()
        models_set: set[str] | None = None
        status = "warn"
        err_msg = ""

        for key_idx, api_key in enumerate(keys, start=1):
            try:
                models_set = fetch_available_models(provider, api_key)
                status = "ok"
                break
            except Exception as exc:
                reason, _ = classify_error(exc)
                err_msg = f"key=#{key_idx} ({reason}): {exc}"
                if reason == "auth_error":
                    continue
                break

        latency_ms = round((time.monotonic() - t0) * 1000, 1)
        available_by_provider[provider] = models_set
        matched = [m for p, m in candidates if p == provider and (models_set is None or m in models_set)]
        telemetry["availability"][provider] = {
            "status": status,
            "latency_ms": latency_ms,
            "total_models": len(models_set) if models_set is not None else None,
            "available_candidates": matched,
            "note": err_msg or None,
        }
        if status == "ok":
            print(f"[router] availability provider={provider} status=ok matched={len(matched)} latency_ms={latency_ms}")
        else:
            print(f"[router] availability provider={provider} status=warn note={err_msg}")

    return available_by_provider


def call_gemini(api_key: str, model: str, prompt: str) -> dict[str, Any]:
    from google import genai
    from google.genai import types

    client = genai.Client(
        api_key=api_key,
        http_options=types.HttpOptions(api_version="v1beta"),
    )
    resp = client.models.generate_content(
        model=model,
        contents=prompt,
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            response_schema=SCHEMA,
        ),
    )
    if not resp.text:
        raise ValueError(f"Empty response text from Gemini model {model}")
    return json.loads(strip_code_fences(resp.text))


def call_nvidia(api_key: str, model: str, prompt: str, fmt: str) -> dict[str, Any]:
    system_prompt = (
        "You are an educational script & scene generator for DekhoKaise. "
        "Return ONLY a valid JSON object matching this exact top-level structure: "
        "{episode_id, format, text_mode, title, description, hashtags (3-6 strings), "
        "beats: [{id, act, phase, default_duration_sec (>0), badge, headline, narration, "
        "caption_lines (1-2 short strings), host_pose (talking|thinking|pointing_up|surprised), "
        "camera_zoom, scene: {nodes: [{id, title, detail, x, y, w, h, state (neutral|active|alert|info|success|muted)}], "
        "edges: [{from, to, state (highlight|success|muted)}]}}]}."
    )
    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": prompt},
        ],
        "temperature": 0.3,
        "max_tokens": 8192 if fmt == "long" else 4096,
    }
    req = urllib.request.Request(
        NVIDIA_ENDPOINT,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            body = json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as err:
        detail = err.read().decode("utf-8", errors="replace")[:300]
        raise RuntimeError(f"NVIDIA HTTP {err.code} ({err.reason}): {detail}") from err

    choice = body["choices"][0]
    content = choice.get("message", {}).get("content")
    if not content:
        raise ValueError(f"Empty content from {model} (finish_reason={choice.get('finish_reason')})")
    return json.loads(strip_code_fences(content))


def generate_with_router(
    candidates: list[tuple[str, str]],
    keys_by_provider: dict[str, list[str]],
    available_by_provider: dict[str, set[str] | None],
    prompt: str,
    fmt: str,
    telemetry: dict[str, Any],
) -> dict[str, Any]:
    cooldowns: dict[tuple[str, int], float] = {}
    errors: list[str] = []
    usable_candidates = 0

    for provider, model in candidates:
        keys = keys_by_provider.get(provider, [])
        if not keys:
            print(f"[router] skip provider={provider} model={model} reason=no_keys")
            telemetry["attempts"].append({"provider": provider, "model": model, "key_index": None, "status": "skipped", "reason": "no_keys", "latency_ms": 0.0})
            continue

        avail_set = available_by_provider.get(provider)
        if avail_set is not None and model not in avail_set:
            print(f"[router] skip provider={provider} model={model} reason=unavailable")
            telemetry["attempts"].append({"provider": provider, "model": model, "key_index": None, "status": "skipped", "reason": "unavailable", "latency_ms": 0.0})
            continue

        usable_candidates += 1
        for key_idx, api_key in enumerate(keys, start=1):
            now = time.monotonic()
            until = cooldowns.get((provider, key_idx), 0.0)
            if now < until:
                rem = round(until - now, 1)
                print(f"[router] skip provider={provider} model={model} key=#{key_idx} reason=cooldown({rem}s)")
                telemetry["attempts"].append({"provider": provider, "model": model, "key_index": key_idx, "status": "skipped", "reason": f"cooldown({rem}s)", "latency_ms": 0.0})
                continue

            t0 = time.monotonic()
            try:
                raw = call_gemini(api_key, model, prompt) if provider == "gemini" else call_nvidia(api_key, model, prompt, fmt)
                validated = validate_episode(raw)
                latency_ms = round((time.monotonic() - t0) * 1000, 1)
                telemetry["attempts"].append({"provider": provider, "model": model, "key_index": key_idx, "status": "ok", "reason": None, "latency_ms": latency_ms})
                telemetry["selected"] = {"provider": provider, "model": model, "key_index": key_idx}
                print(f"[router] ok provider={provider} model={model} key=#{key_idx} latency_ms={latency_ms}")
                return validated
            except Exception as exc:
                latency_ms = round((time.monotonic() - t0) * 1000, 1)
                reason, delay = classify_error(exc)
                if delay > 0:
                    cooldowns[(provider, key_idx)] = time.monotonic() + delay
                err_note = f"{provider}/{model} key=#{key_idx} ({reason}): {exc}"
                errors.append(err_note)
                telemetry["attempts"].append({"provider": provider, "model": model, "key_index": key_idx, "status": "error", "reason": reason, "latency_ms": latency_ms})
                print(f"[router] rotate provider={provider} model={model} key=#{key_idx} reason={reason} latency_ms={latency_ms}")
                if reason == "model_unavailable":
                    break

    if usable_candidates == 0:
        raise RuntimeError("No available candidate models found across configured providers.")
    raise RuntimeError("All provider/model/key candidates failed:\n- " + "\n- ".join(errors))


def write_telemetry(telemetry_path: Path | None, telemetry: dict[str, Any]) -> None:
    if not telemetry_path:
        return
    telemetry_path.parent.mkdir(parents=True, exist_ok=True)
    telemetry_path.write_text(json.dumps(telemetry, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"[telemetry] wrote {telemetry_path} success={telemetry['success']} duration_ms={telemetry['total_duration_ms']}")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--topic", required=True)
    parser.add_argument("--episode-id", required=True)
    parser.add_argument("--format", choices=["short", "long"], default="short")
    parser.add_argument("--text-mode", choices=["hinglish", "english"], default="hinglish")
    parser.add_argument("--model", default="", help="Optional model override")
    parser.add_argument("--out", default="", help="Output episode.json path")
    parser.add_argument("--telemetry-out", default="", help="Optional telemetry.json path")
    parser.add_argument("--dry-run-router", action="store_true", help="Print router candidates and key counts without calling APIs")
    parser.add_argument("--check-availability", action="store_true", help="Check live model availability during dry-run")
    args = parser.parse_args()

    run_start = time.monotonic()
    telemetry: dict[str, Any] = {
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "episode_id": args.episode_id,
        "format": args.format,
        "text_mode": args.text_mode,
        "dry_run": args.dry_run_router,
        "availability": {},
        "attempts": [],
        "selected": None,
        "success": False,
        "total_duration_ms": 0.0,
        "error": None,
    }

    keys_by_provider = {
        "gemini": parse_api_keys("GEMINI_API_KEYS", "GEMINI_API_KEY"),
        "nvidia": parse_api_keys("NVIDIA_API_KEYS", "NVIDIA_API_KEY"),
    }
    candidates = build_candidates(args.format, args.model.strip())
    telemetry_path = Path(args.telemetry_out) if args.telemetry_out else (Path(args.out).parent / "telemetry.json" if args.out else None)

    try:
        if args.dry_run_router:
            print(f"[router] dry-run format={args.format} gemini_keys={len(keys_by_provider['gemini'])} nvidia_keys={len(keys_by_provider['nvidia'])}")
            avail_map: dict[str, set[str] | None] = {}
            if args.check_availability and (keys_by_provider["gemini"] or keys_by_provider["nvidia"]):
                avail_map = check_provider_availability(candidates, keys_by_provider, telemetry)
            for idx, (provider, model) in enumerate(candidates, start=1):
                avail = len(keys_by_provider[provider])
                model_ok = "unknown" if provider not in avail_map or avail_map[provider] is None else str(model in avail_map[provider])
                print(f"[router] candidate {idx}: provider={provider} model={model} keys={avail} available={model_ok}")
            telemetry["success"] = True
            return

        if not args.out:
            parser.error("--out is required unless --dry-run-router is set")

        if not keys_by_provider["gemini"] and not keys_by_provider["nvidia"]:
            raise RuntimeError(
                "No API keys configured. Set GEMINI_API_KEYS/GEMINI_API_KEY or NVIDIA_API_KEYS/NVIDIA_API_KEY."
            )

        available_by_provider = check_provider_availability(candidates, keys_by_provider, telemetry)

        style_note = (
            "Short form for a broad audience: 4 tight beats (hook, reveal, mechanism, punchline), ~40s total."
            if args.format == "short"
            else "Long form explanatory deep dive: open immediately with a brief deep-dive framing rather than a drawn-out teaser, then cover 6-8 structured beats across deep dive, core mechanics, edge cases, and summary."
        )

        prompt = (
            f"Create a DekhoKaise episode JSON in {args.text_mode} mode for topic: {args.topic}. "
            f"episode_id='{args.episode_id}', format='{args.format}', text_mode='{args.text_mode}'. "
            f"{style_note} "
            f"Keep caption_lines to at most 2 short lines per beat, node x in 100..830, y in 420..920, "
            f"and include 3 to 6 focused hashtags in 'hashtags'."
        )

        parsed = generate_with_router(candidates, keys_by_provider, available_by_provider, prompt, args.format, telemetry)
        out_path = Path(args.out)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(json.dumps(parsed, indent=2, ensure_ascii=False), encoding="utf-8")

        meta_path = out_path.parent / "metadata.json"
        meta = {
            "episode_id": parsed["episode_id"],
            "format": parsed["format"],
            "text_mode": parsed["text_mode"],
            "title": parsed["title"],
            "description": parsed["description"],
            "hashtags": parsed["hashtags"][:6],
        }
        meta_path.write_text(json.dumps(meta, indent=2, ensure_ascii=False), encoding="utf-8")
        telemetry["success"] = True
        print(f"Wrote {out_path} and {meta_path}")
    except Exception as exc:
        telemetry["error"] = str(exc)
        raise
    finally:
        telemetry["total_duration_ms"] = round((time.monotonic() - run_start) * 1000, 1)
        write_telemetry(telemetry_path, telemetry)


if __name__ == "__main__":
    main()
