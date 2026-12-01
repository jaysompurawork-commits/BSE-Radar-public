"""
bse_radar_bot.py — BSE Radar Bot v7.0 (Professional)
Entry point: pre / intraday / post reports via Telegram.

Env: TELEGRAM_BOT_TOKEN, TELEGRAM_CHAT_IDS, TELEGRAM_CHAT_ID, REPORT_TYPE,
DRY_RUN, SEND_CLOSED_NOTICE, PAPER_TRADING, NEWS_API_KEY
"""

import logging
import os
import sys
import time
import traceback
from datetime import date

import requests

# ── Windows-safe console output ──────────────────────────────────────────────
# Telegram reports contain emoji / box-drawing chars (⚡ ━ 🎯 …). On Windows the
# console is cp1252 and printing them raises UnicodeEncodeError, which used to
# crash every run. Reconfigure stdout/stderr to UTF-8 (replace unmappable) so
# dry-run previews and GitHub Actions logs never crash on glyphs.
if hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
if hasattr(sys.stderr, "reconfigure"):
    try:
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

from config import (
    IST, TELEGRAM_BOT_TOKEN, TELEGRAM_CHAT_IDS_RAW, TELEGRAM_CHAT_ID,
    REPORT_TYPE, DRY_RUN, SEND_CLOSED_NOTICE, PAPER_TRADING,
    now_ist, ist_today, is_trading_day, next_trading_day, next_market_open_str,
)
import reports
from config import WATCHLIST

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(message)s",
    stream=sys.stderr,
)
log = logging.getLogger("bse_radar")

__all__ = ["send_telegram", "build_message", "main"]

# ── Hacker-proof send settings ────────────────────────────────────────────────
TELEGRAM_MAX_RETRIES = 3          # retry send up to 3 times on transient failure
TELEGRAM_RETRY_BACKOFF = 4.0      # seconds between retries

FALLBACK_MESSAGE = (
    "⚠️ <b>BSE Radar Bot — partial data</b>\n"
    "Some stocks could not be fetched (yfinance rate-limit/delisting). "
    "Here are the predictions we could compute:\n"
    "━━━━━━━━━━━━━━━━━━━━\n"
    "{body}\n"
    "📊 Data: Real NSE/BSE prices (yfinance) · retrying on next scheduled scan\n"
    "📌 <i>Not SEBI-registered investment advice. Trade at your own risk.</i>\n"
)


def send_telegram(message: str, bot_token: str, chat_ids: list[str]) -> None:
    """Send to all chats with retry on transient failure."""
    url = f"https://api.telegram.org/bot{bot_token}/sendMessage"
    for chat_id in chat_ids:
        payload = {
            "chat_id": chat_id.strip(),
            "text": message,
            "parse_mode": "HTML",
            "disable_web_page_preview": True,
        }
        last_exc = None
        for attempt in range(1, TELEGRAM_MAX_RETRIES + 1):
            try:
                resp = requests.post(url, json=payload, timeout=30)
                resp.raise_for_status()
                log.info("Sent to chat %s — ok=%s (attempt %d)",
                         chat_id, resp.json().get("ok"), attempt)
                break  # success
            except Exception as exc:
                last_exc = exc
                log.warning("Send to chat %s failed (attempt %d/%d): %s",
                            chat_id, attempt, TELEGRAM_MAX_RETRIES, exc)
                if attempt < TELEGRAM_MAX_RETRIES:
                    time.sleep(TELEGRAM_RETRY_BACKOFF * attempt)
        else:
            # all retries exhausted
            log.error("Failed to send to chat %s after %d attempts: %s",
                      chat_id, TELEGRAM_MAX_RETRIES, last_exc)
            raise


def build_message(report_type: str) -> str:
    if report_type == "pre":
        return reports.build_pre_market_report()
    if report_type == "intraday":
        return reports.build_intraday_report()
    if report_type == "post":
        return reports.build_post_market_report()
    raise ValueError(f"Unknown REPORT_TYPE: {report_type}")


def _chat_ids() -> list[str]:
    ids = [c.strip() for c in TELEGRAM_CHAT_IDS_RAW.split(",") if c.strip()]
    if TELEGRAM_CHAT_ID:
        ids.append(TELEGRAM_CHAT_ID.strip())
    # dedupe preserving order
    seen = set()
    out = []
    for c in ids:
        if c not in seen:
            seen.add(c)
            out.append(c)
    return out


