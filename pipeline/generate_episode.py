import argparse
import json
import os
from pathlib import Path
from google import genai
from google.genai import types

EPISODE_SCHEMA = {
    "type": "OBJECT",
    "properties": {
        "episode_id": {"type": "STRING"},
        "title": {"type": "STRING"},
        "beats": {
            "type": "ARRAY",
            "items": {
                "type": "OBJECT",
                "properties": {
                    "id": {"type": "STRING"},
                    "phase": {"type": "STRING"},
                    "default_duration_sec": {"type": "NUMBER"},
                    "badge": {"type": "STRING"},
                    "headline": {"type": "STRING"},
                    "narration": {"type": "STRING"},
                    "caption_lines": {"type": "ARRAY", "items": {"type": "STRING"}},
                    "host_pose": {"type": "STRING", "enum": ["talking", "thinking", "pointing_up", "surprised"]},
                    "whiteboard": {
                        "type": "OBJECT",
                        "properties": {
                            "nodes": {
                                "type": "ARRAY",
                                "items": {
                                    "type": "OBJECT",
                                    "properties": {
                                        "id": {"type": "STRING"},
                                        "label": {"type": "STRING"},
                                        "sublabel": {"type": "STRING"},
                                        "x": {"type": "NUMBER"},
                                        "y": {"type": "NUMBER"},
                                        "w": {"type": "NUMBER"},
                                        "h": {"type": "NUMBER"},
                                        "state": {"type": "STRING", "enum": ["neutral", "active", "alert", "info", "success", "muted"]}
                                    },
                                    "required": ["id", "label", "x", "y", "w", "h", "state"]
                                }
                            },
                            "arrows": {
                                "type": "ARRAY",
                                "items": {
                                    "type": "OBJECT",
                                    "properties": {
                                        "from": {"type": "STRING"},
                                        "to": {"type": "STRING"},
                                        "state": {"type": "STRING", "enum": ["highlight", "success", "muted"]}
                                    },
                                    "required": ["from", "to", "state"]
                                }
                            }
                        },
                        "required": ["nodes", "arrows"]
                    }
                },
                "required": ["id", "phase", "default_duration_sec", "badge", "headline", "narration", "caption_lines", "host_pose", "whiteboard"]
            }
        }
    },
    "required": ["episode_id", "title", "beats"]
}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--topic", required=True)
    parser.add_argument("--episode-id", required=True)
    parser.add_argument("--out", required=True)
    args = parser.parse_args()

    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        raise RuntimeError("GEMINI_API_KEY environment variable is required")

    client = genai.Client(api_key=api_key)
    prompt = (
        f"Create a 4-beat (~45s total) Hinglish educational reel spec for DekhoKaise on: {args.topic}. "
        f"Use episode_id='{args.episode_id}', phases hook/reveal/mechanism/punchline, max 2 short caption_lines per beat, "
        f"and node x in 100..840, y in 420..920."
    )

    resp = client.models.generate_content(
        model="gemini-2.5-flash",
        contents=prompt,
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            response_schema=EPISODE_SCHEMA,
        ),
    )

    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    parsed = json.loads(resp.text)
    out_path.write_text(json.dumps(parsed, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Wrote {out_path}")


if __name__ == "__main__":
    main()