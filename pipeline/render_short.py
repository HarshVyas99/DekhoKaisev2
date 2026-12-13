import argparse
import json
import shutil
import subprocess
from pathlib import Path
from playwright.sync_api import sync_playwright


def run_ffprobe_check(mp4_path: Path) -> float:
    cmd = [
        "ffprobe", "-v", "error",
        "-show_streams", "-show_format",
        "-of", "json", str(mp4_path),
    ]
    res = subprocess.run(cmd, capture_output=True, text=True, check=True)
    info = json.loads(res.stdout)
    streams = info.get("streams", [])
    types = {s.get("codec_type") for s in streams}
    if "video" not in types or "audio" not in types:
        raise RuntimeError(f"Missing video or audio stream in {mp4_path}: {types}")
    v_stream = next(s for s in streams if s.get("codec_type") == "video")
    if int(v_stream.get("width", 0)) != 1080 or int(v_stream.get("height", 0)) != 1920:
        raise RuntimeError(f"Unexpected dimensions: {v_stream.get('width')}x{v_stream.get('height')}")
    return float(info.get("format", {}).get("duration", 0.0))


def build_qa_sheet(mp4_path: Path, total_sec: float, qa_out: Path) -> None:
    sample_dir = mp4_path.parent / "_qa_samples"
    sample_dir.mkdir(parents=True, exist_ok=True)
    fractions = [0.05, 0.22, 0.42, 0.62, 0.80, 0.92]
    try:
        for i, frac in enumerate(fractions):
            out_png = sample_dir / f"s_{i}.png"
            ts = max(0.0, min(max(0.0, total_sec - 0.25), round(total_sec * frac, 2)))
            subprocess.run(
                [
                    "ffmpeg", "-y", "-ss", str(ts), "-i", str(mp4_path),
                    "-frames:v", "1", str(out_png),
                ],
                check=True,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            if not out_png.exists():
                subprocess.run(
                    [
                        "ffmpeg", "-y", "-ss", "0", "-i", str(mp4_path),
                        "-frames:v", "1", str(out_png),
                    ],
                    check=True,
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                )
        subprocess.run(
            [
                "ffmpeg", "-y",
                "-i", str(sample_dir / "s_0.png"),
                "-i", str(sample_dir / "s_1.png"),
                "-i", str(sample_dir / "s_2.png"),
                "-i", str(sample_dir / "s_3.png"),
                "-i", str(sample_dir / "s_4.png"),
                "-i", str(sample_dir / "s_5.png"),
                "-filter_complex",
                "[0:v]scale=360:640[v0];[1:v]scale=360:640[v1];[2:v]scale=360:640[v2];"
                "[3:v]scale=360:640[v3];[4:v]scale=360:640[v4];[5:v]scale=360:640[v5];"
                "[v0][v1][v2]hstack=inputs=3[top];[v3][v4][v5]hstack=inputs=3[bot];[top][bot]vstack=inputs=2[out]",
                "-map", "[out]",
                str(qa_out),
            ],
            check=True,
        )
    finally:
        shutil.rmtree(sample_dir, ignore_errors=True)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--html", default="base/scene.html")
    parser.add_argument("--timeline", required=True)
    parser.add_argument("--out", required=True)
    parser.add_argument("--qa-out", default="")
    args = parser.parse_args()

    html_path = Path(args.html).resolve()
    timeline_path = Path(args.timeline).resolve()
    out_mp4 = Path(args.out).resolve()
    qa_out = Path(args.qa_out).resolve() if args.qa_out else (out_mp4.parent / "qa_sheet.png")
    frames_dir = timeline_path.parent / "frames"
    frames_dir.mkdir(parents=True, exist_ok=True)

    timeline = json.loads(timeline_path.read_text(encoding="utf-8"))
    fps = int(timeline.get("fps", 30))
    total_sec = float(timeline["total_duration_sec"])
    num_frames = max(1, int(total_sec * fps))

    concat_list = timeline_path.parent / "audio_list.txt"
    merged_wav = timeline_path.parent / "full_narration.wav"

    try:
        with sync_playwright() as p:
            browser = p.chromium.launch()
            page = browser.new_page(viewport={"width": 1080, "height": 1920})
            page.goto(html_path.as_uri(), wait_until="load")
            page.evaluate("(d) => window.loadTimelineData(d)", timeline)

            for f_idx in range(num_frames):
                t = round(f_idx / fps, 4)
                page.evaluate("(sec) => window.renderAtTime(sec)", t)
                page.screenshot(path=str(frames_dir / f"frame_{f_idx:05d}.png"))

            browser.close()

        wav_files = [
            Path(b["audio_file"]).resolve()
            for b in timeline["beats"]
            if b.get("audio_file") and Path(b["audio_file"]).exists()
        ]
        if not wav_files:
            raise RuntimeError("No audio WAV files found in resolved timeline")

        concat_list.write_text("\n".join(f"file '{w}'" for w in wav_files), encoding="utf-8")

        subprocess.run(
            [
                "ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(concat_list),
                "-ar", "24000", "-ac", "1", "-c:a", "pcm_s16le", str(merged_wav),
            ],
            check=True,
        )

        out_mp4.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run(
            [
                "ffmpeg", "-y",
                "-framerate", str(fps),
                "-i", str(frames_dir / "frame_%05d.png"),
                "-i", str(merged_wav),
                "-c:v", "libx264", "-pix_fmt", "yuv420p",
                "-c:a", "aac", "-shortest",
                str(out_mp4),
            ],
            check=True,
        )
    finally:
        shutil.rmtree(frames_dir, ignore_errors=True)
        if concat_list.exists():
            concat_list.unlink()
        if merged_wav.exists():
            merged_wav.unlink()

    actual_sec = run_ffprobe_check(out_mp4)
    build_qa_sheet(out_mp4, actual_sec or total_sec, qa_out)
    print(f"Verified {out_mp4} and generated {qa_out}")


if __name__ == "__main__":
    main()