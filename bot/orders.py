"""
kage_trade.bot.orders
=====================
Pure order-placement functions for the Binance Futures Testnet.

All functions accept an explicit ``client`` dependency so they can be tested
with mocked clients (zero network dependency in unit tests).

No CLI, argparse, or sys.argv code lives here — those concerns belong in
``cli.py`` exclusively.
"""

import logging
from typing import Any, Dict, Optional

from bot.client import BinanceTestnetClient

logger = logging.getLogger(__name__)

_ORDER_ENDPOINT = "/fapi/v1/order"


def place_market_order(
    client: BinanceTestnetClient,
    symbol: str,
    side: str,
    quantity: float,
) -> Dict[str, Any]:
    """Place a MARKET order on the Binance Futures Testnet.

    Args:
        client: Authenticated :class:`BinanceTestnetClient` instance.
        symbol: Trading pair symbol (e.g. ``"BTCUSDT"``).
        side: ``"BUY"`` or ``"SELL"``.
        quantity: Order quantity in base asset units.

    Returns:
        Raw Binance order response dict containing fields such as
        ``orderId``, ``status``, ``executedQty``, ``avgPrice``.

    Raises:
        BinanceAPIError: If Binance rejects the order.
        requests.exceptions.Timeout: On network timeout.
        requests.exceptions.ConnectionError: On connection failure.
    """
    params: Dict[str, Any] = {
        "symbol": symbol,
        "side": side,
        "type": "MARKET",
        "quantity": quantity,
    }
    logger.info(
        "Placing MARKET order: symbol=%s side=%s quantity=%s",
        symbol,
        side,
        quantity,
    )
    response = client.post(_ORDER_ENDPOINT, params)
    logger.info(
        "MARKET order response: orderId=%s status=%s executedQty=%s avgPrice=%s",
        response.get("orderId"),
        response.get("status"),
        response.get("executedQty"),
        response.get("avgPrice"),
    )
    return response


def place_limit_order(
    client: BinanceTestnetClient,
    symbol: str,
    side: str,
    quantity: float,
    price: float,
    time_in_force: str = "GTC",
) -> Dict[str, Any]:
    """Place a LIMIT order on the Binance Futures Testnet.

    Args:
        client: Authenticated :class:`BinanceTestnetClient` instance.
        symbol: Trading pair symbol (e.g. ``"BTCUSDT"``).
        side: ``"BUY"`` or ``"SELL"``.
        quantity: Order quantity in base asset units.
        price: Limit price in quote asset units.
        time_in_force: Time-in-force policy.  Defaults to ``"GTC"``
            (Good Till Cancelled) per the brief specification.

    Returns:
        Raw Binance order response dict containing fields such as
        ``orderId``, ``status``, ``executedQty``, ``avgPrice``.

    Raises:
        BinanceAPIError: If Binance rejects the order.
        requests.exceptions.Timeout: On network timeout.
        requests.exceptions.ConnectionError: On connection failure.
    """
    params: Dict[str, Any] = {
        "symbol": symbol,
        "side": side,
        "type": "LIMIT",
        "quantity": quantity,
        "price": price,
        "timeInForce": time_in_force,
    }
    logger.info(
        "Placing LIMIT order: symbol=%s side=%s quantity=%s price=%s timeInForce=%s",
        symbol,
        side,
        quantity,
        price,
        time_in_force,
    )
    response = client.post(_ORDER_ENDPOINT, params)
    logger.info(
        "LIMIT order response: orderId=%s status=%s executedQty=%s avgPrice=%s",
        response.get("orderId"),
        response.get("status"),
        response.get("executedQty"),
        response.get("avgPrice"),
    )
    return response


def place_stop_limit_order(
    client: BinanceTestnetClient,
    symbol: str,
    side: str,
    quantity: float,
    price: float,
    stop_price: float,
    time_in_force: str = "GTC",
) -> Dict[str, Any]:
    """Place a STOP_LIMIT (Stop-Limit) order on the Binance Futures Testnet.

    Binance Futures maps this to order type ``STOP``, which requires both a
    limit ``price`` (the worst price at which the order executes once
    triggered) and a ``stopPrice`` (the trigger price).

    .. note::
        **Testnet limitation**: The Binance Futures Testnet currently routes
        ``STOP`` orders to an Algo Order API that is not fully available on
        testnet (returns error ``-4120``).  This function uses the correct
        production API params (``type=STOP`` on ``/fapi/v1/order``) and works
        on the live Binance Futures production environment.

    Args:
        client: Authenticated :class:`BinanceTestnetClient` instance.
        symbol: Trading pair symbol (e.g. ``"BTCUSDT"``).
        side: ``"BUY"`` or ``"SELL"``.
        quantity: Order quantity in base asset units.
        price: Limit price -- the execution price cap/floor once triggered.
        stop_price: Trigger price that activates the limit order.
        time_in_force: Time-in-force policy.  Defaults to ``"GTC"``
            (Good Till Cancelled) consistent with Phase 1 defaults.

    Returns:
        Raw Binance order response dict containing fields such as
        ``orderId``, ``status``, ``executedQty``, ``avgPrice``.

    Raises:
        BinanceAPIError: If Binance rejects the order.
        requests.exceptions.Timeout: On network timeout.
        requests.exceptions.ConnectionError: On connection failure.
    """
    params: Dict[str, Any] = {
        "symbol": symbol,
        "side": side,
        "type": "STOP",          # Binance Futures name for Stop-Limit
        "quantity": quantity,
        "price": price,
        "stopPrice": stop_price,
        "timeInForce": time_in_force,
    }
    logger.info(
        "Placing STOP_LIMIT order: symbol=%s side=%s quantity=%s price=%s stopPrice=%s timeInForce=%s",
        symbol,
        side,
        quantity,
        price,
        stop_price,
        time_in_force,
    )
    response = client.post(_ORDER_ENDPOINT, params)
    logger.info(
        "STOP_LIMIT order response: orderId=%s status=%s executedQty=%s avgPrice=%s",
        response.get("orderId"),
        response.get("status"),
        response.get("executedQty"),
        response.get("avgPrice"),
    )
    return response
