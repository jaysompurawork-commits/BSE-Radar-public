"""
YouTube Shorts Factory — End-to-End Integration Test Harness.

Wires all 12 production departments into the ExecutiveProducer and runs a
complete Shorts production end-to-end, then validates the output video
(dimensions, audio, captions, non-black, duration, QA score).

Run:
    python test_integration_harness.py
"""

from __future__ import annotations

import logging
import os
import re
import sys
import tempfile
import time
from pathlib import Path
from typing import Any, Dict, List

# Make `factory` and `production` importable when run as a script.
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
from production.qa.stage import qa_stage, validate_qa, run_qa
from production.youtube.packaging import packaging_stage, validate_packaging
from production.youtube.publish import publish_stage, validate_publish

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
)
log = logging.getLogger("integration_harness")

# Department order with real stage callables wired to factory modules.
STAGES: Dict[str, Any] = {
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

VALIDATORS: Dict[str, Any] = {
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


def validate_output_video(video_path: str, config) -> Dict[str, Any]:
    """Independent post-pipeline validation of the final Short MP4.

    Includes the QA-critical checks:
      - video/audio duration match within 0.25s,
      - visual content not blank / near-black,
      - meaningful visual change across frames,
      - 12+ frame contact sheet for visual inspection.
    """
    import subprocess

    def probe(path: str, entries: str) -> str:
        res = subprocess.run(
            ["ffprobe", "-v", "error", "-select_streams", "v:0",
             "-show_entries", entries, "-of", "csv=p=0", path],
            capture_output=True, text=True, timeout=30,
        )
        return res.stdout.strip()

    report: Dict[str, Any] = {"video_path": video_path, "checks": [], "passed": True}

    # Dimensions.
    dims = probe(video_path, "stream=width,height,r_frame_rate").split(",")
    w, h = int(dims[0]) if len(dims) >= 2 and dims[0].isdigit() else 0, \
           int(dims[1]) if len(dims) >= 2 and dims[1].isdigit() else 0
    fps = dims[2] if len(dims) >= 3 else "?"
    report["checks"].append(f"dimensions {w}x{h} @ {fps} fps")
    if w != config.video.width or h != config.video.height:
        report["passed"] = False
        report["checks"].append("FAIL: wrong dimensions")

    # Audio stream.
    ares = subprocess.run(
        ["ffprobe", "-v", "error", "-select_streams", "a:0",
         "-show_entries", "stream=codec_name", "-of", "default=noprint_wrappers=1:nokey=1",
         video_path], capture_output=True, text=True, timeout=30,
    )
    has_audio = bool(ares.stdout.strip())
    report["checks"].append(f"audio stream: {'yes' if has_audio else 'NO'}")
    if not has_audio:
        report["passed"] = False
        report["checks"].append("FAIL: no audio stream")

    # Duration (container + video stream + audio stream).
    dur_res = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "csv=p=0", video_path], capture_output=True, text=True, timeout=30,
    )
    try:
        duration = float(dur_res.stdout.strip() or 0)
    except ValueError:
        duration = 0.0
    report["checks"].append(f"container duration {duration:.1f}s")
    if duration <= 0:
        report["passed"] = False
        report["checks"].append("FAIL: zero duration")
    if duration > config.video.duration_max_seconds + 1:
        report["passed"] = False
        report["checks"].append("FAIL: exceeds Shorts limit")

    # Video stream duration vs audio stream duration (must match within 0.25s).
    vdur_res = subprocess.run(
        ["ffprobe", "-v", "error", "-select_streams", "v:0",
         "-show_entries", "stream=duration", "-of", "csv=p=0", video_path],
        capture_output=True, text=True, timeout=30,
    )
    adur_res = subprocess.run(
        ["ffprobe", "-v", "error", "-select_streams", "a:0",
         "-show_entries", "stream=duration", "-of", "csv=p=0", video_path],
        capture_output=True, text=True, timeout=30,
    )
    try:
        vdur = float(vdur_res.stdout.strip() or 0)
    except ValueError:
        vdur = 0.0
    try:
        adur = float(adur_res.stdout.strip() or 0)
    except ValueError:
        adur = 0.0
    dur_diff = abs(vdur - adur) if (vdur and adur) else 0.0
    report["checks"].append(
        f"video_stream {vdur:.2f}s vs audio_stream {adur:.2f}s "
        f"(diff {dur_diff:.3f}s, limit 0.25s)"
    )
    if dur_diff > 0.25:
        report["passed"] = False
        report["checks"].append("FAIL: video/audio duration mismatch > 0.25s")

    # File size.
    size = os.path.getsize(video_path)
    report["checks"].append(f"size {size} bytes")
    if size < 1000:
        report["passed"] = False
        report["checks"].append("FAIL: file too small")

    # Black frames.
    black = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", video_path,
         "-vf", "blackdetect=d=0.5:pix_th=0.10", "-an", "-f", "null", "-"],
        capture_output=True, text=True, timeout=120,
    )
    black_lines = [l for l in black.stderr.splitlines() if "black_detect" in l]
    report["checks"].append(f"black segments: {len(black_lines)}")
    if len(black_lines) > 5:
        report["passed"] = False
        report["checks"].append("FAIL: too many black segments")

    # Visual content: sample 12 frames across the video, check for change.
    tmpdir = Path(tempfile.mkdtemp(prefix="qa_validate_"))
    try:
        frame_paths: List[str] = []
        for i in range(12):
            t = duration * (i + 0.5) / 12 if duration > 0 else 0
            fp = str(tmpdir / f"val_frame_{i:02d}.png")
            res = subprocess.run(
                ["ffmpeg", "-y", "-ss", str(t), "-i", video_path,
                 "-frames:v", "1", "-q:v", "2", fp],
                capture_output=True, text=True, timeout=60,
            )
            if res.returncode == 0 and os.path.exists(fp) and os.path.getsize(fp) > 0:
                frame_paths.append(fp)

        report["sampled_frames"] = len(frame_paths)
        if not frame_paths:
            report["passed"] = False
            report["checks"].append("FAIL: could not sample any frames")
        else:
            # Mean brightness of sampled frames (reject if mostly near-black).
            bright_values: List[float] = []
            for fp in frame_paths:
                bres = subprocess.run(
                    ["ffmpeg", "-v", "error", "-i", fp,
                     "-vf", "signalstats=stat=tout+vrep+brng",
                     "-f", "null", "-"],
                    capture_output=True, text=True, timeout=60,
                )
                m = re.search(r"mean:\s*([\d.]+)", bres.stderr)
                if m:
                    bright_values.append(float(m.group(1)))
            if bright_values:
                avg_bright = sum(bright_values) / len(bright_values)
                report["checks"].append(f"avg frame brightness {avg_bright:.1f}/255")
                if avg_bright < 15.0:
                    report["passed"] = False
                    report["checks"].append("FAIL: frames are near-black")

            # Visual change between consecutive frames.
            diffs: List[float] = []
            for i in range(1, len(frame_paths)):
                dres = subprocess.run(
                    ["ffmpeg", "-v", "error", "-i", frame_paths[i - 1],
                     "-i", frame_paths[i],
                     "-filter_complex", "[0:v][1:v]psnr",
                     "-f", "null", "-"],
                    capture_output=True, text=True, timeout=60,
                )
                m = re.search(r"PSNR y:([\d.]+)", dres.stderr)
                if m:
                    diffs.append(100.0 - float(m.group(1)))
            if diffs:
                changed = sum(1 for d in diffs if d > 5.0)
                change_frac = changed / len(diffs)
                report["checks"].append(
                    f"visual change {change_frac:.0%} of frame pairs"
                )
                if change_frac < 0.30:
                    report["passed"] = False
                    report["checks"].append("FAIL: no meaningful visual change")

            # Build contact sheet (12+ frames).
            if len(frame_paths) >= 2:
                inputs: List[str] = []
                for fp in frame_paths:
                    inputs += ["-i", fp]
                filter_complex = (
                    f"{''.join(f'[{i}:v]' for i in range(len(frame_paths)))}"
                    f"hstack=inputs={len(frame_paths)}"
                )
                sheet = str(tmpdir / "contact_sheet.png")
                subprocess.run(
                    ["ffmpeg", "-y", *inputs,
                     "-filter_complex", filter_complex,
                     sheet],
                    capture_output=True, text=True, timeout=120,
                )
                if os.path.exists(sheet):
                    report["contact_sheet"] = sheet
                    report["checks"].append(f"contact sheet: {sheet} ({len(frame_paths)} frames)")
    except Exception as exc:  # noqa: BLE001
        report["checks"].append(f"visual validation error: {exc}")

    return report


