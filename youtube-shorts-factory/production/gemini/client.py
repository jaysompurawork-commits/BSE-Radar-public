"""
YouTube Shorts Factory — Gemini AI integration (Phase 3).

Gemini creative director for story development, scriptwriting, and script review.

Host: Google Generative Language API (generativelanguage.googleapis.com/v1beta)
Auth: API key via GOOGLE_AI_API_KEY (existing repo secret — no new key requested).
ZERO_RUPEE: Gemini text generation on free-tier models costs $0.

Provides:
- GeminiClient: low-level generateContent client with retry/backoff.
- CreativeDirector: story development, scriptwriting, script review (8.5/10 min),
  revision loop (max 2 revisions).
- gemini_stage(): pipeline stage entry point.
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

log = logging.getLogger("factory.departments.gemini")

# ── Defaults ────────────────────────────────────────────────────────────── #

DEFAULT_BASE = "https://generativelanguage.googleapis.com/v1beta"
DEFAULT_MODEL = "gemini-2.5-flash"  # free-tier-capable text model

# Minimum script-review score required to proceed (spec: 8.5/10).
MIN_REVIEW_SCORE = 8.5
# Maximum number of review->revise cycles.
MAX_REVISIONS = 2

DEFAULT_MAX_RETRIES = 3
DEFAULT_BASE_BACKOFF = 2.0
DEFAULT_TIMEOUT = 120


class GeminiError(RuntimeError):
    """Raised on Gemini API errors."""


class GeminiAuthError(GeminiError):
    """Authentication failure (missing/invalid API key)."""


class GeminiRateLimitError(GeminiError):
    """Rate limit exceeded."""


# ── Configuration ───────────────────────────────────────────────────────── #


@dataclass
class GeminiConfig:
    base: str = DEFAULT_BASE
    model: str = DEFAULT_MODEL
    api_key: str = ""
    max_retries: int = DEFAULT_MAX_RETRIES
    base_backoff: float = DEFAULT_BASE_BACKOFF
    timeout: int = DEFAULT_TIMEOUT
    temperature: float = 0.7
    top_p: float = 0.95
    max_output_tokens: int = 4096

    @classmethod
    def from_env(cls) -> "GeminiConfig":
        api_key = os.environ.get("GOOGLE_AI_API_KEY", "")
        base = os.environ.get("GOOGLE_AI_BASE", DEFAULT_BASE).rstrip("/")
        model = os.environ.get("GEMINI_MODEL", DEFAULT_MODEL)
        try:
            max_retries = int(os.environ.get("GEMINI_MAX_RETRIES", str(DEFAULT_MAX_RETRIES)))
        except ValueError:
            max_retries = DEFAULT_MAX_RETRIES
        try:
            base_backoff = float(os.environ.get("GEMINI_BASE_BACKOFF", str(DEFAULT_BASE_BACKOFF)))
        except ValueError:
            base_backoff = DEFAULT_BASE_BACKOFF
        try:
            timeout = int(os.environ.get("GEMINI_TIMEOUT", str(DEFAULT_TIMEOUT)))
        except ValueError:
            timeout = DEFAULT_TIMEOUT
        try:
            temperature = float(os.environ.get("GEMINI_TEMPERATURE", "0.7"))
        except ValueError:
            temperature = 0.7
        return cls(
            base=base,
            model=model,
            api_key=api_key,
            max_retries=max_retries,
            base_backoff=base_backoff,
            timeout=timeout,
            temperature=temperature,
        )


# ── Result types ────────────────────────────────────────────────────────── #


@dataclass
class GenerateResult:
    text: str
    model: str
    usage: Dict[str, Any] = field(default_factory=dict)
    raw: Optional[Dict[str, Any]] = None
    error: Optional[str] = None


# ── Usage ledger (reused pattern) ───────────────────────────────────────── #


def _now_iso() -> str:
    from datetime import datetime, timezone

    return datetime.now(timezone.utc).isoformat()


class UsageLedger:
    def __init__(self, path: Optional[str] = None) -> None:
        self.path = path
        self.entries: List[Dict[str, Any]] = []

    def add(self, entry: Dict[str, Any]) -> None:
        self.entries.append(dict(entry))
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
                existing.append(dict(entry))
                p.write_text(json.dumps(existing, indent=2, ensure_ascii=False), encoding="utf-8")
            except OSError as exc:  # pragma: no cover
                log.warning("Failed to write Gemini usage log: %s", exc)


# ── HTTP client ─────────────────────────────────────────────────────────── #


class GeminiClient:
    """Low-level Gemini generateContent client with retry/backoff."""

    def __init__(self, config: Optional[GeminiConfig] = None, usage_log_path: Optional[str] = None) -> None:
        self.config = config or GeminiConfig.from_env()
        self._ledger = UsageLedger(usage_log_path)
        if not self.config.api_key:
            log.warning(
                "Gemini client created with no API key — set GOOGLE_AI_API_KEY. "
                "All generation calls will fail until a key is provided."
            )

    def _endpoint(self, path: str) -> str:
        return f"{self.config.base}/{path}"

    def _headers(self) -> Dict[str, str]:
        return {"Content-Type": "application/json"}

    def _record_usage(
        self,
        operation: str,
        success: bool,
        error: Optional[str] = None,
        tokens: Optional[int] = None,
        notes: str = "",
    ) -> None:
        entry = {
            "timestamp": _now_iso(),
            "provider": "google-generative-ai",
            "model": self.config.model,
            "operation": operation,
            "success": success,
            "usd": 0.0,
            "free_tier_eligible": True,
            "tokens": tokens,
            "error": error,
            "notes": notes,
        }
        self._ledger.add(entry)

    def generate(
        self,
        prompt: str,
        operation: str = "generate",
        system_instruction: Optional[str] = None,
    ) -> GenerateResult:
        """Call Gemini generateContent. Returns GenerateResult (text or error)."""
        if not self.config.api_key:
            err = "GOOGLE_AI_API_KEY not set — cannot call Gemini API."
            self._record_usage(operation, False, error=err, notes=prompt[:120])
            return GenerateResult(
                text="",
                model=self.config.model,
                error=err,
                raw={"error": err},
            )

        body: Dict[str, Any] = {
            "contents": [{"role": "user", "parts": [{"text": prompt}]}],
            "generationConfig": {
                "temperature": self.config.temperature,
                "topP": self.config.top_p,
                "maxOutputTokens": self.config.max_output_tokens,
            },
        }
        if system_instruction:
            body["systemInstruction"] = {"parts": [{"text": system_instruction}]}

        url = f"{self._endpoint(f'models/{self.config.model}:generateContent')}?key={self.config.api_key}"
        data = json.dumps(body).encode("utf-8")
        req = urllib.request.Request(url, data=data, headers=self._headers(), method="POST")

        last_error: Optional[Exception] = None
        for attempt in range(1, self.config.max_retries + 1):
            try:
                with urllib.request.urlopen(req, timeout=self.config.timeout) as resp:
                    raw = resp.read()
                    try:
                        parsed = json.loads(raw.decode("utf-8"))
                    except json.JSONDecodeError:
                        parsed = {"_raw": raw.decode("utf-8", errors="replace")}
                    break
            except urllib.error.HTTPError as exc:
                body_text = ""
                try:
                    body_text = exc.read().decode("utf-8", errors="replace")
                except Exception:
                    pass
                last_error = exc
                if exc.code in (401, 403):
                    raise GeminiAuthError(
                        f"Gemini authentication failed ({operation}, HTTP {exc.code}): {body_text[:300]}"
                    ) from exc
                if exc.code == 429:
                    if attempt < self.config.max_retries:
                        wait = self.config.base_backoff * attempt
                        log.warning("Gemini rate limited (%s), retry %d/%d after %.1fs", operation, attempt, self.config.max_retries, wait)
                        time.sleep(wait)
                        continue
                    raise GeminiRateLimitError(
                        f"Gemini rate limited ({operation}) after {self.config.max_retries} retries: {body_text[:500]}"
                    ) from exc
                if 500 <= exc.code < 600 and attempt < self.config.max_retries:
                    wait = self.config.base_backoff * attempt
                    log.warning("Gemini server error %d (%s), retry %d/%d after %.1fs", exc.code, operation, attempt, wait)
                    time.sleep(wait)
                    continue
                raise GeminiError(f"Gemini request failed ({operation}, HTTP {exc.code}): {body_text[:500]}") from exc
            except (urllib.error.URLError, TimeoutError) as exc:
                last_error = exc
                if attempt < self.config.max_retries:
                    wait = self.config.base_backoff * attempt
                    log.warning("Gemini connection error (%s), retry %d/%d after %.1fs: %s", operation, attempt, wait, exc)
                    time.sleep(wait)
                    continue
                raise GeminiError(f"Gemini connection error ({operation}) after {self.config.max_retries} retries: {exc}") from exc

        # Parse response.
        text = ""
        usage: Dict[str, Any] = {}
        candidates = parsed.get("candidates") if isinstance(parsed, dict) else None
        if isinstance(candidates, list) and candidates:
            first = candidates[0]
            parts = first.get("content", {}).get("parts", []) if isinstance(first, dict) else []
            for part in parts:
                if isinstance(part, dict) and part.get("text"):
                    text += part["text"]
            if isinstance(first, dict):
                fr = first.get("finishReason")
                if fr is not None:
                    usage["finish_reason"] = fr
        umd = parsed.get("usageMetadata") if isinstance(parsed, dict) else None
        if isinstance(umd, dict):
            usage.update(umd)

        success = bool(text.strip())
        if not success:
            err = parsed.get("error", {}).get("message", "Gemini returned no text.") if isinstance(parsed, dict) else "Gemini returned no text."
            self._record_usage(operation, False, error=err, notes=prompt[:120])
            return GenerateResult(text="", model=self.config.model, usage=usage, raw=parsed)

        self._record_usage(operation, True, tokens=usage.get("totalTokenCount"), notes=prompt[:120])
        return GenerateResult(text=text.strip(), model=self.config.model, usage=usage, raw=parsed)
