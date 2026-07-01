"""
kage_trade.bot.client
=====================
Authenticated HTTP client for the Binance Futures Testnet (USDT-M).

**Implementation choice**: raw ``requests`` + HMAC-SHA256 signature rather than
``python-binance``.  Rationale documented in README.md (Design Decisions).

API credentials are read from environment variables:
    - ``BINANCE_TESTNET_API_KEY``
    - ``BINANCE_TESTNET_API_SECRET``

Neither value is ever written to logs or raised in exception messages.

Usage::

    from kage_trade.bot.client import BinanceTestnetClient
    client = BinanceTestnetClient()
    response = client.post("/fapi/v1/order", params={...})
"""

import hashlib
import hmac
import logging
import os
import time
from typing import Any, Dict
from urllib.parse import urlencode

import requests

logger = logging.getLogger(__name__)

BASE_URL = "https://testnet.binancefuture.com"
REQUEST_TIMEOUT = 10  # seconds


class BinanceTestnetClient:
    """Thin authenticated wrapper around the Binance Futures Testnet REST API.

    Handles:
    - HMAC-SHA256 request signing (totalParams = query-string + request body).
    - ``X-MBX-APIKEY`` header injection.
    - Timestamp parameter attachment.
    - Error surfacing: non-2xx responses raise ``BinanceAPIError``.

    Args:
        api_key: Testnet API key.  Defaults to ``BINANCE_TESTNET_API_KEY`` env var.
        api_secret: Testnet API secret.  Defaults to ``BINANCE_TESTNET_API_SECRET`` env var.

    Raises:
        EnvironmentError: If either credential is not available.
    """

    def __init__(
        self,
        api_key: str = "",
        api_secret: str = "",
    ) -> None:
        self._api_key = api_key or os.environ.get("BINANCE_TESTNET_API_KEY", "")
        self._api_secret = api_secret or os.environ.get("BINANCE_TESTNET_API_SECRET", "")

        if not self._api_key or not self._api_secret:
            raise EnvironmentError(
                "Binance Testnet credentials not found.  "
                "Set BINANCE_TESTNET_API_KEY and BINANCE_TESTNET_API_SECRET "
                "in your environment or .env file."
            )

        self._session = requests.Session()
        self._session.headers.update({"X-MBX-APIKEY": self._api_key})

    # ------------------------------------------------------------------
    # Private helpers
    # ------------------------------------------------------------------

    def _sign(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Attach ``timestamp`` and HMAC-SHA256 ``signature`` to *params*.

        Args:
            params: Mutable dict of query/body parameters.

        Returns:
            The same dict with ``timestamp`` and ``signature`` added in-place.
        """
        params["timestamp"] = int(time.time() * 1000)
        query_string = urlencode(params)
        signature = hmac.new(
            self._api_secret.encode("utf-8"),
            query_string.encode("utf-8"),
            hashlib.sha256,
        ).hexdigest()
        params["signature"] = signature
        return params

    @staticmethod
    def _redact(text: str, api_key: str, api_secret: str) -> str:
        """Replace literal key/secret occurrences in *text* with ``[REDACTED]``.

        Args:
            text: String that may contain sensitive values.
            api_key: API key to redact.
            api_secret: API secret to redact.

        Returns:
            Redacted string safe for logging.
        """
        if api_key:
            text = text.replace(api_key, "[REDACTED_KEY]")
        if api_secret:
            text = text.replace(api_secret, "[REDACTED_SECRET]")
        return text

    # ------------------------------------------------------------------
    # Public methods
    # ------------------------------------------------------------------

    def post(self, path: str, params: Dict[str, Any]) -> Dict[str, Any]:
        """Sign and POST *params* to the given *path*.

        Args:
            path: API endpoint path, e.g. ``"/fapi/v1/order"``.
            params: Unsorted dict of order parameters (without timestamp/sig).

        Returns:
            Parsed JSON response body as a dict.

        Raises:
            BinanceAPIError: On non-2xx HTTP response from Binance.
            requests.exceptions.Timeout: On request timeout.
            requests.exceptions.ConnectionError: On network failure.
        """
        signed = self._sign(dict(params))  # copy so caller's dict is unchanged

        # Safe log of request payload (signature itself is not the secret, but
        # no reason to log it). Also redact key/secret just in case.
        safe_payload = {k: v for k, v in signed.items() if k != "signature"}
        safe_payload_str = self._redact(str(safe_payload), self._api_key, self._api_secret)
        logger.debug("REQUEST  POST %s | payload=%s", path, safe_payload_str)

        url = BASE_URL + path
        try:
            resp = self._session.post(url, params=signed, timeout=REQUEST_TIMEOUT)
        except requests.exceptions.Timeout:
            logger.exception("Network timeout reaching %s", url)
            raise
        except requests.exceptions.ConnectionError:
            logger.exception("Connection error reaching %s", url)
            raise

        safe_body = self._redact(resp.text, self._api_key, self._api_secret)
        logger.debug(
            "RESPONSE POST %s | status=%d | body=%s", path, resp.status_code, safe_body
        )

        if not resp.ok:
            try:
                err = resp.json()
                code = err.get("code", resp.status_code)
                msg = err.get("msg", resp.text)
            except Exception:
                code = resp.status_code
                msg = resp.text
            raise BinanceAPIError(code=code, message=msg)

        return resp.json()

    def get(self, path: str, params: Dict[str, Any] | None = None) -> Dict[str, Any]:
        """Sign and GET from the given *path*.

        Args:
            path: API endpoint path.
            params: Optional query parameters (without timestamp/sig).

        Returns:
            Parsed JSON response body as a dict.

        Raises:
            BinanceAPIError: On non-2xx HTTP response from Binance.
            requests.exceptions.Timeout: On request timeout.
            requests.exceptions.ConnectionError: On network failure.
        """
        signed = self._sign(dict(params or {}))

        safe_payload = {k: v for k, v in signed.items() if k != "signature"}
        safe_payload_str = self._redact(str(safe_payload), self._api_key, self._api_secret)
        logger.debug("REQUEST  GET  %s | params=%s", path, safe_payload_str)

        url = BASE_URL + path
        try:
            resp = self._session.get(url, params=signed, timeout=REQUEST_TIMEOUT)
        except requests.exceptions.Timeout:
            logger.exception("Network timeout reaching %s", url)
            raise
        except requests.exceptions.ConnectionError:
            logger.exception("Connection error reaching %s", url)
            raise

        safe_body = self._redact(resp.text, self._api_key, self._api_secret)
        logger.debug(
            "RESPONSE GET  %s | status=%d | body=%s", path, resp.status_code, safe_body
        )

        if not resp.ok:
            try:
                err = resp.json()
                code = err.get("code", resp.status_code)
                msg = err.get("msg", resp.text)
            except Exception:
                code = resp.status_code
                msg = resp.text
            raise BinanceAPIError(code=code, message=msg)

        return resp.json()


class BinanceAPIError(Exception):
    """Raised when Binance returns a non-2xx response.

    Args:
        code: Binance error code (integer) or HTTP status code.
        message: Human-readable error description from Binance.
    """

    def __init__(self, code: int, message: str) -> None:
        self.code = code
        self.message = message
        super().__init__(f"Binance API error {code}: {message}")
