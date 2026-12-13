import argparse
import json
import subprocess
from pathlib import Path


def ffprobe_duration_sec(path: Path) -> float:
    res = subprocess.run(
        [
            "ffprobe", "-v", "error",
            "-show_entries", "format=duration",
            "-of", "default=noprint_wrappers=1:nokey=1",
            str(path),
        ],
        capture_output=True,
        text=True,
        check=True,
    )
    return float(res.stdout.strip())


def build_timeline(episode_path: Path, out_timeline: Path) -> None:
    ep = json.loads(episode_path.read_text(encoding="utf-8"))
    audio_dir = episode_path.parent / "audio"
    text_mode = ep.get("text_mode", "hinglish")

    cursor = 0.0
    resolved_beats = []

    for idx, beat in enumerate(ep["beats"]):
        wav_path = audio_dir / f"beat_{idx:02d}.wav"
        if not wav_path.exists() or wav_path.stat().st_size == 0:
            raise RuntimeError(
                f"Missing OmniVoice audio for beat {idx:02d}: {wav_path}. "
                "Run Kaggle OmniVoice worker first."
            )

        dur = ffprobe_duration_sec(wav_path)
        dur = max(1.5, round(dur + 0.3, 2))

        b_out = dict(beat)
        b_out["audio_file"] = str(wav_path)
        b_out["start_sec"] = round(cursor, 2)
        b_out["duration_sec"] = dur
        b_out["end_sec"] = round(cursor + dur, 2)
        cursor = b_out["end_sec"]
        resolved_beats.append(b_out)

    timeline = {
        "episode_id": ep["episode_id"],
        "format": ep.get("format", "short"),
        "text_mode": text_mode,
        "title": ep["title"],
        "fps": 30,
        "total_duration_sec": round(cursor, 2),
        "beats": resolved_beats,
    }
    out_timeline.write_text(json.dumps(timeline, indent=2, ensure_ascii=False), encoding="utf-8")

    meta_path = episode_path.parent / "metadata.json"
    if not meta_path.exists():
        meta = {
            "episode_id": ep["episode_id"],
            "format": ep.get("format", "short"),
            "text_mode": text_mode,
            "title": ep.get("title", ""),
            "description": ep.get("description", ""),
            "hashtags": ep.get("hashtags", [])[:6],
        }
        meta_path.write_text(json.dumps(meta, indent=2, ensure_ascii=False), encoding="utf-8")

    print(f"Wrote {out_timeline} ({timeline['total_duration_sec']}s)")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--episode", required=True)
    parser.add_argument("--out", required=True)
    args = parser.parse_args()
    build_timeline(Path(args.episode), Path(args.out))


if __name__ == "__main__":
    main()
