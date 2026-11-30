"""
YouTube Shorts Factory — Agnes AI integration (Phase 2).

Agnes AI client for zero-rupee image and video generation.

Host: https://apihub.agnes-ai.com
Auth: Bearer token (AGNES_API_KEY — never committed to source control).
Allowed models (zero-rupee allowlist): agnes-image-2.5-flash, agnes-video-2.5-flash.
AGNES_ALLOW_PAID=false by default — paid providers are never used silently.

Provides:
- AgnesApiClient: low-level HTTP client with auth, retry, backoff, rate limiting.
- Image generation (POST /v1/images/generations).
- Async video generation (POST /v1/videos) + polling (GET /agnesapi).
- Media download, connectivity test, model availability, usage logging.
- agnes_stage(): pipeline stage entry point (Department N).
"""

from .client import AgnesApiClient, AgnesConfig, AgnesError
from .types import (
    ImageGenerationResult,
    VideoGenerationResult,
    UsageEntry,
)

__all__ = [
    "AgnesApiClient",
    "AgnesConfig",
    "AgnesError",
    "ImageGenerationResult",
    "VideoGenerationResult",
    "UsageEntry",
    "agnes_stage",
]

try:  # pipeline stage entry point (optional dependency wiring)
    from .stage import agnes_stage, validate_agnes  # noqa: F401
    __all__ += ["agnes_stage", "validate_agnes"]
except Exception:  # pragma: no cover — stage import fails only in odd contexts
    pass
