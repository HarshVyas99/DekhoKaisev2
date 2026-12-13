import argparse
import asyncio
import json
import subprocess
from pathlib import Path
import edge_tts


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


async def build_timeline(episode_path: Path, out_timeline: Path) -> None:
    ep = json.loads(episode_path.read_text(encoding="utf-8"))
    audio_dir = episode_path.parent / "audio"
    audio_dir.mkdir(parents=True, exist_ok=True)

    text_mode = ep.get("text_mode", "hinglish")
    voice = "hi-IN-MadhurNeural" if text_mode == "hinglish" else "en-IN-PrabhatNeural"

    cursor = 0.0
    resolved_beats = []

    for idx, beat in enumerate(ep["beats"]):
        wav_path = audio_dir / f"beat_{idx:02d}.wav"
        if not wav_path.exists() or wav_path.stat().st_size == 0:
            tmp_mp3 = audio_dir / f"beat_{idx:02d}.tmp.mp3"
            try:
                comm = edge_tts.Communicate(beat["narration"], voice=voice)
                await comm.save(str(tmp_mp3))
                subprocess.run(
                    [
                        "ffmpeg", "-y", "-i", str(tmp_mp3),
                        "-ar", "24000", "-ac", "1", "-c:a", "pcm_s16le",
                        str(wav_path),
                    ],
                    check=True,
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                )
            finally:
                if tmp_mp3.exists():
                    tmp_mp3.unlink()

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
    print(f"Wrote {out_timeline} ({timeline['total_duration_sec']}s)")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--episode", required=True)
    parser.add_argument("--out", required=True)
    args = parser.parse_args()
    asyncio.run(build_timeline(Path(args.episode), Path(args.out)))


if __name__ == "__main__":
    main()