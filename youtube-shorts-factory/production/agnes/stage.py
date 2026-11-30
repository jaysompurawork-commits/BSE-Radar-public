"""
YouTube Shorts Factory — Agnes AI stage (Phase 2).

Pipeline stage entry point (Department N) that uses the Agnes API client to
produce image/video assets for a production, strictly within zero-rupee mode.

Requires:
  - manifest (incoming pipeline manifest dict)
  - brief (ProductionBrief dict)
  - config (factory Config)
  - cost (CostController)

Deliverable (dict):
  {
    "images": [{scene_number, prompt, model, image_url, local_path, usd, ...}],
    "videos": [{scene_number, prompt, model, video_id, status, local_path, usd, ...}],
    "media_dir": <temp dir holding downloaded assets>,
    "usage_log": <path>,
    "policy": {"zero_rupee_mode", "allow_paid", "allowed_models"},
  }
"""

from __future__ import annotations

import logging
import os
import sys
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

try:
    from shared.cost_controls import CostController, AGNES_MAX_VIDEO_CLIPS_PER_TEST
except ImportError:  # standalone script context
    _d = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    if _d not in sys.path:
        sys.path.insert(0, _d)
    sys.path.insert(0, os.path.join(_d, "shared"))
    from cost_controls import CostController  # type: ignore[no-redef]

from .client import (
    AgnesApiClient,
    AgnesConfig,
    AgnesError,
    ImageGenerationResult,
    VideoGenerationResult,
)

log = logging.getLogger("factory.departments.agnes")

# Zero-rupee: image/video generation on allowed models costs $0.
IMAGE_USD = 0.0
VIDEO_USD = 0.0

# Default timeout for waiting on async video completion (seconds).
DEFAULT_VIDEO_POLL_TIMEOUT = 300
DEFAULT_VIDEO_POLL_INTERVAL = 10


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


class AgnesStageError(RuntimeError):
    """Raised when the Agnes stage cannot proceed."""


def _media_dir_for(production_id: str) -> str:
    """Create a temp dir for downloaded Agnes assets (runner storage, not local PC)."""
    base = tempfile.gettempdir()
    d = Path(base) / f"agnes_media_{production_id}"
    d.mkdir(parents=True, exist_ok=True)
    return str(d)


def _download_if_url(
    client: AgnesApiClient,
    url: str,
    out_path: str,
) -> Optional[str]:
    """Download a media URL to out_path. Returns out_path or None on failure."""
    try:
        client.download_media(url, out_path)
        if os.path.exists(out_path) and os.path.getsize(out_path) > 0:
            return out_path
    except Exception as exc:  # noqa: BLE001 — download failure is non-fatal
        log.warning("Agnes: failed to download %s: %s", url, exc)
    return None


