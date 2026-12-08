"""Pure math for the LP position planner. No I/O, no network.

Model (stated in every report):
- The pool is treated as a constant-product AMM (x * y = k) with the
  position spread across the full price range. For concentrated-liquidity
  pools (Orca Whirlpools, Raydium CLMM, Meteora DLMM) real impermanent
  loss for a narrow range is LARGER, so the constant-product figure is a
  lower bound.
- The position earns the share (position_size / pool_reserve_usd) of the
  pool's trading fees over the window, assuming the position was present
  for the whole window and the pool reserve stayed roughly constant.
"""
from __future__ import annotations

import math
from typing import Optional


def impermanent_loss(r: float) -> float:
    """IL fraction for a constant-product pool given price ratio r.

    IL = 2*sqrt(r)/(1+r) - 1. Always <= 0; r = 1 -> 0; r = 2 -> -0.0572.
    """
    if r is None or r <= 0:
        raise ValueError("price ratio r must be positive")
    return 2.0 * math.sqrt(r) / (1.0 + r) - 1.0


def price_ratio(base_start: float, base_end: float,
                quote_start: Optional[float] = None,
                quote_end: Optional[float] = None) -> Optional[float]:
    """Relative price change of base vs quote over the window.

    r = (base_end/base_start) / (quote_end/quote_start). If quote prices
    are unavailable the quote side is treated as price-constant (exact
    for a USD stablecoin quote) and r = base_end/base_start.
    """
    if not base_start or not base_end or base_start <= 0 or base_end <= 0:
        return None
    r = base_end / base_start
    if quote_start and quote_end and quote_start > 0 and quote_end > 0:
        r /= (quote_end / quote_start)
    return r


def fee_income(total_volume_usd: float, fee_tier_pct: float,
               position_size_usd: float, pool_reserve_usd: float) -> float:
    """Estimated fee income for the position over the window (USD).

    fee_income = total_volume * fee_tier * (position_size / reserve)
    """
    if pool_reserve_usd is None or pool_reserve_usd <= 0:
        raise ValueError("pool reserve must be positive")
    share = position_size_usd / pool_reserve_usd
    return total_volume_usd * (fee_tier_pct / 100.0) * share


def fee_apr(fees_usd: float, position_size_usd: float, window_days: float) -> float:
    """Annualised fee return on the position, in percent."""
    if position_size_usd <= 0 or window_days <= 0:
        raise ValueError("position size and window must be positive")
    return (fees_usd / position_size_usd) * (365.0 / window_days) * 100.0


def breakeven_days(il_usd: float, fees_usd: float, window_days: float) -> Optional[float]:
    """Days at the window's average daily fee income to offset |IL|.

    Returns 0.0 if there is no loss to offset, None if the position earns
    no fees (never breaks even at the observed volume).
    """
    loss = abs(il_usd)
    if loss == 0:
        return 0.0
    daily = fees_usd / window_days if window_days > 0 else 0.0
    if daily <= 0:
        return None
    return loss / daily
