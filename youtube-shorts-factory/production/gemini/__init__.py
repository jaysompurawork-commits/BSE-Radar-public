"""
YouTube Shorts Factory — Gemini AI integration (Phase 3).

Gemini creative director for story development, scriptwriting, and script review.
Reuses the existing GOOGLE_AI_API_KEY secret (no new key requested).
"""

from .client import GeminiClient, GeminiConfig, GeminiError, GenerateResult

try:  # pipeline stage entry point (optional wiring)
    from .stage import gemini_stage, validate_gemini  # noqa: F401
except Exception:  # pragma: no cover
    pass

__all__ = [
    "GeminiClient",
    "GeminiConfig",
    "GeminiError",
    "GenerateResult",
]
