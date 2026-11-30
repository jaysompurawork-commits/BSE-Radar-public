"""
YouTube Shorts Factory — Agnes AI result types (Phase 2).

Shared dataclasses for Agnes image/video generation results and usage entries.
Defined here (rather than only in client.py) so the package's public API is
stable and importable without pulling the full HTTP client.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

# Re-exported from client.py for convenience; kept as canonical definitions.


@dataclass
class ImageGenerationResult:
    """Result of an image generation call."""

    success: bool
    image_url: Optional[str] = None
    image_bytes: Optional[bytes] = None
    model: str = ""
    usd: float = 0.0
    error: Optional[str] = None
    request_id: Optional[str] = None
    raw: Optional[Dict[str, Any]] = None


@dataclass
class VideoGenerationResult:
    """Result of an async video generation call (video_id returned for polling)."""

    success: bool
    video_id: Optional[str] = None
    status: str = "pending"  # pending | processing | completed | failed
    model: str = ""
    usd: float = 0.0
    error: Optional[str] = None
    request_id: Optional[str] = None
    raw: Optional[Dict[str, Any]] = None
    video_url: Optional[str] = None  # populated once completed


@dataclass
class UsageEntry:
    """One Agnes API usage record for cost/usage logging."""

    timestamp: str
    provider: str = "agnes-ai"
    model: str = ""
    operation: str = ""  # image_generation | video_generation | video_poll
    success: bool = True
    usd: float = 0.0
    free_tier_eligible: bool = True
    error: Optional[str] = None
    notes: str = ""

    def to_dict(self) -> Dict[str, Any]:
        return {
            "timestamp": self.timestamp,
            "provider": self.provider,
            "model": self.model,
            "operation": self.operation,
            "success": self.success,
            "usd": self.usd,
            "free_tier_eligible": self.free_tier_eligible,
            "error": self.error,
            "notes": self.notes,
        }
