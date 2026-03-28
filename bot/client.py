"""
client.py
~~~~~~~~~
Low-level Binance Futures Testnet REST client.
Handles authentication (HMAC-SHA256 signing), request dispatch,
and HTTP-level error handling.
All higher-level logic lives in orders.py.
"""

from __future__ import annotations

import hashlib
import hmac
import os
import time
from typing import Any
from urllib.parse import urlencode

import requests
from dotenv import load_dotenv

from bot.logging_config import setup_logger

load_dotenv()

logger = setup_logger()

BASE_URL = "https://demo-fapi.binance.com"
RECV_WINDOW = 60000  # ms tolerance for clock skew


class BinanceClientError(Exception):
    """Raised when Binance returns a non-2xx response or an API error code."""

    def __init__(self, message: str, status_code: int | None = None, api_code: int | None = None):
        super().__init__(message)
        self.status_code = status_code
        self.api_code = api_code


class BinanceClient:
    """Thin authenticated wrapper around the Binance Futures REST API."""

    def __init__(
        self,
        api_key: str | None = None,
        api_secret: str | None = None,
        base_url: str = BASE_URL,
        timeout: int = 10,
    ):
        self.api_key = api_key or os.getenv("BINANCE_API_KEY", "")
        self.api_secret = api_secret or os.getenv("BINANCE_API_SECRET", "")
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout

        if not self.api_key or not self.api_secret:
            raise BinanceClientError(
                "API key and secret are required. "
                "Set BINANCE_API_KEY and BINANCE_API_SECRET in your .env file."
            )

        self._session = requests.Session()
        self._session.headers.update(
            {
                "X-MBX-APIKEY": self.api_key,
                "Content-Type": "application/x-www-form-urlencoded",
            }
        )
        logger.debug("BinanceClient initialised. Base URL: %s", self.base_url)

    # ── Signing ────────────────────────────────────────────────────────────

    def _sign(self, params: dict) -> dict:
        """Add timestamp + HMAC-SHA256 signature to a params dict."""
        params["timestamp"] = int(time.time() * 1000) - 2000
        params["recvWindow"] = RECV_WINDOW
        query_string = urlencode(params)
        signature = hmac.new(
            self.api_secret.encode("utf-8"),
            query_string.encode("utf-8"),
            hashlib.sha256,
        ).hexdigest()
        params["signature"] = signature
        return params

    # ── HTTP helpers ───────────────────────────────────────────────────────

    def _handle_response(self, response: requests.Response) -> dict:
        logger.debug(
            "Response | status=%s | body=%s",
            response.status_code,
            response.text[:500],  # truncate to keep logs readable
        )
        try:
            data = response.json()
        except ValueError:
            raise BinanceClientError(
                f"Non-JSON response (HTTP {response.status_code}): {response.text[:200]}",
                status_code=response.status_code,
            )

        # Binance returns errors as JSON with a 'code' < 0 even on HTTP 200 sometimes
        if isinstance(data, dict) and data.get("code", 0) < 0:
            msg = data.get("msg", "Unknown Binance API error")
            api_code = data.get("code")
            logger.error("Binance API error | code=%s | msg=%s", api_code, msg)
            raise BinanceClientError(msg, status_code=response.status_code, api_code=api_code)

        if not response.ok:
            raise BinanceClientError(
                f"HTTP {response.status_code}: {response.text[:200]}",
                status_code=response.status_code,
            )

        return data

    def get(self, endpoint: str, params: dict | None = None, signed: bool = False) -> Any:
        params = params or {}
        if signed:
            params = self._sign(params)
        url = f"{self.base_url}{endpoint}"
        logger.debug("GET %s | params=%s", url, {k: v for k, v in params.items() if k != "signature"})
        try:
            response = self._session.get(url, params=params, timeout=self.timeout)
        except requests.exceptions.ConnectionError as exc:
            raise BinanceClientError(f"Network error: {exc}") from exc
        except requests.exceptions.Timeout:
            raise BinanceClientError(f"Request timed out after {self.timeout}s.")
        return self._handle_response(response)

    def post(self, endpoint: str, params: dict | None = None, signed: bool = True) -> Any:
        params = params or {}
        if signed:
            params = self._sign(params)
        url = f"{self.base_url}{endpoint}"
        logger.debug("POST %s | params=%s", url, {k: v for k, v in params.items() if k != "signature"})
        try:
            response = self._session.post(url, data=params, timeout=self.timeout)
        except requests.exceptions.ConnectionError as exc:
            raise BinanceClientError(f"Network error: {exc}") from exc
        except requests.exceptions.Timeout:
            raise BinanceClientError(f"Request timed out after {self.timeout}s.")
        return self._handle_response(response)

    # ── Public helpers ─────────────────────────────────────────────────────

    def ping(self) -> bool:
        """Return True if the testnet is reachable."""
        try:
            self.get("/fapi/v1/ping")
            return True
        except BinanceClientError:
            return False

    def get_account_info(self) -> dict:
        return self.get("/fapi/v2/account", signed=True)

    def get_exchange_info(self) -> dict:
        return self.get("/fapi/v1/exchangeInfo")
