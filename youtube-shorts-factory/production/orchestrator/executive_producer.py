"""
YouTube Shorts Factory — Executive Producer orchestration.

Lightweight executable pipeline stage that coordinates all production
departments in dependency order. Not an autonomous agent — a deterministic
orchestrator that runs on GitHub-hosted runners.

Pipeline order:
  gemini -> direction -> art -> agnes -> animation ->
  voice -> sound -> edit -> qa -> packaging -> publish
"""

from __future__ import annotations

import json
import logging
import os
import tempfile
import time
from dataclasses import asdict
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional

try:
    from factory.state import Job, Script, Scene
    from factory.config import load_config
except ImportError:  # standalone script context
    import os, sys
    _fdir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    if _fdir not in sys.path:
        sys.path.insert(0, _fdir)
    sys.path.insert(0, os.path.join(_fdir, "factory"))
    from state import Job, Script, Scene
    from config import load_config

from production.schemas import (
    ProductionBrief,
    ProductionManifest,
    ResearchDeliverable,
    ScriptDeliverable,
    DirectionDeliverable,
    ArtDeliverable,
    AnimationDeliverable,
    VoiceDeliverable,
    SoundDeliverable,
    EditDeliverable,
    QADeliverable,
    PackagingDeliverable,
    now_iso,
)
from shared.cost_controls import load_cost_controller, BudgetExhaustedError

from production.gemini.stage import gemini_stage, validate_gemini
from production.agnes.stage import agnes_stage, validate_agnes

log = logging.getLogger("factory.executive_producer")

# Department pipeline order (dependencies respected).
# gemini develops story+script via Gemini (creative director), then
# direction builds a storyboard, art builds a style bible, agnes produces
# image/video keyframes, voice/sound produce audio, animation plans
# Remotion compositions, then edit/qa/packaging/publish complete the Short.
DEPARTMENT_ORDER: List[str] = [
    "gemini",
    "direction",
    "art",
    "agnes",
    "voice",
    "sound",
    "animation",
    "edit",
    "qa",
    "packaging",
    "publish",
]

# Minimum quality score required to proceed to publish.
MIN_QUALITY_SCORE = 90.0


class ExecutiveProducer:
    """
    Master orchestrator. Runs departments in order, enforces gates,
    writes a production manifest after each stage, and pauses on failure.
    """

    def __init__(self, config=None, cost_controller=None) -> None:
        self.config = config or load_config()
        self.cc = cost_controller or load_cost_controller()
        self.manifest: Optional[ProductionManifest] = None

    # ------------------------------------------------------------------ #
    # Brief
    # ------------------------------------------------------------------ #
    def create_brief(
        self,
        production_id: str,
        mode: str,
        category: str,
        subject: str,
        language: str,
        duration_seconds: float,
    ) -> ProductionBrief:
        brief = ProductionBrief(
            production_id=production_id,
            mode=mode,
            category=category,
            target_audience="general YouTube Shorts audience",
            subject=subject,
            language=language,
            duration_seconds=duration_seconds,
            creative_direction=(
                "Professional animated documentary/explainer style. "
                "Rich controlled colour palette, deliberate composition, "
                "actual character movement, kinetic typography."
            ),
            script_requirements=(
                "Hook in first 2 seconds, complete narrative, proper ending, "
                f"{duration_seconds:.0f}s target, no filler, no artificial Part 2."
            ),
            visual_direction=(
                "Paper-cutout / vector 2D animation with parallax backgrounds, "
                "full-body character rigs, lip-sync, camera movement, particles."
            ),
            voice_direction=(
                "Natural, expressive neural TTS matched to genre tone; "
                "Hindi/Gujarati/English as configured."
            ),
            animation_requirements=(
                "Character rigs with head/body/arms/legs/mouth/eyelids/hair; "
                "walk cycle, breathing, blinking, lip-sync, arm swing."
            ),
            publishing_target="YouTube Shorts (vertical 1080x1920, <=180s, #Shorts)",
            budget_usd=0.0,
            required_quality_score=MIN_QUALITY_SCORE,
        )
        self.manifest = ProductionManifest(
            production_id=production_id,
            mode=mode,
            category=category,
            language=language,
            subject=subject,
            brief=brief.to_dict(),
        )
        log.info("Production brief created: %s (%s, %s)", production_id, mode, category)
        return brief

    # ------------------------------------------------------------------ #
    # Run a full production through all departments
    # ------------------------------------------------------------------ #
    def run_production(
        self,
        brief: ProductionBrief,
        stages: Dict[str, Callable],
        out_dir: str = "work",
    ) -> ProductionManifest:
        """
        Execute departments in dependency order.

        `stages` maps department name -> callable(manifest, brief, config) ->
        deliverable dict. Each callable is responsible for its own work and
        must return a dict compatible with the corresponding deliverable schema.
        """
        if self.manifest is None:
            self.manifest = ProductionManifest(
                production_id=brief.production_id,
                mode=brief.mode,
                category=brief.category,
                language=brief.language,
                subject=brief.subject,
                brief=brief.to_dict(),
            )

        out_path = Path(out_dir)
        out_path.mkdir(parents=True, exist_ok=True)

        for dept in DEPARTMENT_ORDER:
            if dept not in stages:
                log.warning("No stage registered for department: %s", dept)
                continue

            self.manifest.status = "in_progress"
            self.manifest.updated_at = __import__("datetime").datetime.now(
                __import__("datetime").timezone.utc
            ).isoformat()
            self._save_manifest(out_path)

            log.info("=== Department: %s ===", dept)
            try:
                result = stages[dept](
                    self.manifest.to_dict(), brief.to_dict(), self.config, self.cc
                )
            except BudgetExhaustedError as exc:
                self._pause(str(exc), out_path)
                return self.manifest
            except Exception as exc:  # noqa: BLE001
                log.exception("Department %s failed: %s", dept, exc)
                self._pause(f"{dept} failed: {exc}", out_path)
                return self.manifest

            # Store deliverable.
            setattr(self.manifest, dept, result)
            self.manifest.updated_at = now_iso()
            self._save_manifest(out_path)
            log.info("Department %s complete.", dept)

            # Quality gate after QA department.
            if dept == "qa":
                qa = QADeliverable(**result) if isinstance(result, dict) else None
                if qa is None or not qa.passed:
                    self._pause(
                        f"QA gate failed: score={qa.score if qa else 'unknown'}, "
                        f"issues={qa.issues if qa else []}",
                        out_path,
                    )
                    return self.manifest
                if qa.score < brief.required_quality_score:
                    self._pause(
                        f"QA score {qa.score} below required {brief.required_quality_score}",
                        out_path,
                    )
                    return self.manifest

        # All departments passed.
        self.manifest.status = "published"
        self.manifest.updated_at = now_iso()
        self._save_manifest(out_path)
        log.info("Production complete and approved: %s", brief.production_id)
        return self.manifest

    # ------------------------------------------------------------------ #
    # Helpers
    # ------------------------------------------------------------------ #
    def _pause(self, reason: str, out_path: Path) -> None:
        self.manifest.status = "paused"
        self.manifest.updated_at = now_iso()
        log.error("PRODUCTION PAUSED: %s — %s", self.manifest.production_id, reason)
        self._save_manifest(out_path)

    def _save_manifest(self, out_path: Path) -> None:
        path = out_path / f"{self.manifest.production_id}_manifest.json"
        path.write_text(self.manifest.to_json(), encoding="utf-8")


def default_stage_names() -> List[str]:
    """Return the canonical department order."""
    return list(DEPARTMENT_ORDER)
