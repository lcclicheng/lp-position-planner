"""HTTP client for the CoinGecko API (standard + Onchain).

Design rules (same as the sibling token-dd-agent project):
- No API key required: falls back to the free/demo tier.
- Retries with exponential backoff on HTTP 429 / 5xx.
- Never raises for a single failed endpoint in the planner flow: callers
  record the failure and the report states the data is unavailable.
"""
from __future__ import annotations

import os
import time
from typing import Any, Optional

import requests

DEFAULT_BASE = "https://api.coingecko.com/api/v3"
PRO_BASE = "https://pro-api.coingecko.com/api/v3"


class ApiError(Exception):
    def __init__(self, endpoint: str, status: Optional[int], message: str):
        super().__init__(f"{endpoint}: HTTP {status}: {message}")
        self.endpoint = endpoint
        self.status = status
        self.message = message


def _request_json(method: str, url: str, *, headers=None, params=None,
                  json_body=None, timeout=30, retries=3, session=None) -> Any:
    sess = session or requests
    last_exc = None
    for attempt in range(retries):
        try:
            resp = sess.request(method, url, headers=headers, params=params,
                                json=json_body, timeout=timeout)
        except requests.RequestException as exc:  # network error
            last_exc = ApiError(url, None, str(exc))
            time.sleep(2 ** attempt)
            continue
        if resp.status_code == 200:
            return resp.json()
        if resp.status_code in (429, 500, 502, 503, 504) and attempt < retries - 1:
            wait = float(resp.headers.get("Retry-After", 2 ** attempt * 2))
            time.sleep(min(wait, 30))
            continue
        raise ApiError(url, resp.status_code, resp.text[:300])
    raise last_exc or ApiError(url, None, "request failed after retries")


class CoinGeckoClient:
    """CoinGecko REST client (Onchain API used by this project)."""

    def __init__(self, api_key: Optional[str] = None, base: Optional[str] = None,
                 session=None):
        self.api_key = api_key if api_key is not None else os.environ.get("COINGECKO_API_KEY", "")
        self.base = (base or os.environ.get("COINGECKO_API_BASE") or DEFAULT_BASE).rstrip("/")
        self.session = session

    def _headers(self) -> dict:
        if not self.api_key:
            return {"accept": "application/json"}
        # Pro/Analyst keys use a different header than Demo keys.
        if "pro-api" in self.base:
            return {"accept": "application/json", "x-cg-pro-api-key": self.api_key}
        return {"accept": "application/json", "x-cg-demo-api-key": self.api_key}

    def get(self, path: str, params: Optional[dict] = None) -> Any:
        url = f"{self.base}{path}"
        return _request_json("GET", url, headers=self._headers(),
                             params=params or {}, session=self.session)

    # --- Onchain API (GeckoTerminal-powered), Solana network ----------
    def onchain_pool(self, network: str, pool_address: str) -> Any:
        return self.get(f"/onchain/networks/{network}/pools/{pool_address}")

    def onchain_pool_ohlcv(self, network: str, pool_address: str,
                           timeframe: str = "day", aggregate: int = 1,
                           limit: int = 31, token: str = "base") -> Any:
        return self.get(
            f"/onchain/networks/{network}/pools/{pool_address}/ohlcv/{timeframe}",
            {"aggregate": str(aggregate), "currency": "usd",
             "token": token, "limit": str(limit)})

    def onchain_token(self, network: str, address: str) -> Any:
        return self.get(f"/onchain/networks/{network}/tokens/{address}")

    def onchain_token_pools(self, network: str, address: str) -> Any:
        return self.get(f"/onchain/networks/{network}/tokens/{address}/pools",
                        {"sort": "h24_volume_usd_desc"})
