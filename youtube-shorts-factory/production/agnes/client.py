"""
YouTube Shorts Factory — Agnes AI client (Phase 2).

Low-level HTTP client for the Agnes AI image/video generation API.

Host: https://apihub.agnes-ai.com
Auth: Bearer token (AGNES_API_KEY).
Allowed models (zero-rupee allowlist): agnes-image-2.5-flash, agnes-video-2.5-flash.
AGNES_ALLOW_PAID=false — paid providers never used silently.

Endpoints:
- POST /v1/images/generations   -> image generation
- POST /v1/videos               -> async video generation (returns video_id)
- GET  /agnesapi?video_id=&model_name=   -> poll video status/result

Retry/backoff on 429/5xx with exponential backoff and jitter.
Usage logging via CostController ($0 for free-tier models).
"""

from __future__ import annotations

import json
import logging
import os
import time
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

try:
    from shared.cost_controls import UNKNOWN_COST
except ImportError:  # standalone script context
    import os, sys

    _d = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    if _d not in sys.path:
        sys.path.insert(0, _d)
    sys.path.insert(0, os.path.join(_d, "shared"))
    from cost_controls import UNKNOWN_COST  # type: ignore[no-redef]

log = logging.getLogger("factory.departments.agnes")

# ── Defaults ────────────────────────────────────────────────────────────── #

DEFAULT_HOST = "https://apihub.agnes-ai.com"

# Zero-rupee allowlist: only these models are ever used without explicit paid approval.
ALLOWED_MODELS: List[str] = [
    "agnes-image-2.5-flash",
    "agnes-video-2.5-flash",
]

# Zero-rupee: image and video generation cost $0 on the free tier models.
IMAGE_USD = 0.0
VIDEO_USD = 0.0

# Default retry policy.
DEFAULT_MAX_RETRIES = 3
DEFAULT_BASE_BACKOFF = 2.0  # seconds
DEFAULT_TIMEOUT = 120  # seconds


class AgnesError(RuntimeError):
    """Raised on Agnes API errors (connectivity, auth, rate limit, generation failure)."""


class AgnesAuthError(AgnesError):
    """Authentication failure (missing/invalid API key)."""


class AgnesRateLimitError(AgnesError):
    """Rate limit exceeded; caller should back off."""


class AgnesGenerationError(AgnesError):
    """Image or video generation failed (non-retryable after retries exhausted)."""


# ── Configuration ───────────────────────────────────────────────────────── #


@dataclass
class AgnesConfig:
    """Configuration for the Agnes AI client."""

    host: str = DEFAULT_HOST
    api_key: str = ""
    allow_paid: bool = False
    allowed_models: List[str] = field(default_factory=lambda: list(ALLOWED_MODELS))
    max_retries: int = DEFAULT_MAX_RETRIES
    base_backoff: float = DEFAULT_BASE_BACKOFF
    timeout: int = DEFAULT_TIMEOUT
    usage_log_path: Optional[str] = None

    @classmethod
    def from_env(cls, allow_paid_env: bool = False) -> "AgnesConfig":
        """Build config from environment variables.

        AGNES_API_KEY — required bearer token (never committed).
        AGNES_API_HOST — optional override (default https://apihub.agnes-ai.com).
        AGNES_ALLOW_PAID — "true"/"1"/"yes" to permit paid models (default false).
        AGNES_ALLOWED_MODELS — comma-separated model allowlist override.
        AGNES_MAX_RETRIES, AGNES_BASE_BACKOFF, AGNES_TIMEOUT seconds.
        AGNES_USAGE_LOG — optional path to append JSON usage entries.
        """
        api_key = os.environ.get("AGNES_API_KEY", "")
        host = os.environ.get("AGNES_API_HOST", DEFAULT_HOST).rstrip("/")
        allow_paid = (
            os.environ.get("AGNES_ALLOW_PAID", "false").strip().lower()
            in ("true", "1", "yes", "on")
        ) or allow_paid_env
        models_env = os.environ.get("AGNES_ALLOWED_MODELS", "")
        models = [m.strip() for m in models_env.split(",") if m.strip()] or list(ALLOWED_MODELS)
        try:
            max_retries = int(os.environ.get("AGNES_MAX_RETRIES", str(DEFAULT_MAX_RETRIES)))
        except ValueError:
            max_retries = DEFAULT_MAX_RETRIES
        try:
            base_backoff = float(os.environ.get("AGNES_BASE_BACKOFF", str(DEFAULT_BASE_BACKOFF)))
        except ValueError:
            base_backoff = DEFAULT_BASE_BACKOFF
        try:
            timeout = int(os.environ.get("AGNES_TIMEOUT", str(DEFAULT_TIMEOUT)))
        except ValueError:
            timeout = DEFAULT_TIMEOUT
        usage_log_path = os.environ.get("AGNES_USAGE_LOG") or None

        return cls(
            host=host,
            api_key=api_key,
            allow_paid=allow_paid,
            allowed_models=models,
            max_retries=max_retries,
            base_backoff=base_backoff,
            timeout=timeout,
            usage_log_path=usage_log_path,
        )


