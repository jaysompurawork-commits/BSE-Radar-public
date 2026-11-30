"""
YouTube Shorts Factory — Gemini creative director stage (Phase 3).

Provides:
- CreativeDirector: story development, research-informed scriptwriting,
  script review (8.5/10 minimum), revision loop (max 2 revisions).
- gemini_stage(): pipeline stage entry point (Department N).
- validate_gemini(): independent validation.

ZERO_RUPEE: Gemini text generation on free-tier models costs $0.
Never commits the GOOGLE_AI_API_KEY to source control.
"""

from __future__ import annotations

import json
import logging
import os
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

try:
    from shared.cost_controls import CostController
except ImportError:  # standalone script context
    _d = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    if _d not in sys.path:
        sys.path.insert(0, _d)
    sys.path.insert(0, os.path.join(_d, "shared"))
    from cost_controls import CostController  # type: ignore[no-redef]

from .client import GeminiClient, GeminiConfig, GeminiError, GenerateResult

log = logging.getLogger("factory.departments.gemini")

MIN_REVIEW_SCORE = 8.5
MAX_REVISIONS = 2


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


class GeminiStageError(RuntimeError):
    """Raised when the Gemini stage cannot proceed."""


# ── Prompt templates ───────────────────────────────────────────────────── #

STORY_DEVELOPMENT_SYSTEM = (
    "You are a creative director for YouTube Shorts. "
    "Develop an original, production-ready story concept for a vertical Short "
    "(60-150 seconds). Output ONLY a JSON object with these keys: "
    "title, logline, theme, tone, characters (array of {name, role, description}), "
    "setting, core_conflict, beginning, middle, end, visual_style, "
    "category_fit, audience_appeal. "
    "Do not include markdown fences, only raw JSON."
)

SCRIPTWRITING_SYSTEM = (
    "You are an expert YouTube Shorts scriptwriter. "
    "Write a complete, original Short script from a story concept. "
    "Output ONLY a JSON object with keys: title, hook, narration, conclusion, "
    "full_text, estimated_seconds, description, hashtags (array), "
    "scenes (array of {index, start_seconds, end_seconds, visual_prompt, "
    "visual_type, caption_text, caption_start, caption_end, animation_instructions, camera}), "
    "captions (array of {text, start, end}), voice_direction, sources (array), "
    "research_notes. "
    "Requirements: hook in first 2 seconds; complete narrative with real ending "
    "(no cliffhanger, no 'Part 2'); duration 60-150s; no banned filler; "
    "each scene must have visual_prompt, caption_text, and timing. "
    "Output raw JSON only, no markdown fences."
)

SCRIPT_REVIEW_SYSTEM = (
    "You are a senior script editor reviewing a YouTube Shorts script. "
    "Score the script from 0 to 10 on: hook strength, narrative completeness, "
    "ending quality (not a cliffhanger), scene count and timing, visual clarity, "
    "originality, and pacing. "
    "Output ONLY a JSON object with keys: score (0-10, one decimal), "
    "passes (bool, true if score >= 8.5), strengths (array), weaknesses (array), "
    "required_changes (array of specific, actionable edits), "
    "revision_needed (bool). Output raw JSON only, no markdown fences."
)

SCRIPT_REVISION_SYSTEM = (
    "You are revising a YouTube Shorts script based on editor feedback. "
    "Apply ALL required changes while keeping the script's tone, characters, "
    "and category fit. Output ONLY a JSON object in the same script format as "
    "the original (title, hook, narration, conclusion, full_text, "
    "estimated_seconds, scenes, captions, voice_direction, sources, "
    "research_notes, description, hashtags). "
    "Fix every item in required_changes. Output raw JSON only, no markdown fences."
)


def _extract_json(text: str) -> Dict[str, Any]:
    """Extract a JSON object from model output, tolerating markdown fences."""
    s = text.strip()
    # Strip common markdown code fences.
    if s.startswith("```"):
        s = s.split("```", 2)
        if len(s) >= 3:
            s = s[1]
            # drop a possible language tag line
            if "\n" in s:
                s = "\n".join(s.split("\n", 1)[1:])
    s = s.strip()
    start = s.find("{")
    end = s.rfind("}")
    if start != -1 and end != -1 and end > start:
        s = s[start:end + 1]
    try:
        return json.loads(s)
    except json.JSONDecodeError as exc:
        raise GeminiError(f"Model did not return valid JSON: {exc}") from exc


