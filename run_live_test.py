"""
run_live_test.py
================
Helper script for the Section 5 verification checklist.

Runs one MARKET BUY and one LIMIT SELL against Binance Futures Testnet and
confirms that both entries appear in logs/trading_bot.log.

Usage:
    # Ensure .env is populated with valid testnet credentials, then:
    python run_live_test.py

Exit codes:
    0  Both orders accepted by Binance and log entries confirmed.
    1  One or both orders failed (Binance API error, network error, etc.)
    2  Credentials not configured.
"""

import os
import sys

# ── Bootstrap: add project root to path and load .env ────────────────────────
sys.path.insert(0, os.path.dirname(__file__))

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

from bot.client import BinanceAPIError, BinanceTestnetClient
from bot.logging_config import setup_logging
from bot.orders import place_limit_order, place_market_order

setup_logging()

import logging
logger = logging.getLogger("live_test")

LOG_FILE = os.path.join(os.path.dirname(__file__), "logs", "trading_bot.log")

SYMBOL = "BTCUSDT"
QUANTITY = 0.001
LIMIT_PRICE = 200000.0   # Far above current price → rests on book, does not fill immediately


def main() -> int:
    print("=" * 60)
    print("KageTrade — Live Testnet Verification")
    print("=" * 60)

    try:
        client = BinanceTestnetClient()
    except EnvironmentError as exc:
        print(f"\nERROR: {exc}")
        return 2

    success_count = 0

    # ── 1. MARKET BUY ────────────────────────────────────────────────────────
    print(f"\n[1/2] Placing MARKET BUY {QUANTITY} {SYMBOL} ...")
    try:
        r = place_market_order(client, SYMBOL, "BUY", QUANTITY)
        print(f"      orderId={r.get('orderId')}  status={r.get('status')}  "
              f"executedQty={r.get('executedQty')}  avgPrice={r.get('avgPrice')}")
        print("      RESULT: OK")
        success_count += 1
    except BinanceAPIError as exc:
        print(f"      RESULT: FAILED — Binance error [{exc.code}]: {exc.message}")
    except Exception as exc:
        print(f"      RESULT: FAILED — {type(exc).__name__}: {exc}")

    # ── 2. LIMIT SELL ────────────────────────────────────────────────────────
    print(f"\n[2/2] Placing LIMIT SELL {QUANTITY} {SYMBOL} @ {LIMIT_PRICE} ...")
    try:
        r = place_limit_order(client, SYMBOL, "SELL", QUANTITY, LIMIT_PRICE)
        print(f"      orderId={r.get('orderId')}  status={r.get('status')}  "
              f"executedQty={r.get('executedQty')}  avgPrice={r.get('avgPrice')}")
        print("      RESULT: OK")
        success_count += 1
    except BinanceAPIError as exc:
        print(f"      RESULT: FAILED — Binance error [{exc.code}]: {exc.message}")
    except Exception as exc:
        print(f"      RESULT: FAILED — {type(exc).__name__}: {exc}")

    # ── 3. Log verification ──────────────────────────────────────────────────
    print(f"\n[3/3] Checking {LOG_FILE} for order entries ...")
    if os.path.exists(LOG_FILE):
        with open(LOG_FILE, encoding="utf-8") as f:
            content = f.read()
        market_ok = "MARKET order" in content
        limit_ok = "LIMIT order" in content
        print(f"      MARKET entry present : {market_ok}")
        print(f"      LIMIT  entry present : {limit_ok}")
    else:
        print(f"      Log file not found: {LOG_FILE}")
        market_ok = limit_ok = False

    print("\n" + "=" * 60)
    if success_count == 2 and market_ok and limit_ok:
        print("Section 5 checklist item [1]: PASSED")
        return 0
    else:
        print(f"Section 5 checklist item [1]: FAILED ({success_count}/2 orders, log={'ok' if market_ok and limit_ok else 'missing entries'})")
        return 1


if __name__ == "__main__":
    sys.exit(main())
