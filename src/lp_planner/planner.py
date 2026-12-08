"""Planner orchestration: gather CoinGecko Onchain data -> analyse -> facts.

Every figure in the facts dict carries the endpoint that produced it.
Failed endpoints are recorded in 'errors' and rendered explicitly in the
report's Data gaps section — nothing is estimated silently or invented.
"""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Optional

from . import mathx
from .client import ApiError, CoinGeckoClient

NETWORK = "solana"


def _f(v) -> Optional[float]:
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def _date(ts) -> str:
    try:
        return datetime.fromtimestamp(float(ts), tz=timezone.utc).strftime("%Y-%m-%d")
    except (TypeError, ValueError, OSError):
        return "unknown date"


def parse_pool(resp: dict) -> dict:
    """Extract the fields we need from an Onchain pool response."""
    data = resp.get("data") or {}
    a = data.get("attributes") or {}
    rel = data.get("relationships") or {}
    fee = None
    # CoinGecko Onchain does not consistently expose a fee tier; if the
    # response happens to carry one, use it — otherwise the caller falls
    # back to the explicit user-supplied assumption.
    for key in ("pool_fee_percentage", "fee_percentage", "fee_tier_percentage"):
        if a.get(key) is not None:
            fee = _f(a.get(key))
            if fee is not None:
                break
    vol = a.get("volume_usd") if isinstance(a.get("volume_usd"), dict) else {}
    return {
        "name": a.get("name"),
        "address": a.get("address"),
        "dex": ((rel.get("dex") or {}).get("data") or {}).get("id"),
        "reserve_usd": _f(a.get("reserve_in_usd")),
        "volume_h24_usd": _f(vol.get("h24")),
        "base_price_usd": _f(a.get("base_token_price_usd")),
        "quote_price_usd": _f(a.get("quote_token_price_usd")),
        "fee_tier_pct_from_api": fee,
    }


def parse_ohlcv(resp: dict) -> list:
    """Return [(ts, close, volume), ...] sorted ascending by timestamp."""
    rows = (((resp.get("data") or {}).get("attributes") or {}).get("ohlcv_list")) or []
    out = []
    for row in rows:
        if isinstance(row, list) and len(row) >= 6:
            ts, close, vol = _f(row[0]), _f(row[4]), _f(row[5])
            if ts is not None and close is not None:
                out.append((ts, close, vol))
    out.sort(key=lambda x: x[0])
    return out