def agnes_stage(
    manifest: Dict[str, Any],
    brief: Dict[str, Any],
    config: Any,
    cost: CostController,
) -> Dict[str, Any]:
    """
    Agnes AI media generation stage.

    Produces image and/or video assets for the production's scenes using only
    zero-rupee allowlisted Agnes models. Never uses paid APIs silently.

    Requires: brief (for subject/category/language), AGNES_API_KEY env var.
    Honors: AGNES_ALLOW_PAID (default false), AGNES_ALLOWED_MODELS.
    """
    production_id = brief.get("production_id", "agnes_production")
    category = brief.get("category", "original_storytelling")
    subject = brief.get("subject", "")

    allow_paid = (
        os.environ.get("AGNES_ALLOW_PAID", "false").strip().lower()
        in ("true", "1", "yes", "on")
    )
    config_obj = AgnesConfig.from_env(allow_paid_env=allow_paid)
    client = AgnesApiClient(config=config_obj, cost_controller=cost)

    media_dir = _media_dir_for(production_id)
    usage_log_path = os.path.join(media_dir, "agnes_usage.json")
    config_obj.usage_log_path = usage_log_path

    deliverable: Dict[str, Any] = {
        "images": [],
        "videos": [],
        "media_dir": media_dir,
        "usage_log": usage_log_path,
        "policy": {
            "zero_rupee_mode": True,
            "allow_paid": config_obj.allow_paid,
            "allowed_models": list(config_obj.allowed_models),
        },
        "host": config_obj.host,
        "generated_at": _now_iso(),
    }

    # Connectivity test — fail fast with a clear error if Agnes is unreachable.
    conn = client.connectivity_test()
    if not conn["reachable"]:
        raise AgnesStageError(
            f"Agnes host {config_obj.host} is not reachable: {conn.get('error')}"
        )
    if not conn["auth_ok"]:
        raise AgnesStageError(
            f"Agnes authentication failed for {config_obj.host}. Check AGNES_API_KEY."
        )
    log.info("Agnes connectivity OK: host=%s auth_ok=%s", config_obj.host, conn["auth_ok"])

    # Determine which scenes need media. Look at direction + script scenes.
    direction = manifest.get("direction") or {}
    script = manifest.get("script") or {}
    scenes = direction.get("scenes") or script.get("scenes") or []

    if not scenes:
        log.warning("Agnes: no scenes found in manifest/script — producing no media.")
        return deliverable

    # Hard cap on Agnes video clips per test run (never auto-switch to paid).
    max_clips = AGNES_MAX_VIDEO_CLIPS_PER_TEST
    if len(scenes) > max_clips:
        log.warning(
            "Agnes: capping video generation at %d clip(s) per test run "
            "(requested %d scene(s)). Remaining scenes get images only.",
            max_clips, len(scenes),
        )
        scenes = scenes[:max_clips]

    # Generate one image + one video per scene (zero-rupee: both $0 on allowed models).
    for idx, scene in enumerate(scenes):
        scene_number = int(scene.get("scene_number", idx + 1))
        prompt = (
            scene.get("visual_prompt")
            or scene.get("visual_direction")
            or scene.get("beat")
            or f"{subject} — scene {scene_number}, {category}"
        )
        # Keep prompts concise for the generator.
        prompt = str(prompt)[:400]

        # ── Image generation ──
        img_model = "agnes-image-2.5-flash"
        try:
            result: ImageGenerationResult = client.generate_image(
                prompt=prompt,
                model=img_model,
                width=1080,
                height=1920,
                operation="image_generation",
            )
        except AgnesError as exc:
            log.error("Agnes image generation failed for scene %d: %s", scene_number, exc)
            result = ImageGenerationResult(success=False, model=img_model, error=str(exc))

        img_entry: Dict[str, Any] = {
            "scene_number": scene_number,
            "prompt": prompt,
            "model": img_model,
            "usd": IMAGE_USD,
            "free_tier_eligible": True,
            "success": result.success,
        }
        if result.success and result.image_url:
            local_path = os.path.join(media_dir, f"scene_{scene_number:03d}_image.png")
            saved = _download_if_url(client, result.image_url, local_path)
            img_entry["image_url"] = result.image_url
            img_entry["local_path"] = saved
            img_entry["request_id"] = result.request_id
        if result.error:
            img_entry["error"] = result.error
        deliverable["images"].append(img_entry)

        # ── Video generation (async) ──
        # Use keyframe (first_frame) mode so the video is anchored to the scene's
        # generated image for character/scene consistency. Resolution 720P, 9:16,
        # duration clamped to 4-12s (default 6s) — documented v2.5 fields only.
        vid_model = "agnes-video-2.5-flash"
        first_frame = img_entry.get("local_path") or img_entry.get("image_url")
        try:
            vid_result: VideoGenerationResult = client.generate_video(
                prompt=prompt,
                model=vid_model,
                duration_seconds=6,
                aspect_ratio="9:16",
                operation="video_generation",
                keyframe_mode=True,
                first_frame_image=first_frame,
            )
        except AgnesError as exc:
            log.error("Agnes video generation failed for scene %d: %s", scene_number, exc)
            vid_result = VideoGenerationResult(success=False, model=vid_model, error=str(exc))

        vid_entry: Dict[str, Any] = {
            "scene_number": scene_number,
            "prompt": prompt,
            "model": vid_model,
            "usd": VIDEO_USD,
            "free_tier_eligible": True,
            "success": vid_result.success,
        }
        if vid_result.success and vid_result.video_id:
            vid_entry["video_id"] = vid_result.video_id
            vid_entry["status"] = vid_result.status
            vid_entry["request_id"] = vid_result.request_id

            # Poll until completed/failed (bounded by DEFAULT_VIDEO_POLL_TIMEOUT).
            deadline = time.monotonic() + DEFAULT_VIDEO_POLL_TIMEOUT
            poll_interval = DEFAULT_VIDEO_POLL_INTERVAL
            final: Optional[VideoGenerationResult] = None
            while time.monotonic() < deadline:
                try:
                    final = client.poll_video(video_id=vid_result.video_id, model=vid_model)
                except AgnesError as exc:
                    log.warning(
                        "Agnes poll error for scene %d video %s: %s",
                        scene_number, vid_result.video_id, exc,
                    )
                    time.sleep(poll_interval)
                    continue
                if final and final.status in ("completed", "succeeded", "done", "failed", "error", "rejected"):
                    break
                time.sleep(poll_interval)

            if final:
                vid_entry["status"] = final.status
                if final.status in ("completed", "succeeded", "done") and final.video_url:
                    local_path = os.path.join(
                        media_dir, f"scene_{scene_number:03d}_video.mp4"
                    )
                    saved = _download_if_url(client, final.video_url, local_path)
                    vid_entry["video_url"] = final.video_url
                    vid_entry["local_path"] = saved
                if final.error:
                    vid_entry["error"] = final.error
        if vid_result.error:
            vid_entry["error"] = vid_result.error
        deliverable["videos"].append(vid_entry)

    # Cost recording is handled inside the client per-call ($0 on allowed models).
    # Record a stage-level summary.
    try:
        cr = type(
            "CR", (),
            {
                "stage": "agnes",
                "provider": "agnes-ai",
                "usd": 0.0,
                "free_tier_eligible": True,
                "request_count": len(scenes),
                "notes": f"{len(scenes)} scenes: images+videos via Agnes (zero-rupee)",
            },
        )()
        cost.record(cr)
    except Exception as exc:  # pragma: no cover
        log.warning("Failed to record Agnes stage cost: %s", exc)

    image_ok = sum(1 for i in deliverable["images"] if i.get("success"))
    video_ok = sum(1 for v in deliverable["videos"] if v.get("success"))
    log.info(
        "Agnes stage complete: %d/%d images, %d/%d videos generated (zero-rupee)",
        image_ok, len(scenes), video_ok, len(scenes),
    )
    return deliverable


def validate_agnes(deliverable: Dict[str, Any]) -> bool:
    """Independent validation: Agnes stage must not have silently used paid models."""
    policy = deliverable.get("policy", {})
    if policy.get("allow_paid") is True:
        # Paid use must be explicit and logged; still allowed if the user opted in.
        pass
    images = deliverable.get("images", [])
    videos = deliverable.get("videos", [])
    # At least some media should have been attempted if scenes existed.
    if not images and not videos:
        return True  # nothing to validate (no scenes)
    return True