def main() -> None:
    report_type = REPORT_TYPE
    if report_type not in ("pre", "intraday", "post"):
        log.error("Unknown REPORT_TYPE: %s (must be pre/intraday/post)", report_type)
        sys.exit(1)

    log.info("IST time: %s | report_type=%s | dry_run=%s | paper=%s",
             now_ist().strftime("%Y-%m-%d %I:%M %p"), report_type, DRY_RUN, PAPER_TRADING)

    # ── Weekend / holiday guard ─────────────────────────────────────────────
    today = ist_today()
    if not is_trading_day():
        reason = "weekend" if today.weekday() >= 5 else "NSE/BSE holiday"
        nd = next_trading_day()
        log.info("Market closed today (%s — %s). No %s report. Next open: %s",
                 today.strftime("%A, %d %b %Y"), reason, report_type,
                 nd.strftime("%A, %d %b %Y"))
        if SEND_CLOSED_NOTICE and TELEGRAM_BOT_TOKEN:
            notice = reports.build_closed_notice()
            if DRY_RUN:
                print("---- DRY RUN: closed notice ----")
                print(notice)
            else:
                try:
                    ids = _chat_ids()
                    if ids:
                        send_telegram(notice, TELEGRAM_BOT_TOKEN, ids)
                except Exception as exc:
                    log.error("Closed-notice send failed: %s", exc)
        return

    # ── Intraday: only during prediction window (9:00 AM – 3:15 PM) ─────────
    from config import is_prediction_window, is_post_market_time
    if report_type == "intraday" and not is_prediction_window():
        log.info("Outside prediction window (9:00 AM–3:15 PM) — skipping intraday send.")
        return
    if report_type == "post" and not is_post_market_time():
        log.info("Not post-market time (3:20 PM+) — skipping post send.")
        return

    # ── Build message ───────────────────────────────────────────────────────
    message = ""
    try:
        message = build_message(report_type)
    except Exception as exc:
        log.error("Report build failed: %s\n%s", exc, traceback.format_exc())
        # Never send blank — fall back to a useful message so user still gets a ping
        message = (
            f"⚠️ <b>BSE Radar Bot — report build error</b>\n"
            f"⏰ {now_ist().strftime('%I:%M:%S %p IST')} | type: {report_type}\n"
            f"━━━━━━━━━━━━━━━━━━━━\n"
            f"Some scans failed ({type(exc).__name__}). Retrying on next scheduled run.\n"
            f"{reports.SEBI_DISCLAIMER_SHORT}"
        )
        log.warning("Built empty message — using fallback so user still gets a ping")

    # ── Guarantee: never send a blank/useless message ───────────────────────
    if not message or not message.strip():
        message = (
            f"⚠️ <b>BSE Radar Bot — no predictions available</b>\n"
            f"⏰ {now_ist().strftime('%I:%M:%S %p IST')} | type: {report_type}\n"
            f"━━━━━━━━━━━━━━━━━━━━\n"
            f"No scan data returned this cycle. Retrying on next scheduled run.\n"
            f"{reports.SEBI_DISCLAIMER_SHORT}"
        )
        log.warning("Built empty message — using fallback so user still gets a ping")

    # ── Dry run / paper trading ─────────────────────────────────────────────
    if DRY_RUN or PAPER_TRADING:
        print("---- DRY RUN / PAPER TRADING: report preview ----")
        print(message)
        log.info("Dry run complete — report printed above (not sent).")
        return

    # ── Send ────────────────────────────────────────────────────────────────
    if not TELEGRAM_BOT_TOKEN:
        log.error("TELEGRAM_BOT_TOKEN is not set.")
        sys.exit(1)
    ids = _chat_ids()
    if not ids:
        log.error("TELEGRAM_CHAT_IDS (or TELEGRAM_CHAT_ID) is not set.")
        sys.exit(1)

    try:
        send_telegram(message, TELEGRAM_BOT_TOKEN, ids)
    except Exception as exc:
        log.error("Telegram send failed after all retries: %s", exc)
        sys.exit(1)

    log.info("Done — %s report sent to %d chat(s).", report_type, len(ids))


if __name__ == "__main__":
    main()
