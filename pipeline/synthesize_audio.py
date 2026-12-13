import argparse
import asyncio
import json
import wave
from pathlib import Path
import edge_tts


def wav_duration_sec(path: Path) -> float:
    with wave.open(str(path), "rb") as wf:
        frames = wf.getnframes()
        rate = wf.getframerate()
        return frames / float(rate)


async def synth_beats(episode_path: Path, out_timeline: Path) -> None:
    ep = json.loads(episode_path.read_text(encoding="utf-8"))
    audio_dir = episode_path.parent / "audio"
    audio_dir.mkdir(parents=True, exist_ok=True)

    cursor = 0.0
    resolved_beats = []

    for idx, beat in enumerate(ep["beats"]):
        wav_path = audio_dir / f"beat_{idx:02d}.wav"
        communicate = edge_tts.Communicate(beat["narration"], voice="hi-IN-MadhurNeural")
        await communicate.save(str(wav_path))

        try:
            dur = wav_duration_sec(wav_path)
        except wave.Error:
            dur = float(beat.get("default_duration_sec", 6.0))

        dur = max(2.0, round(dur + 0.35, 2))
        b_copy = dict(beat)
        b_copy["audio_file"] = str(wav_path)
        b_copy["start_sec"] = round(cursor, 2)
        b_copy["duration_sec"] = dur
        b_copy["end_sec"] = round(cursor + dur, 2)
        cursor = b_copy["end_sec"]
        resolved_beats.append(b_copy)

    resolved = {
        "episode_id": ep["episode_id"],
        "title": ep["title"],
        "fps": 30,
        "total_duration_sec": round(cursor, 2),
        "beats": resolved_beats,
    }
    out_timeline.write_text(json.dumps(resolved, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Wrote {out_timeline} ({resolved['total_duration_sec']}s)")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--episode", required=True)
    parser.add_argument("--out", required=True)
    args = parser.parse_args()
    asyncio.run(synth_beats(Path(args.episode), Path(args.out)))


if __name__ == "__main__":
    main()