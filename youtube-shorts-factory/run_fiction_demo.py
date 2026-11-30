"""
YouTube Shorts Factory — Private demonstration: original fictional Short.

Runs one full 12-department production for an original fiction story
(category: original_storytelling), validates every department, validates the
output video, and reports QA + publish status. Public publishing stays OFF
(PUBLIC_PUBLISH_ENABLED=false) — this is a private test upload only.
"""
from __future__ import annotations

import logging
import os
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from production.schemas import ProductionBrief
from production.orchestrator.executive_producer import ExecutiveProducer, default_stage_names
from shared.cost_controls import load_cost_controller

from production.gemini.stage import gemini_stage, validate_gemini
from production.agnes.stage import agnes_stage, validate_agnes
from production.direction.stage import direction_stage, validate_direction
from production.art.stage import art_stage, validate_art
from production.animation.stage import animation_stage, validate_animation
from production.voice.stage import voice_stage, validate_voice
from production.sound.stage import sound_stage, validate_sound
from production.editing.stage import edit_stage, validate_edit
from production.qa.stage import qa_stage, validate_qa
from production.youtube.packaging import packaging_stage, validate_packaging
from production.youtube.publish import publish_stage, validate_publish

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
)
log = logging.getLogger("fiction_demo")

STAGES = {
    "gemini": gemini_stage,
    "direction": direction_stage,
    "art": art_stage,
    "agnes": agnes_stage,
    "voice": voice_stage,
    "sound": sound_stage,
    "animation": animation_stage,
    "edit": edit_stage,
    "qa": qa_stage,
    "packaging": packaging_stage,
    "publish": publish_stage,
}

VALIDATORS = {
    "gemini": validate_gemini,
    "direction": validate_direction,
    "art": validate_art,
    "agnes": validate_agnes,
    "voice": validate_voice,
    "sound": validate_sound,
    "animation": validate_animation,
    "edit": validate_edit,
    "qa": validate_qa,
    "packaging": validate_packaging,
    "publish": validate_publish,
}

PRODUCTION_ID = "fiction_shorts_001"


def run_fiction_demo() -> None:
    cc = load_cost_controller()
    ep = ExecutiveProducer(config=None, cost_controller=cc)

    brief = ep.create_brief(
        production_id=PRODUCTION_ID,
        mode="shorts",
        category="original_storytelling",
        subject="The Clockmaker's Last Letter",
        language="en-IN",
        duration_seconds=150.0,
    )

    log.info("Starting fiction production: %s", brief.production_id)
    t0 = time.time()

    manifest = ep.run_production(brief, STAGES, out_dir=str(ROOT / "work" / "fiction_demo"))

    elapsed = time.time() - t0
    log.info("Production finished in %.1fs with status=%s", elapsed, manifest.status)

    print("\n" + "=" * 60)
    print("FICTION DEMO — DEPARTMENT VALIDATION REPORT")
    print("=" * 60)
    all_valid = True
    for dept in default_stage_names():
        deliverable = getattr(manifest, dept, None)
        validator = VALIDATORS.get(dept)
        if deliverable is None:
            print(f"  {dept:18s} : MISSING (no deliverable)")
            all_valid = False
            continue
        if validator is None:
            print(f"  {dept:18s} : present (no validator)")
            continue
        ok = validator(deliverable)
        status = "PASS" if ok else "FAIL"
        if not ok:
            all_valid = False
        print(f"  {dept:18s} : {status}")

    print("-" * 60)
    print(f"Manifest status : {manifest.status}")
    print(f"All valid       : {all_valid}")
    print(f"Elapsed         : {elapsed:.1f}s")
    print(f"Cost summary    : {cc.summary()}")

    edit = manifest.edit or {}
    video_path = edit.get("video_path")
    if video_path and os.path.exists(video_path):
        print("-" * 60)
        print("OUTPUT VIDEO VALIDATION (fiction)")
        print("-" * 60)
        # Use the same validation logic as the integration harness.
        import subprocess

        def probe(path: str, entries: str) -> str:
            res = subprocess.run(
                ["ffprobe", "-v", "error", "-select_streams", "v:0",
                 "-show_entries", entries, "-of", "csv=p=0", path],
                capture_output=True, text=True, timeout=30,
            )
            return res.stdout.strip()

        dims = probe(video_path, "stream=width,height,r_frame_rate").split(",")
        w = int(dims[0]) if len(dims) >= 2 and dims[0].isdigit() else 0
        h = int(dims[1]) if len(dims) >= 2 and dims[1].isdigit() else 0
        fps = dims[2] if len(dims) >= 3 else "?"
        print(f"  dimensions {w}x{h} @ {fps} fps")
        print(f"  video valid: {w == 1080 and h == 1920}")

        ares = subprocess.run(
            ["ffprobe", "-v", "error", "-select_streams", "a:0",
             "-show_entries", "stream=codec_name", "-of", "default=noprint_wrappers=1:nokey=1",
             video_path], capture_output=True, text=True, timeout=30,
        )
        has_audio = bool(ares.stdout.strip())
        print(f"  audio stream: {'yes' if has_audio else 'NO'}")

        dur_res = subprocess.run(
            ["ffprobe", "-v", "error", "-show_entries", "format=duration",
             "-of", "csv=p=0", video_path], capture_output=True, text=True, timeout=30,
        )
        try:
            duration = float(dur_res.stdout.strip() or 0)
        except ValueError:
            duration = 0.0
        print(f"  duration {duration:.1f}s")
        print(f"  size {os.path.getsize(video_path)} bytes")

        black = subprocess.run(
            ["ffmpeg", "-v", "error", "-i", video_path,
             "-vf", "blackdetect=d=0.5:pix_th=0.10", "-an", "-f", "null", "-"],
            capture_output=True, text=True, timeout=120,
        )
        black_lines = [l for l in black.stderr.splitlines() if "black_detect" in l]
        print(f"  black segments: {len(black_lines)}")
        print(f"  Video valid: {w == 1080 and h == 1920 and has_audio and duration > 0 and len(black_lines) <= 5}")
    else:
        print("\n  No output video produced.")

    qa = manifest.qa or {}
    print("-" * 60)
    print("QA GATE (fiction)")
    print("-" * 60)
    print(f"  score   : {qa.get('score', 'n/a')}/100")
    print(f"  passed  : {qa.get('passed', False)}")
    print(f"  issues  : {qa.get('issues', [])}")
    print(f"  critical: {qa.get('critical_errors', [])}")
    print(f"  contact_sheet: {qa.get('contact_sheet', 'n/a')}")

    pub = manifest.publish or {}
    print("-" * 60)
    print("PUBLISH (fiction)")
    print("-" * 60)
    print(f"  status : {pub.get('status', 'n/a')}")
    print(f"  public : {pub.get('public', False)}")
    print(f"  reason : {pub.get('reason', '')}")

    print("=" * 60)
    overall = all_valid and manifest.status == "published"
    print(f"OVERALL: {'FICTION DEMO PASSED' if overall else 'FICTION DEMO INCOMPLETE'}")
    print("=" * 60)


if __name__ == "__main__":
    run_fiction_demo()
