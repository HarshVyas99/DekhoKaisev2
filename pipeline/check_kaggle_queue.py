import argparse
import json
import subprocess
import time
from pathlib import Path


def get_kernel_status(kernel_id: str) -> str:
    res = subprocess.run(
        ["kaggle", "kernels", "status", kernel_id],
        capture_output=True,
        text=True,
        check=True,
    )
    return (res.stdout or res.stderr or "").strip()


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--metadata", default="kaggle_worker/kernel-metadata.json")
    parser.add_argument("--timeout-sec", type=int, default=360)
    parser.add_argument("--interval-sec", type=int, default=30)
    args = parser.parse_args()

    meta = json.loads(Path(args.metadata).read_text(encoding="utf-8"))
    kernel_id = meta["id"]
    deadline = time.monotonic() + args.timeout_sec
    attempt = 0

    while True:
        attempt += 1
        status_out = get_kernel_status(kernel_id)
        upper = status_out.upper()
        print(f"[kaggle-queue] check #{attempt}: {status_out}")

        if "RUNNING" in upper or "COMPLETE" in upper:
            print(f"[kaggle-queue] Kernel {kernel_id} left queue; proceeding.")
            return

        if "ERROR" in upper or "CANCEL" in upper:
            raise RuntimeError(f"Kaggle kernel {kernel_id} failed/cancelled: {status_out}")

        remaining = deadline - time.monotonic()
        if remaining <= 0:
            raise RuntimeError(
                f"Kaggle kernel {kernel_id} is still QUEUED after {args.timeout_sec}s. "
                "Cancel the queued run in Kaggle UI and run colab_worker/omnivoice_colab.ipynb as fallback."
            )

        time.sleep(min(args.interval_sec, max(1, int(remaining))))


if __name__ == "__main__":
    main()