def analyse_pool(cg: CoinGeckoClient, pool_address: str, size: float,
                 days: int = 30, fee_tier_pct: float = 0.25) -> dict:
    """Full fee-vs-IL analysis for one Solana pool."""
    res: dict = {"pool_address": pool_address, "errors": [], "items": []}
    pool_src = f"GET /onchain/networks/solana/pools/{pool_address}"
    ohlcv_src = f"GET /onchain/networks/solana/pools/{pool_address}/ohlcv/day"

    try:
        pool = parse_pool(cg.onchain_pool(NETWORK, pool_address))
    except ApiError as exc:
        res["errors"].append(f"Pool data unavailable: {exc}")
        return res
    res.update(pool)
    res["items"] += [
        {"label": "Pool", "value": pool.get("name") or "unavailable", "source": pool_src},
        {"label": "DEX", "value": pool.get("dex") or "unavailable", "source": pool_src},
        {"label": "Pool reserve (USD)", "value": _fmt_usd(pool.get("reserve_usd")), "source": pool_src},
        {"label": "Pool 24h volume (USD)", "value": _fmt_usd(pool.get("volume_h24_usd")), "source": pool_src},
    ]

    # Fee tier: API value if the response carried one, else the explicit
    # user-supplied assumption (printed in the report either way).
    if pool.get("fee_tier_pct_from_api") is not None:
        res["fee_tier_pct"] = pool["fee_tier_pct_from_api"]
        res["fee_tier_source"] = "CoinGecko Onchain pool attributes"
    else:
        res["fee_tier_pct"] = fee_tier_pct
        res["fee_tier_source"] = "user-supplied assumption (CoinGecko Onchain does not expose this pool's fee tier)"
        res["errors"].append(
            "Fee tier not exposed by the CoinGecko Onchain pool response; "
            f"using the user-supplied assumption of {fee_tier_pct}% — see Assumptions.")

    # OHLCV: base token in USD (closes + USD volume), quote token in USD
    # (closes only, to form the relative price ratio).
    base_candles, quote_candles = [], []
    try:
        base_candles = parse_ohlcv(cg.onchain_pool_ohlcv(
            NETWORK, pool_address, limit=days + 1, token="base"))
    except ApiError as exc:
        res["errors"].append(f"Pool OHLCV (base) unavailable: {exc}")
    try:
        quote_candles = parse_ohlcv(cg.onchain_pool_ohlcv(
            NETWORK, pool_address, limit=days + 1, token="quote"))
    except ApiError as exc:
        res["errors"].append(
            f"Pool OHLCV (quote) unavailable: {exc} — relative price ratio "
            "falls back to the base token's USD price change alone, which is "
            "exact only if the quote asset is USD-stable.")

    if len(base_candles) >= 2:
        candles = base_candles[-(days + 1):]
        if len(candles) < days + 1:
            res["errors"].append(
                f"Pool OHLCV history covers only {len(candles)} daily candles, "
                f"fewer than the requested {days}-day window (the pool may be "
                "younger than the window); all figures describe the shorter "
                "window actually returned.")
        window_days = max(1, len(candles) - 1)
        res["window"] = {"candles": len(candles), "days": window_days,
                         "start": _date(candles[0][0]), "end": _date(candles[-1][0])}
        total_volume = sum(v for _, _, v in candles if v is not None)
        res["total_volume_usd"] = total_volume
        res["items"].append({
            "label": f"Total volume over window (USD, {len(candles)} daily candles)",
            "value": _fmt_usd(total_volume), "source": ohlcv_src + "?token=base&currency=usd"})

        q_start = q_end = None
        if len(quote_candles) >= 2:
            q_start, q_end = quote_candles[0][1], quote_candles[-1][1]
        r = mathx.price_ratio(candles[0][1], candles[-1][1], q_start, q_end)
        res["r"] = r
        if r is not None:
            il = mathx.impermanent_loss(r)
            res["il_pct"] = il * 100.0
            res["il_usd"] = il * size
            res["items"] += [
                {"label": "Base price at window start (USD)", "value": _fmt_usd(candles[0][1]), "source": ohlcv_src + "?token=base&currency=usd"},
                {"label": "Base price at window end (USD)", "value": _fmt_usd(candles[-1][1]), "source": ohlcv_src + "?token=base&currency=usd"},
                {"label": "Price ratio r (base vs quote, computed)", "value": f"{r:.4f}", "source": ohlcv_src + " (base and quote closes, computed)"},
                {"label": "Impermanent loss (computed)", "value": f"{il * 100:.2f}% ({_fmt_usd(il * size)} on the position)", "source": "IL = 2*sqrt(r)/(1+r) - 1 (constant-product model)"},
            ]
        if pool.get("reserve_usd") and pool["reserve_usd"] < size:
            res["errors"].append(
                f"Pool reserve ({_fmt_usd(pool['reserve_usd'])}) is smaller "
                f"than the hypothetical position ({_fmt_usd(size)}): the "
                "share-of-liquidity fee model is not meaningful for this "
                "pool, so fee income, fee APR and net were not computed.")
        elif pool.get("reserve_usd"):
            fees = mathx.fee_income(total_volume, res["fee_tier_pct"], size, pool["reserve_usd"])
            res["fees_usd"] = fees
            res["fee_apr_pct"] = mathx.fee_apr(fees, size, window_days)
            res["items"] += [
                {"label": "Estimated fee income over window (computed)", "value": _fmt_usd(fees), "source": "sum(daily volume) x fee tier x (position / reserve)"},
                {"label": "Estimated fee APR on position (computed)", "value": f"{res['fee_apr_pct']:.2f}%", "source": "fee income / position x 365 / window days"},
            ]
            if res.get("il_usd") is not None:
                res["net_usd"] = fees + res["il_usd"]
                res["breakeven_days"] = mathx.breakeven_days(res["il_usd"], fees, window_days)
                res["items"] += [
                    {"label": "Net (fees + IL, computed)", "value": _fmt_usd(res["net_usd"]), "source": "fee income + IL x position size"},
                    {"label": "Break-even at observed volume (computed)",
                     "value": ("no IL to offset" if res["breakeven_days"] == 0.0 else
                               ("never (no fee income)" if res["breakeven_days"] is None else
                                f"{res['breakeven_days']:.1f} days")),
                     "source": "|IL| / average daily fee income"},
                ]
    else:
        # Degraded path: no OHLCV -> fee estimate from 24h volume only,
        # IL and net cannot be computed and are reported as unavailable.
        if pool.get("reserve_usd") and pool["reserve_usd"] < size:
            res["errors"].append(
                f"Pool reserve ({_fmt_usd(pool['reserve_usd'])}) is smaller "
                f"than the hypothetical position ({_fmt_usd(size)}): the "
                "share-of-liquidity fee model is not meaningful for this "
                "pool, so fee income was not computed.")
        if pool.get("volume_h24_usd") is not None and pool.get("reserve_usd") \
                and pool["reserve_usd"] >= size:
            est = pool["volume_h24_usd"] * days
            fees = mathx.fee_income(est, res["fee_tier_pct"], size, pool["reserve_usd"])
            res["fees_usd"] = fees
            res["total_volume_usd"] = est
            res["errors"].append(
                "OHLCV history unavailable; fee income is a rough estimate "
                f"from the pool's single 24h volume figure x {days} days, and "
                "impermanent loss / net could not be computed.")
            res["items"].append({
                "label": "Estimated fee income (24h-volume fallback, computed)",
                "value": _fmt_usd(fees), "source": pool_src + " (volume_usd.h24 x days)"})
    return res


