"""
client.py
=========
Low-level Binance Futures Testnet REST client.
Handles authentication (HMAC-SHA256 signing), request dispatch,
response parsing, and error normalisation.
"""

from __future__ import annotations

import hashlib
import hmac
import time
from typing import Any
from urllib.parse import urlencode

import requests

from bot.logging_config import setup_logger

BASE_URL = "https://testnet.binancefuture.com"
logger = setup_logger()


class BinanceAPIError(Exception):
    """Raised when the Binance API returns an error response."""

    def __init__(self, code: int, message: str) -> None:
        self.code = code
        self.message = message
        super().__init__(f"Binance API error {code}: {message}")


class BinanceClient:
    """
    Thin wrapper around the Binance Futures Testnet REST API.

    Parameters
    ----------
    api_key:    Your testnet API key.
    api_secret: Your testnet API secret.
    timeout:    HTTP request timeout in seconds (default 10).
    """

    def __init__(self, api_key: str, api_secret: str, timeout: int = 10) -> None:
        if not api_key or not api_secret:
            raise ValueError("api_key and api_secret must not be empty.")
        self._api_key = api_key
        self._api_secret = api_secret
        self._timeout = timeout
        self._session = requests.Session()
        self._session.headers.update(
            {
                "X-MBX-APIKEY": self._api_key,
                "Content-Type": "application/x-www-form-urlencoded",
            }
        )
        logger.info("BinanceClient initialised (testnet).")

    # ──────────────────────────────────────────────────────────────────────
    # Internal helpers
    # ──────────────────────────────────────────────────────────────────────

    def _sign(self, params: dict) -> str:
        """Append a timestamp and return an HMAC-SHA256 signature."""
        params["timestamp"] = int(time.time() * 1000)
        query_string = urlencode(params)
        signature = hmac.new(
            self._api_secret.encode("utf-8"),
            query_string.encode("utf-8"),
            hashlib.sha256,
        ).hexdigest()
        return signature

    def _request(
        self,
        method: str,
        endpoint: str,
        params: dict | None = None,
        signed: bool = False,
    ) -> Any:
        """
        Dispatch an HTTP request and return the parsed JSON.

        Raises
        ------
        BinanceAPIError   – API-level error (code + message from JSON).
        requests.Timeout  – Network timeout.
        requests.ConnectionError – Network unreachable.
        """
        params = params or {}

        if signed:
            sig = self._sign(params)
            params["signature"] = sig

        url = f"{BASE_URL}{endpoint}"
        logger.debug("REQUEST  %s %s  params=%s", method.upper(), url, params)

        try:
            response = self._session.request(
                method,
                url,
                params=params if method.upper() == "GET" else None,
                data=params if method.upper() == "POST" else None,
                timeout=self._timeout,
            )
        except requests.Timeout:
            logger.error("Request timed out: %s %s", method.upper(), url)
            raise
        except requests.ConnectionError as exc:
            logger.error("Network error: %s", exc)
            raise

        logger.debug("RESPONSE status=%s  body=%s", response.status_code, response.text)

        try:
            data = response.json()
        except ValueError:
            logger.error("Non-JSON response received: %s", response.text)
            response.raise_for_status()
            return {}

        if isinstance(data, dict) and "code" in data and data["code"] != 200:
            err = BinanceAPIError(data["code"], data.get("msg", "Unknown error"))
            logger.error("API error: %s", err)
            raise err

        return data

    # ──────────────────────────────────────────────────────────────────────
    # Public API methods
    # ──────────────────────────────────────────────────────────────────────

    def get_server_time(self) -> int:
        """Return Binance server time in milliseconds."""
        data = self._request("GET", "/fapi/v1/time")
        return data["serverTime"]

    def get_exchange_info(self) -> dict:
        """Return exchange info (symbols, filters, etc.)."""
        return self._request("GET", "/fapi/v1/exchangeInfo")

    def place_order(self, params: dict) -> dict:
        """
        Place a new order on Binance Futures Testnet.
        """
        payload = params.copy()
        
        # Binance API Update: Stop orders must use the new algoOrder endpoint
        if payload.get("type") in ["STOP_MARKET", "TAKE_PROFIT_MARKET", "STOP", "TAKE_PROFIT"]:
            endpoint = "/fapi/v1/algoOrder"
            
            # 1. The algoOrder endpoint REQUIRES 'algoType'
            payload["algoType"] = "CONDITIONAL"
            
            # 2. It also uses 'triggerPrice' instead of the standard 'stopPrice'
            if "stopPrice" in payload:
                payload["triggerPrice"] = payload.pop("stopPrice")
        else:
            endpoint = "/fapi/v1/order"

        logger.info("Placing order: %s", payload)
        return self._request("POST", endpoint, params=payload, signed=True)



