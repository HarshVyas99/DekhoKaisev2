import argparse
import json
import subprocess
from pathlib import Path
from playwright.sync_api import sync_playwright


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--html", default="base/whiteboard.html")
    parser.add_argument("--timeline", required=True)
    parser.add_argument("--out", required=True)
    args = parser.parse_args()

    html_path = Path(args.html).resolve()
    timeline_path = Path(args.timeline).resolve()
    out_mp4 = Path(args.out).resolve()
    frames_dir = timeline_path.parent / "frames"
    frames_dir.mkdir(parents=True, exist_ok=True)

    timeline = json.loads(timeline_path.read_text(encoding="utf-8"))
    fps = int(timeline.get("fps", 30))
    total_sec = float(timeline["total_duration_sec"])
    num_frames = int(total_sec * fps)

    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={"width": 1080, "height": 1920})
        page.goto(html_path.as_uri(), wait_until="load")
        page.evaluate("(data) => window.loadTimelineData(data)", timeline)

        for f_idx in range(num_frames):
            t = round(f_idx / fps, 4)
            page.evaluate("(timeSec) => window.renderAtTime(timeSec)", t)
            page.screenshot(path=str(frames_dir / f"frame_{f_idx:05d}.png"))

        browser.close()

    concat_list = timeline_path.parent / "audio_list.txt"
    wav_files = [Path(b["audio_file"]).resolve() for b in timeline["beats"] if b.get("audio_file") and Path(b["audio_file"]).exists()]
    concat_list.write_text("\n".join(f"file '{w}'" for w in wav_files), encoding="utf-8")

    merged_wav = timeline_path.parent / "full_narration.wav"
    subprocess.run(
        ["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(concat_list), "-c", "copy", str(merged_wav)],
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
    print(f"Rendered {out_mp4}")


if __name__ == "__main__":
    main()