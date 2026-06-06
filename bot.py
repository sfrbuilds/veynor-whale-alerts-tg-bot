#!/usr/bin/env python3
"""
veynor-whale-alerts — Telegram bot for large prediction market trades.

Polls Veynor's whale endpoint every 2 minutes and sends a Telegram message
whenever a new trade above MIN_NOTIONAL USD is detected.

Setup: see README.md
"""

import os
import time
import json
import re
import requests
import veynor

# ── Config (override via environment variables) ────────────────────────────────

VEYNOR_API_KEY   = os.environ.get("VEYNOR_API_KEY", "")
TELEGRAM_TOKEN   = os.environ.get("TELEGRAM_BOT_TOKEN", "")
TELEGRAM_CHAT_ID = os.environ.get("TELEGRAM_CHAT_ID", "")
MIN_NOTIONAL     = float(os.environ.get("MIN_NOTIONAL", "20000"))
POLL_INTERVAL    = int(os.environ.get("POLL_INTERVAL_SECONDS", "120"))  # 2 minutes
VENUE            = os.environ.get("VENUE", "all")  # all | kalshi | polymarket

VEYNOR_BASE = "https://veynor.xyz"


# ── Veynor client ──────────────────────────────────────────────────────────────

vc = veynor.Client(api_key=VEYNOR_API_KEY)


# ── Build veynor.xyz trade link ────────────────────────────────────────────────

def trade_url(trade: dict) -> str | None:
    platform = (trade.get("platform") or "").lower()
    market_url = trade.get("market_url") or trade.get("url") or ""

    if platform == "polymarket":
        # Prefer condition_id if present
        cid = trade.get("condition_id") or ""
        if cid and cid.startswith("0x") and len(cid) > 10:
            return f"{VEYNOR_BASE}/trade?platform=POLY&condition={cid}"
        # Fall back: extract slug from polymarket.com/event/{slug}
        m = re.search(r"polymarket\.com/(?:event|market)/([^/?#]+)", market_url)
        if m:
            return f"{VEYNOR_BASE}/trade?platform=POLY&condition={m.group(1)}"

    if platform == "kalshi":
        # Extract ticker from kalshi.com/markets/{ticker}/...
        m = re.search(r"kalshi\.com/markets/([^/?#]+)", market_url, re.IGNORECASE)
        if m:
            ticker = m.group(1).upper()
            return f"{VEYNOR_BASE}/trade?platform=KALSHI&ticker={ticker}"

    return None


# ── Format a single trade as a Telegram message ───────────────────────────────

VENUE_EMOJI = {"kalshi": "🟢", "polymarket": "🔵"}
SIDE_EMOJI  = {"yes": "✅", "no": "❌", "buy": "✅", "sell": "🔴"}

def format_message(trade: dict) -> str:
    notional = float(trade.get("notional") or 0)
    side     = str(trade.get("side") or "?").upper()
    price    = trade.get("price")
    market   = trade.get("market_name") or trade.get("market") or "Unknown market"
    platform = (trade.get("platform") or "?").lower()
    category = trade.get("category") or ""

    price_str = f" @ {round(float(price) * 100)}¢" if price is not None else ""
    notional_str = f"${notional:,.0f}"
    side_emoji = SIDE_EMOJI.get(side.lower(), "")
    venue_emoji = VENUE_EMOJI.get(platform, "⚪")

    url = trade_url(trade)
    link_line = f"\n[Trade on Veynor →]({url})" if url else ""

    cat_str = f" · {category}" if category and category != "Other" else ""

    return (
        f"🐋 *{notional_str} {side_emoji} {side}{price_str}*\n"
        f"{market}\n"
        f"{venue_emoji} {platform.capitalize()}{cat_str}"
        f"{link_line}"
    )


# ── Telegram sender ────────────────────────────────────────────────────────────

def send_telegram(text: str) -> bool:
    url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage"
    try:
        resp = requests.post(url, json={
            "chat_id":    TELEGRAM_CHAT_ID,
            "text":       text,
            "parse_mode": "Markdown",
            "disable_web_page_preview": True,
        }, timeout=10)
        if not resp.ok:
            print(f"[Telegram] Error {resp.status_code}: {resp.text[:200]}")
        return resp.ok
    except Exception as e:
        print(f"[Telegram] Exception: {e}")
        return False


# ── State: track which trade IDs we've already sent ───────────────────────────

STATE_FILE = os.path.join(os.path.dirname(__file__), ".seen_trades.json")

def load_seen() -> set:
    try:
        return set(json.loads(open(STATE_FILE).read()))
    except Exception:
        return set()

def save_seen(seen: set) -> None:
    try:
        with open(STATE_FILE, "w") as f:
            f.write(json.dumps(list(seen)[-500:]))  # keep last 500 IDs
    except Exception:
        pass


# ── Main loop ──────────────────────────────────────────────────────────────────

def poll() -> None:
    seen = load_seen()
    print(f"[veynor-whale-alerts] Starting — threshold ${MIN_NOTIONAL:,.0f}, "
          f"venue={VENUE}, poll every {POLL_INTERVAL}s")

    # Send startup ping
    send_telegram(
        f"🐋 *veynor-whale-alerts is live*\n"
        f"Watching for trades ≥ ${MIN_NOTIONAL:,.0f} on {VENUE.upper()}"
    )

    while True:
        try:
            result = vc.whales(
                venue=VENUE,
                min_notional=MIN_NOTIONAL,
                limit=30,
            )
            trades = result.get("trades", [])
            new_trades = []

            for t in trades:
                tid = str(t.get("id") or t.get("trade_id") or "")
                if tid and tid not in seen:
                    seen.add(tid)
                    new_trades.append(t)

            if new_trades:
                print(f"[poll] {len(new_trades)} new trade(s)")
                save_seen(seen)
                for t in sorted(new_trades, key=lambda x: float(x.get("notional") or 0)):
                    msg = format_message(t)
                    send_telegram(msg)
                    time.sleep(0.5)  # avoid Telegram rate limits
            else:
                print(f"[poll] No new trades above ${MIN_NOTIONAL:,.0f}")

        except Exception as e:
            print(f"[poll] Error: {e}")

        time.sleep(POLL_INTERVAL)


if __name__ == "__main__":
    if not VEYNOR_API_KEY:
        raise SystemExit("Set VEYNOR_API_KEY environment variable.")
    if not TELEGRAM_TOKEN:
        raise SystemExit("Set TELEGRAM_BOT_TOKEN environment variable.")
    if not TELEGRAM_CHAT_ID:
        raise SystemExit("Set TELEGRAM_CHAT_ID environment variable.")
    poll()