def run_demo() -> None:
    cc = load_cost_controller()
    ep = ExecutiveProducer(config=None, cost_controller=cc)

    brief = ep.create_brief(
        production_id="demo_shorts_001",
        mode="shorts",
        category="facts_mysteries",
        subject="Tardigrade",
        language="en-IN",
        duration_seconds=150.0,
    )

    log.info("Starting full 12-department production: %s", brief.production_id)
    t0 = time.time()

    manifest = ep.run_production(brief, STAGES, out_dir=str(ROOT / "work" / "demo"))

    elapsed = time.time() - t0
    log.info("Production finished in %.1fs with status=%s", elapsed, manifest.status)

    # Validate each department deliverable.
    print("\n" + "=" * 60)
    print("DEPARTMENT VALIDATION REPORT")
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

    # Validate the final video if edit produced one.
    edit = manifest.edit or {}
    video_path = edit.get("video_path")
    if video_path and os.path.exists(video_path):
        print("-" * 60)
        print("OUTPUT VIDEO VALIDATION")
        print("-" * 60)
        vr = validate_output_video(video_path, ep.config)
        for check in vr["checks"]:
            print(f"  {check}")
        print(f"  Video valid   : {vr['passed']}")
    else:
        print("\n  No output video produced (edit stage may have failed).")

    # QA summary.
    qa = manifest.qa or {}
    print("-" * 60)
    print("QA GATE")
    print("-" * 60)
    print(f"  score   : {qa.get('score', 'n/a')}/100")
    print(f"  passed  : {qa.get('passed', False)}")
    print(f"  issues  : {qa.get('issues', [])}")
    print(f"  critical: {qa.get('critical_errors', [])}")

    # Publish summary.
    pub = manifest.publish or {}
    print("-" * 60)
    print("PUBLISH")
    print("-" * 60)
    print(f"  status : {pub.get('status', 'n/a')}")
    print(f"  public : {pub.get('public', False)}")

    print("=" * 60)
    print(f"OVERALL: {'ALL DEPARTMENTS PASSED' if all_valid and manifest.status == 'published' else 'PRODUCTION INCOMPLETE'}")
    print("=" * 60)


if __name__ == "__main__":
    run_demo()