def compare_token(cg: CoinGeckoClient, token_address: str, size: float,
                  days: int = 30, fee_tier_pct: float = 0.25, top: int = 3) -> dict:
    """Compare the top Solana pools for one token, same pair economics."""
    out: dict = {"token": token_address, "errors": [], "pools": []}
    try:
        tok = cg.onchain_token(NETWORK, token_address)
        attrs = ((tok.get("data") or {}).get("attributes") or {})
        out["token_name"] = attrs.get("name")
        out["token_symbol"] = attrs.get("symbol")
    except ApiError as exc:
        out["errors"].append(f"Token data unavailable: {exc}")
    try:
        resp = cg.onchain_token_pools(NETWORK, token_address)
        rows = resp.get("data") or []
    except ApiError as exc:
        out["errors"].append(f"Token pools unavailable: {exc}")
        rows = []
    addresses = []
    for row in rows[:top]:
        addr = ((row.get("attributes") or {}).get("address")
                or (row.get("id") or "").replace("solana_", ""))
        if addr:
            addresses.append(addr)
    for addr in addresses:
        out["pools"].append(analyse_pool(cg, addr, size, days=days,
                                          fee_tier_pct=fee_tier_pct))
    out["verdict"] = _verdict(out["pools"])
    return out


def _verdict(pools: list) -> str:
    ranked = [p for p in pools if p.get("net_usd") is not None]
    if not ranked:
        return ("No pool produced a computable net figure (see Data gaps) — "
                "no verdict is possible from the available data.")
    ranked.sort(key=lambda p: p["net_usd"], reverse=True)
    best = ranked[0]
    name = best.get("name") or best["pool_address"]
    if best.get("dex"):
        name = f"{name} ({best['dex']})"
    if best["net_usd"] >= 0:
        head = (f"Best of the compared pools: {name} — fees covered the "
                f"observed impermanent loss, net {_fmt_usd(best['net_usd'])} "
                f"on the position over the window.")
    else:
        head = (f"Least-bad of the compared pools: {name} — even there, "
                f"fees did not cover impermanent loss, net "
                f"{_fmt_usd(best['net_usd'])} on the position over the window.")
    if len(ranked) > 1:
        worst = ranked[-1]
        wname = worst.get("name") or worst["pool_address"]
        if worst.get("dex"):
            wname = f"{wname} ({worst['dex']})"
        head += f" Worst: {wname} at {_fmt_usd(worst['net_usd'])} net."
    return head


def _fmt_usd(v) -> str:
    if v is None:
        return "unavailable"
    try:
        f = float(v)
    except (TypeError, ValueError):
        return "unavailable"
    if f != 0 and abs(f) < 0.01:
        return "$" + f"{f:.8f}".rstrip("0")
    return f"${f:,.2f}" if abs(f) < 1000 else f"${f:,.0f}"