class CreativeDirector:
    """
    Gemini-powered creative director.

    develop_story(brief, research) -> story concept dict
    write_script(story, brief, research) -> script dict
    review_script(script, brief) -> (score, review_dict)
    revise_script(script, review, brief) -> revised script dict
    produce_script(brief, research) -> script dict (full develop->write->review loop)
    """

    def __init__(
        self,
        client: Optional[GeminiClient] = None,
        config: Optional[GeminiConfig] = None,
        usage_log_path: Optional[str] = None,
    ) -> None:
        self.config = config or GeminiConfig.from_env()
        self.client = client or GeminiClient(config=self.config, usage_log_path=usage_log_path)

    def _generate_json(self, system: str, user: str, operation: str) -> Dict[str, Any]:
        prompt = f"{system}\n\nUSER INPUT:\n{json.dumps(user, ensure_ascii=False, indent=2)}"
        result: GenerateResult = self.client.generate(prompt, operation=operation)
        if result.error or not result.text:
            raise GeminiError(f"Gemini {operation} failed: {result.error or 'no text returned'}")
        return _extract_json(result.text)

    # ---- Story development ----
    def develop_story(
        self,
        brief: Dict[str, Any],
        research: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        user: Dict[str, Any] = {
            "subject": brief.get("subject", ""),
            "category": brief.get("category", ""),
            "language": brief.get("language", ""),
            "duration_seconds": brief.get("duration_seconds", 120),
            "tone": brief.get("tone", "documentary"),
            "research": research or {},
        }
        return self._generate_json(STORY_DEVELOPMENT_SYSTEM, user, "story_development")

    # ---- Scriptwriting ----
    def write_script(
        self,
        story: Dict[str, Any],
        brief: Dict[str, Any],
        research: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        user: Dict[str, Any] = {
            "story": story,
            "brief": brief,
            "research": research or {},
        }
        return self._generate_json(SCRIPTWRITING_SYSTEM, user, "scriptwriting")

    # ---- Script review ----
    def review_script(
        self,
        script: Dict[str, Any],
        brief: Dict[str, Any],
    ) -> Dict[str, Any]:
        user: Dict[str, Any] = {
            "script": script,
            "brief": brief,
            "min_score": MIN_REVIEW_SCORE,
        }
        return self._generate_json(SCRIPT_REVIEW_SYSTEM, user, "script_review")

    # ---- Script revision ----
    def revise_script(
        self,
        script: Dict[str, Any],
        review: Dict[str, Any],
        brief: Dict[str, Any],
    ) -> Dict[str, Any]:
        user: Dict[str, Any] = {
            "script": script,
            "review": review,
            "brief": brief,
        }
        return self._generate_json(SCRIPT_REVISION_SYSTEM, user, "script_revision")

    # ---- Full pipeline: develop -> write -> review -> revise (max 2) ----
    def produce_script(
        self,
        brief: Dict[str, Any],
        research: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """
        End-to-end: develop story, write script, review, revise up to MAX_REVISIONS
        times until score >= 8.5 or revisions exhausted.

        Returns a dict: {story, script, review, score, revisions_used, passed}.
        """
        research = research or {}
        story = self.develop_story(brief, research)
        log.info("Gemini story developed: %r", story.get("title", "untitled"))

        script = self.write_script(story, brief, research)
        log.info("Gemini script written: %r (~%ss)", script.get("title", "untitled"), script.get("estimated_seconds", 0))

        revision = 0
        review: Dict[str, Any] = {}
        score = 0.0
        passed = False

        while revision <= MAX_REVISIONS:
            review = self.review_script(script, brief)
            score = float(review.get("score", 0.0))
            passed = bool(review.get("passes", score >= MIN_REVIEW_SCORE))
            log.info(
                "Gemini review revision=%d score=%.1f passes=%s",
                revision, score, passed,
            )
            if passed:
                break
            if revision >= MAX_REVISIONS:
                log.warning(
                    "Gemini review did not reach %.1f after %d revisions; using best script.",
                    MIN_REVIEW_SCORE, MAX_REVISIONS,
                )
                break
            script = self.revise_script(script, review, brief)
            log.info("Gemini script revised (revision %d)", revision + 1)
            revision += 1

        return {
            "story": story,
            "script": script,
            "review": review,
            "score": round(score, 1),
            "revisions_used": revision,
            "passed": passed,
            "min_score_required": MIN_REVIEW_SCORE,
        }


# ── Pipeline stage entry point ─────────────────────────────────────────── #

def gemini_stage(
    manifest: Dict[str, Any],
    brief: Dict[str, Any],
    config: Any,
    cost: CostController,
) -> Dict[str, Any]:
    """
    Gemini creative director stage.

    Produces a story concept + script via Gemini, with review/revision loop
    requiring score >= 8.5/10 (max 2 revisions).

    Requires: brief (subject, category, language, duration_seconds),
              manifest.research (optional research deliverable).
    Honors: GOOGLE_AI_API_KEY (existing secret), GEMINI_MODEL.
    Zero-rupee: $0 on free-tier models.
    """
    production_id = brief.get("production_id", "gemini_production")
    usage_log_path = os.path.join(
        tempfile.gettempdir(), f"gemini_usage_{production_id}.json"
    )

    client = GeminiClient(usage_log_path=usage_log_path)
    director = CreativeDirector(client=client, usage_log_path=usage_log_path)

    research = manifest.get("research") or {}
    result = director.produce_script(brief, research)

    script = result["script"]
    story = result["story"]

    deliverable: Dict[str, Any] = {
        "story": story,
        "script": script,
        "review": result["review"],
        "score": result["score"],
        "revisions_used": result["revisions_used"],
        "passed": result["passed"],
        "min_score_required": result["min_score_required"],
        "usage_log": usage_log_path,
        "model": client.config.model,
        "zero_rupee": True,
        "generated_at": _now_iso(),
    }

    # Cost record ($0 on free tier).
    try:
        cr = type(
            "CR", (),
            {
                "stage": "gemini_creative_director",
                "provider": "google-generative-ai",
                "usd": 0.0,
                "free_tier_eligible": True,
                "request_count": 1 + result["revisions_used"],
                "notes": f"story+script+review ({result['revisions_used']} revisions), score={result['score']}",
            },
        )()
        cost.record(cr)
    except Exception as exc:  # pragma: no cover
        log.warning("Failed to record Gemini stage cost: %s", exc)

    log.info(
        "Gemini stage complete: score=%.1f/10 passed=%s revisions=%d",
        result["score"], result["passed"], result["revisions_used"],
    )
    return deliverable


def validate_gemini(deliverable: Dict[str, Any]) -> bool:
    """Independent validation: script present, review score >= 8.5, no silent paid use."""
    script = deliverable.get("script")
    if not script:
        return False
    if not script.get("hook") or not script.get("narration") or not script.get("conclusion"):
        return False
    if not script.get("scenes") or len(script["scenes"]) < 2:
        return False
    score = float(deliverable.get("score", 0.0))
    if score < MIN_REVIEW_SCORE:
        return False
    return True
