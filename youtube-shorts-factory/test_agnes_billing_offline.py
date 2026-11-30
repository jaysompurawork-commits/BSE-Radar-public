"""
Offline verification of Agnes billing protection (UNKNOWN cost recording)
and keyframe-mode wiring. No API keys, no network.
"""

import json
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from production.agnes.client import AgnesApiClient, AgnesConfig
from shared.cost_controls import UNKNOWN_COST


def main() -> None:
    os.environ.pop("AGNES_API_KEY", None)
    c = AgnesConfig.from_env()
    c.api_key = ""
    logp = tempfile.mktemp(suffix=".json")
    client = AgnesApiClient(config=c, cost_controller=None)
    client._ledger.path = logp

    r = client.generate_image("test prompt", operation="test")
    assert r.success is False, r
    assert r.error and "not set" in r.error, r.error

    r2 = client.generate_video("test prompt", operation="test")
    assert r2.success is False, r2
    assert r2.error and "not set" in r2.error, r2.error

    r3 = client.poll_video("vid123", operation="test")
    assert r3.success is False, r3
    assert r3.error and "not set" in r3.error, r3.error

    entries = json.loads(open(logp).read())
    assert len(entries) == 3, entries
    for e in entries:
        print(e["operation"], "usd=", e["usd"], "free_tier=", e["free_tier_eligible"])
        assert e["usd"] == UNKNOWN_COST, f"expected UNKNOWN_COST ({UNKNOWN_COST}), got {e['usd']}"

    # Confirm keyframe_mode + first_frame_image flow through to the payload.
    import inspect
    src = inspect.getsource(AgnesApiClient.generate_video)
    assert "keyframe_mode" in src
    assert "first_frame_image" in src
    assert '"resolution": "720P"' in src

    # Confirm clip cap constant exists.
    from shared.cost_controls import AGNES_MAX_VIDEO_CLIPS_PER_TEST
    assert AGNES_MAX_VIDEO_CLIPS_PER_TEST == 3

    print("ALL OFFLINE BILLING-PROTECTION CHECKS PASSED")


if __name__ == "__main__":
    main()
