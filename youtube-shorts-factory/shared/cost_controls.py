"""
YouTube Shorts Factory — zero-rupee cost controls.

Enforces the ZERO_RUPEE_MODE default: never silently use paid APIs,
pause production when free quotas are exhausted, and enforce budget
limits per production stage.
"""

from __future__ import annotations

import json
import os
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


ZERO_RUPEE_MODE_DEFAULT = True

# Free-tier budget caps (USD) per production run, per provider category.
# These are soft ceilings: a stage pauses before exceeding them.
DEFAULT_BUDGET_CAPS = {
    "video_generation_usd": 0.0,
    "voice_usd": 0.0,
    "script_writing_usd": 0.0,
    "research_usd": 0.0,
    "total_per_run_usd": 0.0,
}

# Sentinel cost recorded when free-tier eligibility cannot be confirmed
# (e.g. missing API key, unknown provider). Never record $0.00 for an
# unknown — use UNKNOWN_COST so audits can distinguish "confirmed free"
# from "eligibility not verified".
UNKNOWN_COST = -1.0

# Maximum number of Agnes video clips allowed per test run (hard cap,
# enforced before any video generation). Never auto-switched to paid.
AGNES_MAX_VIDEO_CLIPS_PER_TEST = 3


class BudgetExhaustedError(RuntimeError):
    """Raised when a production stage would exceed its free-tier budget."""


@dataclass
class CostRecord:
    """One cost entry for a production stage."""

    stage: str
    provider: str
    usd: float
    free_tier_eligible: bool
    request_count: int
    timestamp: str = field(default_factory=now_iso)
    notes: str = ""

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class CostLedger:
    """Running cost ledger for zero-rupee enforcement."""

    records: List[CostRecord] = field(default_factory=list)
    total_usd: float = 0.0

    def add(self, record: CostRecord) -> None:
        self.records.append(record)
        self.total_usd += record.usd

    def to_dict(self) -> Dict[str, Any]:
        return {
            "records": [r.to_dict() for r in self.records],
            "total_usd": self.total_usd,
        }

    def save(self, path: str | Path) -> None:
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        with open(path, "w", encoding="utf-8") as fh:
            json.dump(self.to_dict(), fh, indent=2, ensure_ascii=False)


class CostController:
    """
    Enforces zero-rupee mode and budget caps.

    Usage:
        cc = CostController.load()  # or fresh
        cc.check_budget("video_generation", 0.0)  # raises if over cap
        cc.record(CostRecord(...))
    """

    def __init__(
        self,
        zero_rupee_mode: bool = True,
        budget_caps: Optional[Dict[str, float]] = None,
        ledger_path: Optional[str | Path] = None,
    ) -> None:
        self.zero_rupee_mode = zero_rupee_mode
        self.budget_caps = dict(DEFAULT_BUDGET_CAPS)
        if budget_caps:
            self.budget_caps.update(budget_caps)
        self.ledger = CostLedger()
        self.ledger_path = Path(ledger_path) if ledger_path else None
        if self.ledger_path and self.ledger_path.exists():
            self._load()

    # ------------------------------------------------------------------ #
    # Budget checks
    # ------------------------------------------------------------------ #
    def check_budget(self, stage: str, estimated_usd: float) -> None:
        """Raise BudgetExhaustedError if adding estimated_usd would exceed cap."""
        key = f"{stage}_usd"
        cap = self.budget_caps.get(key, self.budget_caps.get("total_per_run_usd", 0.0))
        current = self._stage_total(stage)
        if current + estimated_usd > cap:
            raise BudgetExhaustedError(
                f"Budget cap exceeded for stage '{stage}': "
                f"current ${current:.4f} + estimated ${estimated_usd:.4f} > cap ${cap:.4f}"
            )
        # Also enforce total cap.
        total_cap = self.budget_caps.get("total_per_run_usd", 0.0)
        if total_cap > 0 and self.ledger.total_usd + estimated_usd > total_cap:
            raise BudgetExhaustedError(
                f"Total budget cap exceeded: ${self.ledger.total_usd:.4f} + "
                f"${estimated_usd:.4f} > ${total_cap:.4f}"
            )

    def _stage_total(self, stage: str) -> float:
        key = f"{stage}_usd"
        return sum(r.usd for r in self.ledger.records if r.stage == stage)

    def record(self, record: CostRecord) -> None:
        """Record a cost and persist the ledger."""
        self.ledger.add(record)
        if self.ledger_path:
            self.ledger.save(self.ledger_path)

    def is_free_only(self, provider: str) -> bool:
        """True if provider is known free (edge-tts, gTTS, deterministic scripts, FFmpeg)."""
        free_providers = {
            "edge-tts",
            "gtts",
            "deterministic",
            "ffmpeg",
            "veo_ai_studio_free",
            "youtube_data_api_free",
        }
        return provider.lower() in free_providers

    def require_free(self, provider: str) -> None:
        """Raise if provider is not free and zero-rupee mode is on."""
        if self.zero_rupee_mode and not self.is_free_only(provider):
            raise BudgetExhaustedError(
                f"Zero-rupee mode: paid provider '{provider}' is not permitted "
                f"without explicit budget approval."
            )

    def summary(self) -> Dict[str, Any]:
        return {
            "zero_rupee_mode": self.zero_rupee_mode,
            "total_usd": self.ledger.total_usd,
            "stage_totals": {
                stage: self._stage_total(stage)
                for stage in {"video_generation", "voice", "script_writing", "research"}
            },
            "budget_caps": dict(self.budget_caps),
            "record_count": len(self.ledger.records),
        }

    # ------------------------------------------------------------------ #
    # Persistence
    # ------------------------------------------------------------------ #
    def _load(self) -> None:
        try:
            data = json.loads(self.ledger_path.read_text(encoding="utf-8"))
            self.ledger.records = [CostRecord(**r) for r in data.get("records", [])]
            self.ledger.total_usd = data.get("total_usd", 0.0)
        except (OSError, json.JSONDecodeError, TypeError):
            self.ledger = CostLedger()


def load_cost_controller(
    ledger_path: Optional[str | Path] = None,
) -> CostController:
    zero_rupee = os.environ.get("ZERO_RUPEE_MODE", "true").strip().lower() not in (
        "false",
        "no",
        "0",
        "off",
    )
    return CostController(zero_rupee_mode=zero_rupee, ledger_path=ledger_path)
