"""
kage_trade.cli
==============
Command-line entry point for KageTrade.

This is the **only** file that touches ``sys.argv`` / ``argparse``.  All
business logic lives in ``bot/``.

Exit codes:
    0 — order placed successfully.
    1 — input validation error (no network call made).
    2 — Binance API error.
    3 — Network / timeout error.
    4 — Credential / configuration error.
"""

import argparse
import logging
import sys
from typing import NoReturn

import requests

from bot.client import BinanceAPIError, BinanceTestnetClient
from bot.logging_config import setup_logging
from bot.orders import place_limit_order, place_market_order, place_stop_limit_order
from bot.validators import (
    validate_order_type,
    validate_price,
    validate_quantity,
    validate_side,
    validate_stop_price,
    validate_symbol,
)

# Load .env file if present (python-dotenv silently no-ops when file absent).
try:
    from dotenv import load_dotenv

    load_dotenv()
except ImportError:
    pass  # python-dotenv not installed — env vars must be set directly.

setup_logging()
logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Argument parser
# ---------------------------------------------------------------------------

def build_parser() -> argparse.ArgumentParser:
    """Build and return the argument parser for KageTrade CLI.

    Returns:
        Configured :class:`argparse.ArgumentParser` instance.
    """
    parser = argparse.ArgumentParser(
        prog="kagetrade",
        description="KageTrade — Binance Futures Testnet order placer.",
    )
    parser.add_argument(
        "--symbol",
        required=True,
        metavar="SYMBOL",
        help="Trading pair symbol, e.g. BTCUSDT.",
    )
    parser.add_argument(
        "--side",
        required=True,
        choices=["BUY", "SELL", "buy", "sell"],
        metavar="SIDE",
        help="Order side: BUY or SELL.",
    )
    parser.add_argument(
        "--type",
        dest="order_type",
        required=True,
        choices=["MARKET", "LIMIT", "STOP_LIMIT", "market", "limit", "stop_limit"],
        metavar="TYPE",
        help="Order type: MARKET, LIMIT, or STOP_LIMIT.",
    )
    parser.add_argument(
        "--quantity",
        required=True,
        metavar="QTY",
        help="Order quantity (positive number).",
    )
    parser.add_argument(
        "--price",
        default=None,
        metavar="PRICE",
        help="Limit price (required for LIMIT and STOP_LIMIT orders; rejected for MARKET orders).",
    )
    parser.add_argument(
        "--stop-price",
        dest="stop_price",
        default=None,
        metavar="STOP_PRICE",
        help="Stop trigger price (required for STOP_LIMIT orders; rejected for all other types).",
    )
    return parser


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _print_request_summary(
    symbol: str, side: str, order_type: str, quantity: float, price: float | None
) -> None:
    """Print the order request summary to console.

    Args:
        symbol: Validated trading pair symbol.
        side: Validated order side.
        order_type: Validated order type.
        quantity: Validated order quantity.
        price: Validated limit price, or ``None`` for MARKET orders.
    """
    print("\n--- Order Request Summary ----------------------------")
    print(f"  Symbol   : {symbol}")
    print(f"  Side     : {side}")
    print(f"  Type     : {order_type}")
    print(f"  Quantity : {quantity}")
    if price is not None:
        print(f"  Price    : {price}")
    else:
        print("  Price    : N/A (MARKET order)")
    print("------------------------------------------------------")


def _print_response_summary(response: dict) -> None:
    """Print the raw order response summary to console.

    Displays ``orderId``, ``status``, ``executedQty``, and ``avgPrice``
    (if present) in a fixed order as specified by the brief.

    Args:
        response: Raw Binance order response dict.
    """
    print("\n--- Order Response Summary ----------------------------")
    print(f"  orderId     : {response.get('orderId', 'N/A')}")
    print(f"  status      : {response.get('status', 'N/A')}")
    print(f"  executedQty : {response.get('executedQty', 'N/A')}")
    print(f"  avgPrice    : {response.get('avgPrice', 'N/A')}")
    print("------------------------------------------------------")


def _fail(msg: str, exit_code: int) -> NoReturn:
    """Print a FAILURE message and exit.

    Args:
        msg: Human-readable failure description.
        exit_code: Process exit code.
    """
    print(f"\nFAILURE -- {msg}", file=sys.stderr)
    logger.error("FAILURE: %s", msg)
    sys.exit(exit_code)


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main() -> None:
    """Parse CLI args, validate, and place an order on Binance Futures Testnet.

    Exits with code 0 on success, non-zero on any failure.
    """
    parser = build_parser()
    args = parser.parse_args()

    # Validate all inputs before any network call
    try:
        symbol = validate_symbol(args.symbol)
        side = validate_side(args.side)
        order_type = validate_order_type(args.order_type)
        quantity = validate_quantity(args.quantity)
        price = validate_price(args.price, order_type)
        stop_price = validate_stop_price(args.stop_price, order_type)
    except ValueError as exc:
        _fail(str(exc), exit_code=1)

    _print_request_summary(symbol, side, order_type, quantity, price)

    # ── Initialise client ─────────────────────────────────────────────────
    try:
        client = BinanceTestnetClient()
    except EnvironmentError as exc:
        _fail(str(exc), exit_code=4)

    # Place order
    try:
        if order_type == "MARKET":
            response = place_market_order(client, symbol, side, quantity)
        elif order_type == "LIMIT":
            response = place_limit_order(client, symbol, side, quantity, price)  # type: ignore[arg-type]
        else:  # STOP_LIMIT
            response = place_stop_limit_order(
                client, symbol, side, quantity,
                price,       # type: ignore[arg-type]
                stop_price,  # type: ignore[arg-type]
            )
    except BinanceAPIError as exc:
        _fail(
            f"Binance API error [{exc.code}]: {exc.message}",
            exit_code=2,
        )
    except requests.exceptions.Timeout:
        _fail("Request timed out. Check your network connection and try again.", exit_code=3)
    except requests.exceptions.ConnectionError:
        _fail("Network connection error. Check your internet connection and try again.", exit_code=3)

    _print_response_summary(response)
    print("\nSUCCESS -- order submitted to Binance Futures Testnet.")
    logger.info("SUCCESS: order %s placed for %s %s %s", response.get("orderId"), side, quantity, symbol)


if __name__ == "__main__":
    main()
