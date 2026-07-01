"""
tests.test_validators
=====================
Unit tests for ``kage_trade.bot.validators``.

All tests are pure — zero network calls, no mocking required.
Run with:  pytest tests/test_validators.py -v
"""

import pytest

from bot.validators import (
    validate_order_type,
    validate_price,
    validate_quantity,
    validate_side,
    validate_stop_price,
    validate_symbol,
)


# ---------------------------------------------------------------------------
# validate_symbol
# ---------------------------------------------------------------------------

class TestValidateSymbol:
    def test_valid_uppercase(self):
        assert validate_symbol("BTCUSDT") == "BTCUSDT"

    def test_valid_lowercase_is_normalised(self):
        assert validate_symbol("btcusdt") == "BTCUSDT"

    def test_valid_mixed_case(self):
        assert validate_symbol("ethUsdt") == "ETHUSDT"

    def test_strips_whitespace(self):
        assert validate_symbol("  BTCUSDT  ") == "BTCUSDT"

    def test_empty_string_raises(self):
        with pytest.raises(ValueError, match="non-empty"):
            validate_symbol("")

    def test_whitespace_only_raises(self):
        with pytest.raises(ValueError, match="non-empty"):
            validate_symbol("   ")


# ---------------------------------------------------------------------------
# validate_side
# ---------------------------------------------------------------------------

class TestValidateSide:
    def test_buy_uppercase(self):
        assert validate_side("BUY") == "BUY"

    def test_sell_uppercase(self):
        assert validate_side("SELL") == "SELL"

    def test_buy_lowercase_normalised(self):
        assert validate_side("buy") == "BUY"

    def test_sell_lowercase_normalised(self):
        assert validate_side("sell") == "SELL"

    def test_invalid_side_raises(self):
        with pytest.raises(ValueError, match="--side must be one of"):
            validate_side("LONG")

    def test_empty_side_raises(self):
        with pytest.raises(ValueError):
            validate_side("")

    def test_numeric_side_raises(self):
        with pytest.raises(ValueError):
            validate_side("1")


# ---------------------------------------------------------------------------
# validate_order_type
# ---------------------------------------------------------------------------

class TestValidateOrderType:
    def test_market_uppercase(self):
        assert validate_order_type("MARKET") == "MARKET"

    def test_limit_uppercase(self):
        assert validate_order_type("LIMIT") == "LIMIT"

    def test_market_lowercase_normalised(self):
        assert validate_order_type("market") == "MARKET"

    def test_limit_lowercase_normalised(self):
        assert validate_order_type("limit") == "LIMIT"

    def test_invalid_type_raises(self):
        with pytest.raises(ValueError, match="--type must be one of"):
            validate_order_type("STOP_MARKET")

    def test_empty_type_raises(self):
        with pytest.raises(ValueError):
            validate_order_type("")


# ---------------------------------------------------------------------------
# validate_quantity
# ---------------------------------------------------------------------------

class TestValidateQuantity:
    def test_valid_integer_string(self):
        assert validate_quantity("1") == 1.0

    def test_valid_float_string(self):
        assert validate_quantity("0.001") == pytest.approx(0.001)

    def test_large_quantity(self):
        assert validate_quantity("9999.9999") == pytest.approx(9999.9999)

    def test_zero_raises(self):
        with pytest.raises(ValueError, match="positive"):
            validate_quantity("0")

    def test_negative_raises(self):
        with pytest.raises(ValueError, match="positive"):
            validate_quantity("-1")

    def test_non_numeric_raises(self):
        with pytest.raises(ValueError, match="positive number"):
            validate_quantity("abc")

    def test_none_raises(self):
        with pytest.raises((ValueError, TypeError)):
            validate_quantity(None)  # type: ignore[arg-type]

    def test_empty_string_raises(self):
        with pytest.raises(ValueError):
            validate_quantity("")


# ---------------------------------------------------------------------------
# validate_price
# ---------------------------------------------------------------------------

class TestValidatePrice:
    # -- LIMIT orders --------------------------------------------------------

    def test_limit_with_valid_price(self):
        assert validate_price("50000.5", "LIMIT") == pytest.approx(50000.5)

    def test_limit_with_integer_price(self):
        assert validate_price("100", "LIMIT") == 100.0

    def test_limit_without_price_raises(self):
        with pytest.raises(ValueError, match="required for LIMIT"):
            validate_price(None, "LIMIT")

    def test_limit_with_zero_price_raises(self):
        with pytest.raises(ValueError, match="strictly positive"):
            validate_price("0", "LIMIT")

    def test_limit_with_negative_price_raises(self):
        with pytest.raises(ValueError, match="strictly positive"):
            validate_price("-100", "LIMIT")

    def test_limit_with_non_numeric_price_raises(self):
        with pytest.raises(ValueError, match="positive number"):
            validate_price("abc", "LIMIT")

    # -- MARKET orders -------------------------------------------------------

    def test_market_without_price_returns_none(self):
        assert validate_price(None, "MARKET") is None

    def test_market_with_price_raises(self):
        with pytest.raises(ValueError, match="not valid for MARKET"):
            validate_price("50000", "MARKET")

    def test_market_with_zero_price_raises(self):
        """Zero price for a MARKET order should also be rejected (price itself is wrong, not its value)."""
        with pytest.raises(ValueError, match="not valid for MARKET"):
            validate_price("0", "MARKET")


# ---------------------------------------------------------------------------
# validate_stop_price
# ---------------------------------------------------------------------------

class TestValidateStopPrice:
    # -- STOP_LIMIT orders ---------------------------------------------------

    def test_stop_limit_with_valid_stop_price(self):
        assert validate_stop_price("99000", "STOP_LIMIT") == pytest.approx(99000.0)

    def test_stop_limit_with_float_stop_price(self):
        assert validate_stop_price("98500.50", "STOP_LIMIT") == pytest.approx(98500.50)

    def test_stop_limit_without_stop_price_raises(self):
        with pytest.raises(ValueError, match="required for STOP_LIMIT"):
            validate_stop_price(None, "STOP_LIMIT")

    def test_stop_limit_with_zero_stop_price_raises(self):
        with pytest.raises(ValueError, match="strictly positive"):
            validate_stop_price("0", "STOP_LIMIT")

    def test_stop_limit_with_negative_stop_price_raises(self):
        with pytest.raises(ValueError, match="strictly positive"):
            validate_stop_price("-500", "STOP_LIMIT")

    def test_stop_limit_with_non_numeric_raises(self):
        with pytest.raises(ValueError, match="positive number"):
            validate_stop_price("abc", "STOP_LIMIT")

    # -- MARKET / LIMIT orders -----------------------------------------------

    def test_market_without_stop_price_returns_none(self):
        assert validate_stop_price(None, "MARKET") is None

    def test_limit_without_stop_price_returns_none(self):
        assert validate_stop_price(None, "LIMIT") is None

    def test_market_with_stop_price_raises(self):
        with pytest.raises(ValueError, match="not valid for MARKET"):
            validate_stop_price("99000", "MARKET")

    def test_limit_with_stop_price_raises(self):
        with pytest.raises(ValueError, match="not valid for LIMIT"):
            validate_stop_price("99000", "LIMIT")
