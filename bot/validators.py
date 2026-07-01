"""
kage_trade.bot.validators
=========================
Pure validation functions for order parameters.

All functions are stateless and have zero network dependency, making them
suitable for unit testing without any mocking.

Raises:
    ValueError: for any invalid or missing parameter value.
"""

from typing import Optional

# Accepted symbols (non-exhaustive; Binance Futures Testnet supports these)
_VALID_SIDES = frozenset({"BUY", "SELL"})
_VALID_ORDER_TYPES = frozenset({"MARKET", "LIMIT", "STOP_LIMIT"})
# Minimum notional / quantity guard: positive, non-zero float
_MIN_QUANTITY = 1e-8


def validate_symbol(symbol: str) -> str:
    """Validate and normalise a trading pair symbol.

    Normalisation: strips whitespace, uppercases.

    Args:
        symbol: Raw symbol string from CLI (e.g. ``"btcusdt"``).

    Returns:
        Upper-cased, whitespace-stripped symbol string.

    Raises:
        ValueError: If ``symbol`` is empty or contains only whitespace.
    """
    if not symbol or not symbol.strip():
        raise ValueError("--symbol must be a non-empty string (e.g. BTCUSDT).")
    return symbol.strip().upper()


def validate_side(side: str) -> str:
    """Validate order side.

    Args:
        side: Raw side string from CLI (e.g. ``"buy"``).

    Returns:
        Upper-cased side string (``"BUY"`` or ``"SELL"``).

    Raises:
        ValueError: If ``side`` is not ``BUY`` or ``SELL``.
    """
    normalised = side.strip().upper()
    if normalised not in _VALID_SIDES:
        raise ValueError(
            f"--side must be one of {sorted(_VALID_SIDES)}; got '{side}'."
        )
    return normalised


def validate_order_type(order_type: str) -> str:
    """Validate order type.

    Args:
        order_type: Raw order type string from CLI (e.g. ``"market"``).

    Returns:
        Upper-cased order type string (``"MARKET"`` or ``"LIMIT"``).

    Raises:
        ValueError: If ``order_type`` is not ``MARKET`` or ``LIMIT``.
    """
    normalised = order_type.strip().upper()
    if normalised not in _VALID_ORDER_TYPES:
        raise ValueError(
            f"--type must be one of {sorted(_VALID_ORDER_TYPES)}; got '{order_type}'."
        )
    return normalised


def validate_quantity(quantity: str) -> float:
    """Validate order quantity.

    Args:
        quantity: Raw quantity string from CLI (e.g. ``"0.001"``).

    Returns:
        Parsed positive float quantity.

    Raises:
        ValueError: If ``quantity`` cannot be parsed as a float or is not
            strictly positive.
    """
    try:
        value = float(quantity)
    except (TypeError, ValueError):
        raise ValueError(
            f"--quantity must be a positive number; got '{quantity}'."
        )
    if value < _MIN_QUANTITY:
        raise ValueError(
            f"--quantity must be a positive number greater than {_MIN_QUANTITY}; got {value}."
        )
    return value


def validate_price(price: Optional[str], order_type: str) -> Optional[float]:
    """Validate order price in the context of the order type.

    Rules:
    - ``LIMIT`` and ``STOP_LIMIT`` orders require a positive ``price``.
    - ``MARKET`` orders must not have a ``price``; if one is supplied, a
      ``ValueError`` is raised so the CLI can surface a clear warning and
      reject the conflicting combination.

    Args:
        price: Raw price string from CLI, or ``None`` if not supplied.
        order_type: Already-validated order type (``"MARKET"``, ``"LIMIT"``,
            or ``"STOP_LIMIT"``).

    Returns:
        Parsed positive float price, or ``None`` for MARKET orders.

    Raises:
        ValueError: If the price/type combination is invalid.
    """
    if order_type in ("LIMIT", "STOP_LIMIT"):
        if price is None:
            raise ValueError(f"--price is required for {order_type} orders.")
        try:
            value = float(price)
        except (TypeError, ValueError):
            raise ValueError(
                f"--price must be a positive number for {order_type} orders; got '{price}'."
            )
        if value <= 0:
            raise ValueError(
                f"--price must be strictly positive; got {value}."
            )
        return value

    # MARKET order
    if price is not None:
        raise ValueError(
            "--price is not valid for MARKET orders. "
            "Remove --price or change --type to LIMIT."
        )
    return None

def validate_stop_price(stop_price: Optional[str], order_type: str) -> Optional[float]:
    """Validate the stop-trigger price in the context of the order type.

    Rules:
    - ``STOP_LIMIT`` orders require a positive ``stop_price``.
    - Any other order type must **not** supply ``stop_price``; if one is
      provided, a ``ValueError`` is raised so the CLI can surface a clear
      message before any network call.

    Args:
        stop_price: Raw stop-price string from CLI, or ``None`` if not
            supplied.
        order_type: Already-validated order type (``"MARKET"``, ``"LIMIT"``,
            or ``"STOP_LIMIT"``).

    Returns:
        Parsed positive float stop price, or ``None`` for non-STOP_LIMIT orders.

    Raises:
        ValueError: If the stop_price/type combination is invalid.
    """
    if order_type == "STOP_LIMIT":
        if stop_price is None:
            raise ValueError("--stop-price is required for STOP_LIMIT orders.")
        try:
            value = float(stop_price)
        except (TypeError, ValueError):
            raise ValueError(
                f"--stop-price must be a positive number for STOP_LIMIT orders; got '{stop_price}'."
            )
        if value <= 0:
            raise ValueError(
                f"--stop-price must be strictly positive; got {value}."
            )
        return value

    # MARKET or LIMIT order
    if stop_price is not None:
        raise ValueError(
            f"--stop-price is not valid for {order_type} orders. "
            "Remove --stop-price or change --type to STOP_LIMIT."
        )
    return None