# ── Usage ledger ────────────────────────────────────────────────────────── #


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


def _now_iso() -> str:
    from datetime import datetime, timezone

    return datetime.now(timezone.utc).isoformat()


class UsageLedger:
    """Append-only usage ledger for Agnes calls."""

    def __init__(self, path: Optional[str] = None) -> None:
        self.path = path
        self.entries: List[UsageEntry] = []

    def add(self, entry: UsageEntry) -> None:
        self.entries.append(entry)
        if self.path:
            try:
                from pathlib import Path

                p = Path(self.path)
                p.parent.mkdir(parents=True, exist_ok=True)
                existing: List[Dict[str, Any]] = []
                if p.exists():
                    try:
                        existing = json.loads(p.read_text(encoding="utf-8"))
                    except (json.JSONDecodeError, OSError):
                        existing = []
                existing.append(entry.to_dict())
                p.write_text(json.dumps(existing, indent=2, ensure_ascii=False), encoding="utf-8")
            except OSError as exc:  # pragma: no cover — logging failure must not break generation
                log.warning("Failed to write Agnes usage log: %s", exc)


# ── HTTP client ─────────────────────────────────────────────────────────── #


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


class AgnesApiClient:
    """Low-level Agnes AI HTTP client with auth, retry, backoff, and usage logging."""

    def __init__(self, config: Optional[AgnesConfig] = None, cost_controller=None) -> None:
        self.config = config or AgnesConfig.from_env()
        self._ledger = UsageLedger(self.config.usage_log_path)
        self.cost = cost_controller
        if not self.config.api_key:
            log.warning(
                "Agnes client created with no API key — set AGNES_API_KEY env var. "
                "All generation calls will fail until a key is provided."
            )

    # ------------------------------------------------------------------ #
    # Helpers
    # ------------------------------------------------------------------ #
    def _headers(self, extra: Optional[Dict[str, str]] = None) -> Dict[str, str]:
        headers = {
            "Authorization": f"Bearer {self.config.api_key}",
            "Content-Type": "application/json",
            "Accept": "application/json",
        }
        if extra:
            headers.update(extra)
        return headers

    def _validate_model(self, model: str, operation: str) -> None:
        if not self.config.allow_paid and model not in self.config.allowed_models:
            raise AgnesGenerationError(
                f"Agnes {operation}: model '{model}' is not in the zero-rupee allowlist "
                f"{self.config.allowed_models}. Set AGNES_ALLOW_PAID=true to permit paid models."
            )

    def _record_usage(
        self,
        model: str,
        operation: str,
        success: bool,
        usd: float,
        error: Optional[str] = None,
        notes: str = "",
    ) -> None:
        entry = UsageEntry(
            timestamp=_now_iso(),
            provider="agnes-ai",
            model=model,
            operation=operation,
            success=success,
            usd=usd,
            free_tier_eligible=model in self.config.allowed_models,
            error=error,
            notes=notes,
        )
        self._ledger.add(entry)
        if self.cost is not None:
            try:
                from dataclasses import asdict

                cr = type(
                    "CR",
                    (),
                    {
                        "stage": "agnes",
                        "provider": "agnes-ai",
                        "usd": usd,
                        "free_tier_eligible": entry.free_tier_eligible,
                        "request_count": 1,
                        "notes": notes or operation,
                    },
                )()
                self.cost.record(cr)
            except Exception as exc:  # pragma: no cover
                log.warning("Failed to record Agnes cost: %s", exc)

    def _request(
        self,
        method: str,
        path: str,
        body: Optional[Dict[str, Any]] = None,
        query: Optional[Dict[str, Any]] = None,
        operation: str = "request",
        model: str = "",
    ) -> Dict[str, Any]:
        """Make an authenticated JSON request with retry/backoff.

        Returns the parsed JSON body as a dict. Raises AgnesError on failure.
        """
        url = f"{self.config.host}{path}"
        if query:
            url += "?" + urllib.parse.urlencode(query)

        data = None
        if body is not None:
            data = json.dumps(body).encode("utf-8")

        last_error: Optional[Exception] = None
        for attempt in range(1, self.config.max_retries + 1):
            req = urllib.request.Request(
                url, data=data, headers=self._headers(), method=method
            )
            try:
                with urllib.request.urlopen(req, timeout=self.config.timeout) as resp:
                    raw = resp.read()
                    if not raw:
                        return {}
                    try:
                        return json.loads(raw.decode("utf-8"))
                    except json.JSONDecodeError:
                        return {"_raw": raw.decode("utf-8", errors="replace")}
            except urllib.error.HTTPError as exc:
                body_text = ""
                try:
                    body_text = exc.read().decode("utf-8", errors="replace")
                except Exception:
                    pass
                last_error = AgnesError(
                    f"Agnes HTTP {exc.code} for {operation}: {body_text[:500]}"
                )

                if exc.code == 401 or exc.code == 403:
                    raise AgnesAuthError(
                        f"Agnes authentication failed for {operation} (HTTP {exc.code}): "
                        f"{body_text[:300]}"
                    ) from exc

                if exc.code == 429:
                    # Rate limit — back off and retry.
                    retry_after = self._parse_retry_after(exc, body_text)
                    wait = max(retry_after, self.config.base_backoff * attempt)
                    log.warning(
                        "Agnes rate limited (%s), retry %d/%d after %.1fs",
                        operation, attempt, self.config.max_retries, wait,
                    )
                    time.sleep(wait)
                    continue

                if 500 <= exc.code < 600 and attempt < self.config.max_retries:
                    wait = self.config.base_backoff * attempt
                    log.warning(
                        "Agnes server error %d (%s), retry %d/%d after %.1fs",
                        exc.code, operation, attempt, self.config.max_retries, wait,
                    )
                    time.sleep(wait)
                    continue

                # Non-retryable client error or retries exhausted.
                raise AgnesError(
                    f"Agnes request failed for {operation} (HTTP {exc.code}): {body_text[:500]}"
                ) from exc
            except urllib.error.URLError as exc:
                last_error = AgnesError(f"Agnes connection error for {operation}: {exc}")
                if attempt < self.config.max_retries:
                    wait = self.config.base_backoff * attempt
                    log.warning(
                        "Agnes connection error (%s), retry %d/%d after %.1fs: %s",
                        operation, attempt, self.config.max_retries, wait, exc,
                    )
                    time.sleep(wait)
                    continue
                raise AgnesError(
                    f"Agnes connection error for {operation} after {self.config.max_retries} retries: {exc}"
                ) from exc
            except TimeoutError as exc:
                last_error = AgnesError(f"Agnes timeout for {operation}: {exc}")
                if attempt < self.config.max_retries:
                    wait = self.config.base_backoff * attempt
                    log.warning(
                        "Agnes timeout (%s), retry %d/%d after %.1fs: %s",
                        operation, attempt, self.config.max_retries, wait, exc,
                    )
                    time.sleep(wait)
                    continue
                raise AgnesError(
                    f"Agnes timeout for {operation} after {self.config.max_retries} retries: {exc}"
                ) from exc

        raise last_error or AgnesError(f"Agnes request failed for {operation}")

    @staticmethod
    def _parse_retry_after(exc: urllib.error.HTTPError, body_text: str) -> float:
        """Parse Retry-After header or a retry_after field from the error body."""
        try:
            ra = exc.headers.get("Retry-After")
            if ra:
                return float(ra)
        except (ValueError, TypeError):
            pass
        try:
            data = json.loads(body_text)
            ra = data.get("retry_after") or data.get("retryAfter")
            if ra is not None:
                return float(ra)
        except (json.JSONDecodeError, ValueError, TypeError):
            pass
        return 0.0

    # ------------------------------------------------------------------ #
    # Image generation
    # ------------------------------------------------------------------ #
    def generate_image(
        self,
        prompt: str,
        model: str = "agnes-image-2.5-flash",
        width: int = 1080,
        height: int = 1920,
        operation: str = "image_generation",
    ) -> ImageGenerationResult:
        """Generate an image via POST /v1/images/generations.

        Returns ImageGenerationResult with image_url (and possibly image_bytes if the API
        returns base64 inline data). On failure returns success=False with an error.
        """
        self._validate_model(model, operation)
        if not self.config.api_key:
            self._record_usage(
                model, operation, False, UNKNOWN_COST,
                error="AGNES_API_KEY not set — eligibility unknown (not $0.00).",
                notes=prompt[:120],
            )
            return ImageGenerationResult(
                success=False,
                model=model,
                error="AGNES_API_KEY not set — cannot call Agnes API.",
            )

        payload: Dict[str, Any] = {
            "prompt": prompt,
            "model": model,
            "width": width,
            "height": height,
        }

        last_error: Optional[str] = None
        for attempt in range(1, self.config.max_retries + 1):
            try:
                resp = self._request(
                    "POST",
                    "/v1/images/generations",
                    body=payload,
                    operation=operation,
                    model=model,
                )
                break
            except AgnesRateLimitError as exc:
                last_error = str(exc)
                if attempt < self.config.max_retries:
                    time.sleep(self.config.base_backoff * attempt)
                    continue
                break
            except AgnesGenerationError as exc:
                last_error = str(exc)
                break
        else:
            resp = {}  # unreachable, but satisfies type checkers

        # Extract image URL / bytes from common response shapes.
        image_url: Optional[str] = None
        image_bytes: Optional[bytes] = None
        request_id: Optional[str] = None

        data = resp.get("data") if isinstance(resp, dict) else None
        if isinstance(data, list) and data:
            first = data[0]
            image_url = first.get("url") or first.get("image_url")
            image_b64 = first.get("b64_json") or first.get("image_b64_json")
            if image_b64:
                import base64

                try:
                    image_bytes = base64.b64decode(image_b64)
                except Exception:
                    image_bytes = None
            request_id = first.get("id") or resp.get("id")
        elif isinstance(data, dict):
            image_url = data.get("url") or data.get("image_url")
            request_id = data.get("id") or resp.get("id")
        else:
            image_url = resp.get("url") or resp.get("image_url")
            request_id = resp.get("id")

        success = bool(image_url or image_bytes)
        if not success:
            last_error = last_error or "Agnes image generation returned no image URL or data."
            self._record_usage(
                model, operation, False, 0.0, error=last_error, notes=prompt[:120]
            )
            return ImageGenerationResult(
                success=False,
                model=model,
                error=last_error,
                request_id=request_id,
                raw=resp,
            )

        self._record_usage(
            model, operation, True, IMAGE_USD, notes=prompt[:120]
        )
        return ImageGenerationResult(
            success=True,
            image_url=image_url,
            image_bytes=image_bytes,
            model=model,
            usd=IMAGE_USD,
            request_id=request_id,
            raw=resp,
        )

    # ------------------------------------------------------------------ #
    # Video generation (async)
    # ------------------------------------------------------------------ #
    def generate_video(
        self,
        prompt: str,
        model: str = "agnes-video-2.5-flash",
        duration_seconds: int = 6,
        aspect_ratio: str = "9:16",
        operation: str = "video_generation",
        # ── Keyframe / first_frame mode (documented v2.5 protocol) ────────── #
        keyframe_mode: Optional[bool] = None,
        first_frame_image: Optional[str] = None,
    ) -> VideoGenerationResult:
        """Request async video generation via POST /v1/videos.

        Implements the documented Agnes Video 2.5 protocol:

            {
              "model": "agnes-video-2.5-flash",
              "mode": "keyframe",
              "prompt": "Detailed cinematic motion description",
              "first_frame": "IMAGE_URL_OR_BASE64",
              "seconds": "6",
              "size": "720P",
              "aspect_ratio": "9:16",
              "n": 1
            }

        When ``first_frame_image`` is provided along with ``keyframe_mode=True``,
        the video is generated from the image reference (character/scene
        consistency). Resolution is 720P (1280x720) at 9:16, duration 6s.

        Returns VideoGenerationResult with video_id for polling. The video is
        not ready yet — call poll_video() until status is completed/failed.
        """
        self._validate_model(model, operation)
        if not self.config.api_key:
            self._record_usage(
                model, operation, False, UNKNOWN_COST,
                error="AGNES_API_KEY not set — eligibility unknown (not $0.00).",
                notes=prompt[:120],
            )
            return VideoGenerationResult(
                success=False,
                model=model,
                error="AGNES_API_KEY not set — cannot call Agnes API.",
            )

        # Clamp duration to the supported window for v2.5 (documented as 6s).
        seconds = str(max(4, min(12, int(duration_seconds))))

        payload: Dict[str, Any] = {
            "model": model,
            "mode": "keyframe" if keyframe_mode else "text",
            "prompt": prompt,
            "seconds": seconds,
            "size": "720P",
            "aspect_ratio": aspect_ratio,
            "n": 1,
        }
        if first_frame_image:
            payload["first_frame"] = first_frame_image

        resp = self._request(
            "POST", "/v1/videos", body=payload, operation=operation, model=model
        )

        video_id = (
            resp.get("video_id")
            or resp.get("id")
            or (resp.get("data") or {}).get("video_id")
            if isinstance(resp.get("data"), dict)
            else None
        )
        status = resp.get("status", "pending")
        request_id = resp.get("id") or resp.get("request_id")

        success = bool(video_id)
        if not success:
            err = resp.get("error") or resp.get("message") or "Agnes video generation returned no video_id."
            self._record_usage(
                model, operation, False, 0.0, error=err, notes=prompt[:120]
            )
            return VideoGenerationResult(
                success=False,
                model=model,
                error=err,
                request_id=request_id,
                raw=resp,
            )

        self._record_usage(
            model, operation, True, VIDEO_USD, notes=prompt[:120]
        )
        return VideoGenerationResult(
            success=True,
            video_id=video_id,
            status=status,
            model=model,
            usd=VIDEO_USD,
            request_id=request_id,
            raw=resp,
        )

    def poll_video(
        self,
        video_id: str,
        model: str = "agnes-video-2.5-flash",
        operation: str = "video_poll",
    ) -> VideoGenerationResult:
        """Poll video status via GET /agnesapi?video_id=&model_name=.

        Returns VideoGenerationResult with status and, when completed, video_url.
        """
        self._validate_model(model, operation)
        if not self.config.api_key:
            self._record_usage(
                model, operation, False, UNKNOWN_COST,
                error="AGNES_API_KEY not set — eligibility unknown (not $0.00).",
                notes=f"video_id={video_id}",
            )
            return VideoGenerationResult(
                success=False,
                model=model,
                error="AGNES_API_KEY not set — cannot poll Agnes API.",
            )

        resp = self._request(
            "GET",
            "/agnesapi",
            query={"video_id": video_id, "model_name": model},
            operation=operation,
            model=model,
        )

        status = resp.get("status", "pending")
        video_url = (
            resp.get("video_url")
            or resp.get("url")
            or (resp.get("data") or {}).get("video_url")
            if isinstance(resp.get("data"), dict)
            else None
        )
        completed = status in ("completed", "succeeded", "done")
        failed = status in ("failed", "error", "rejected")

        success = completed or (not failed and status in ("pending", "processing"))
        if failed:
            err = resp.get("error") or resp.get("message") or "Agnes video generation failed."
            self._record_usage(
                model, operation, False, 0.0, error=err, notes=f"video_id={video_id}"
            )
            return VideoGenerationResult(
                success=False,
                video_id=video_id,
                status=status,
                model=model,
                error=err,
                raw=resp,
            )

        self._record_usage(
            model, operation, True, 0.0, notes=f"video_id={video_id} status={status}"
        )
        return VideoGenerationResult(
            success=True,
            video_id=video_id,
            status=status,
            model=model,
            video_url=video_url,
            raw=resp,
        )

    # ------------------------------------------------------------------ #
    # Media download
    # ------------------------------------------------------------------ #
    def download_media(self, url: str, out_path: str) -> str:
        """Download an image/video file from a URL to out_path. Returns out_path."""
        import os as _os

        _os.makedirs(_os.path.dirname(_os.path.abspath(out_path)), exist_ok=True)
        req = urllib.request.Request(url, headers=self._headers({}))
        with urllib.request.urlopen(req, timeout=self.config.timeout) as resp:
            with open(out_path, "wb") as f:
                while True:
                    chunk = resp.read(65536)
                    if not chunk:
                        break
                    f.write(chunk)
        return out_path

    # ------------------------------------------------------------------ #
    # Connectivity / model availability
    # ------------------------------------------------------------------ #
    def connectivity_test(self) -> Dict[str, Any]:
        """Test connectivity to the Agnes host (lightweight GET). Returns a status dict."""
        result: Dict[str, Any] = {
            "host": self.config.host,
            "reachable": False,
            "auth_ok": False,
            "error": None,
        }
        if not self.config.api_key:
            result["error"] = "AGNES_API_KEY not set"
            return result
        try:
            # A lightweight, idempotent probe: poll a non-existent video to confirm
            # the host responds and auth is accepted (expects 404/not-found, not 401).
            self._request(
                "GET",
                "/agnesapi",
                query={"video_id": "connectivity_probe", "model_name": "agnes-image-2.5-flash"},
                operation="connectivity_test",
                model="agnes-image-2.5-flash",
            )
            result["reachable"] = True
            result["auth_ok"] = True
        except AgnesAuthError as exc:
            result["reachable"] = True
            result["auth_ok"] = False
            result["error"] = str(exc)
        except AgnesError as exc:
            msg = str(exc)
            # A 404 for the probe video still means host+auth are fine.
            if "404" in msg or "not found" in msg.lower():
                result["reachable"] = True
                result["auth_ok"] = True
            else:
                result["error"] = msg
        return result
