"""
YouTube Shorts Factory — Real API smoke test for Agnes AI + Gemini.

Verifies the live production pipeline end-to-end against real APIs:
  1. Gemini generateContent (story/development smoke).
  2. Agnes image generation (agnes-image-2.5-flash).
  3. Agnes video keyframe generation (agnes-video-2.5-flash, first_frame mode)
     with ffprobe inspection of the downloaded MP4.

Zero-rupee guards:
  - AGNES_ALLOW_PAID=false is enforced by the client allowlist.
  - No API keys are committed; GOOGLE_AI_API_KEY and AGNES_API_KEY must be
    set in the environment (or in GitHub Actions secrets).
  - PUBLIC_PUBLISH_ENABLED stays false; no YouTube upload happens here.

Run:
    python test_agnes_gemini_smoke.py
"""

from __future__ import annotations

import json
import logging
import os
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from production.gemini.client import GeminiClient, GeminiConfig
from production.agnes.client import AgnesApiClient, AgnesConfig

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
)
log = logging.getLogger("agnes_gemini_smoke")

FAILURES: list[str] = []


def check(name: str, cond: bool, detail: str = "") -> None:
    status = "PASS" if cond else "FAIL"
    log.info("[%s] %s%s", status, name, f" — {detail}" if detail else "")
    if not cond:
        FAILURES.append(name)


# --------------------------------------------------------------------------- #
# 1. Gemini real API smoke test
# --------------------------------------------------------------------------- #
def smoke_gemini() -> None:
    log.info("=== Smoke 1: Gemini generateContent ===")
    api_key = os.environ.get("GOOGLE_AI_API_KEY", "")
    if not api_key:
        check("gemini_configured", False, "GOOGLE_AI_API_KEY not set — skipping live call")
        return

    client = GeminiClient(config=GeminiConfig.from_env())
    result = client.generate(
        "Write a one-sentence hook for a YouTube Short about tardigrades.",
        operation="smoke_test",
    )
    check("gemini_no_error", result.error is None, result.error or "")
    check("gemini_has_text", bool(result.text.strip()), f"got: {result.text[:80]!r}")
    check("gemini_usage_recorded", bool(result.usage), str(result.usage))


# --------------------------------------------------------------------------- #
# 2. Agnes real API smoke test — image + keyframe video
# --------------------------------------------------------------------------- #
def smoke_agnes() -> None:
    log.info("=== Smoke 2: Agnes image + keyframe video ===")
    api_key = os.environ.get("AGNES_API_KEY", "")
    if not api_key:
        check("agnes_configured", False, "AGNES_API_KEY not set — skipping live call")
        return

    client = AgnesApiClient(config=AgnesConfig.from_env())

    # Image generation.
    img_result = client.generate_image(
        prompt="A cute tardigrade in a spacesuit, cartoon style, vertical composition",
        model="agnes-image-2.5-flash",
        width=1080,
        height=1920,
        operation="smoke_image",
    )
    check("agnes_image_success", img_result.success, img_result.error or "")
    check("agnes_image_url", bool(img_result.image_url), img_result.image_url or "")
    check("agnes_image_usd_zero", img_result.usd == 0.0, f"usd={img_result.usd}")

    first_frame = img_result.image_url or None

    # Video keyframe generation (first_frame mode, 720P, 9:16, 4-12s).
    vid_result = client.generate_video(
        prompt="The tardigrade floats gently in zero gravity",
        model="agnes-video-2.5-flash",
        duration_seconds=6,
        aspect_ratio="9:16",
        operation="smoke_video",
        keyframe_mode=True,
        first_frame_image=first_frame,
    )
    check("agnes_video_success", vid_result.success, vid_result.error or "")
    check("agnes_video_id", bool(vid_result.video_id), vid_result.video_id or "")
    check("agnes_video_usd_zero", vid_result.usd == 0.0, f"usd={vid_result.usd}")
    check(
        "agnes_keyframe_mode_sent",
        first_frame is not None,
        "no image URL available to use as first_frame",
    )

    # Poll to completion (bounded).
    if vid_result.video_id:
        import time

        deadline = time.monotonic() + 300
        poll_interval = 10
        final = None
        while time.monotonic() < deadline:
            try:
                final = client.poll_video(video_id=vid_result.video_id, model="agnes-video-2.5-flash")
            except Exception as exc:  # noqa: BLE001
                log.warning("Agnes poll error: %s", exc)
            if final and final.status in ("completed", "succeeded", "done", "failed", "error", "rejected"):
                break
            time.sleep(poll_interval)

        check("agnes_video_completed", final is not None and final.status in ("completed", "succeeded", "done"),
              f"status={final.status if final else 'never returned'}")

        # Download and ffprobe inspect the MP4.
        if final and final.video_url:
            tmpdir = Path(tempfile.mkdtemp(prefix="agnes_smoke_"))
            mp4_path = str(tmpdir / "smoke_video.mp4")
            try:
                client.download_media(final.video_url, mp4_path)
                check("agnes_video_downloaded", os.path.exists(mp4_path) and os.path.getsize(mp4_path) > 0,
                      mp4_path)
                if os.path.exists(mp4_path):
                    probe = subprocess.run(
                        ["ffprobe", "-v", "error", "-select_streams", "v:0",
                         "-show_entries", "stream=width,height,r_frame_rate,duration",
                         "-of", "csv=p=0", mp4_path],
                        capture_output=True, text=True, timeout=30,
                    )
                    check("agnes_video_ffprobe_ok", probe.returncode == 0, probe.stderr[:300])
                    log.info("ffprobe: %s", probe.stdout.strip())
            except Exception as exc:  # noqa: BLE001
                check("agnes_video_downloaded", False, str(exc))


def main() -> None:
    smoke_gemini()
    smoke_agnes()

    print("\n" + "=" * 60)
    print("AGNES + GEMINI SMOKE TEST RESULT")
    print("=" * 60)
    if FAILURES:
        print(f"FAILURES ({len(FAILURES)}):")
        for f in FAILURES:
            print(f"  - {f}")
        sys.exit(1)
    print("ALL SMOKE TESTS PASSED")
    print("=" * 60)


if __name__ == "__main__":
    main()
