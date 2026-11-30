"""
YouTube Shorts Factory — shared production schemas.

Defines the structured production data handed between pipeline stages
(departments). Every department produces/consumes these dataclasses so
department communication is structured, not unstructured repeated prompts.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


# --------------------------------------------------------------------------- #
# Production brief (produced by Executive Producer)
# --------------------------------------------------------------------------- #


@dataclass
class ProductionBrief:
    """Structured brief created for every video before production begins."""

    production_id: str
    mode: str  # shorts | longform | animated_film
    category: str
    target_audience: str
    subject: str
    language: str
    duration_seconds: float
    creative_direction: str
    script_requirements: str
    visual_direction: str
    voice_direction: str
    animation_requirements: str
    publishing_target: str
    budget_usd: float
    required_quality_score: float
    created_at: str = field(default_factory=now_iso)

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


# --------------------------------------------------------------------------- #
# Department deliverables
# --------------------------------------------------------------------------- #


@dataclass
class ResearchDeliverable:
    topic: str
    category: str
    language: str
    central_claim: str
    verified: bool
    sources: List[Dict[str, Any]]
    notes: str
    researched_at: str
    research_hash: str

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class ScriptDeliverable:
    title: str
    hook: str
    narration: str
    conclusion: str
    full_text: str
    estimated_seconds: float
    scenes: List[Dict[str, Any]]
    captions: List[Dict[str, Any]]
    voice_direction: Dict[str, Any]
    description: str
    hashtags: List[str]
    originality_notes: str

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class DirectionDeliverable:
    """Scene-by-scene production plan (storyboard) from the Film Director."""

    scenes: List[Dict[str, Any]]
    camera_plan: Dict[str, Any]
    lighting_plan: Dict[str, Any]
    transition_plan: Dict[str, Any]
    timing_manifest: List[Dict[str, Any]]

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class ArtDeliverable:
    """Visual style bible from the Art Director."""

    colour_palette: List[str]
    typography: Dict[str, Any]
    character_design: Dict[str, Any]
    background_design: Dict[str, Any]
    lighting_style: str
    animation_style: str
    consistency_notes: str

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class AnimationDeliverable:
    """Actual animation actions from the Animation Director."""

    character_rigs: List[Dict[str, Any]]
    scene_animations: List[Dict[str, Any]]
    movement_summary: str
    # Honest animation quality classification (A–F) and techniques actually used.
    missing_scenes: List[Dict[str, Any]] = field(default_factory=list)
    techniques_used: List[str] = field(default_factory=list)
    animation_classification: str = ""

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class VoiceDeliverable:
    voice_profile: str
    voice_direction: Dict[str, Any]
    audio_path: Optional[str]
    duration_seconds: float
    provider: str

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class SoundDeliverable:
    music: Optional[str]
    ambient: Optional[str]
    sfx: List[Dict[str, Any]]
    mix_levels: Dict[str, float]

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class EditDeliverable:
    """Assembled video from the Post-Production Editor."""

    video_path: str
    duration_seconds: float
    width: int
    height: int
    fps: int
    timeline: List[Dict[str, Any]]

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class QADeliverable:
    """Independent quality control result."""

    score: float
    passed: bool
    issues: List[str]
    critical_errors: List[str]
    contact_sheet: Optional[str]
    details: Dict[str, Any]

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class PackagingDeliverable:
    title: str
    description: str
    hashtags: List[str]
    tags: List[str]
    thumbnail_concept: str
    synthetic_media_disclosure: bool

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


# --------------------------------------------------------------------------- #
# Production manifest (compact persistent record)
# --------------------------------------------------------------------------- #


@dataclass
class ProductionManifest:
    """Compact persistent record for one production."""

    production_id: str
    mode: str
    category: str
    language: str
    subject: str
    brief: Dict[str, Any]
    gemini: Optional[Dict[str, Any]] = None
    direction: Optional[Dict[str, Any]] = None
    art: Optional[Dict[str, Any]] = None
    agnes: Optional[Dict[str, Any]] = None
    script: Optional[Dict[str, Any]] = None
    direction: Optional[Dict[str, Any]] = None
    art: Optional[Dict[str, Any]] = None
    animation: Optional[Dict[str, Any]] = None
    voice: Optional[Dict[str, Any]] = None
    sound: Optional[Dict[str, Any]] = None
    edit: Optional[Dict[str, Any]] = None
    qa: Optional[Dict[str, Any]] = None
    packaging: Optional[Dict[str, Any]] = None
    publish: Optional[Dict[str, Any]] = None
    created_at: str = field(default_factory=now_iso)
    updated_at: str = field(default_factory=now_iso)
    status: str = "queued"  # queued | in_progress | paused | failed | published

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

    def to_json(self) -> str:
        import json

        return json.dumps(self.to_dict(), indent=2, ensure_ascii=False)

    @classmethod
    def from_json(cls, text: str) -> "ProductionManifest":
        import json

        return cls(**json.loads(text))
