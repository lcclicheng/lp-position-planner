"""Unit tests with recorded/mock API responses — no network access."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from lp_planner import mathx
from lp_planner.client import ApiError
from lp_planner.planner import analyse_pool, compare_token
from lp_planner.report import render_compare_markdown, render_html, render_single_markdown

POOL = "PoolAddr1111111111111111111111111111111111"
DAY = 86_400
T0 = 1_700_000_000


def candles(closes, volumes):
    return {"data": {"attributes": {"ohlcv_list": [
        [T0 + i * DAY, c, c, c, c, v] for i, (c, v) in enumerate(zip(closes, volumes))]}}}


def pool_resp(reserve=1_000_000, h24=10_000, name="SOL/USDC", extra_attrs=None):
    attrs = {"name": name, "address": POOL, "reserve_in_usd": str(reserve),
             "volume_usd": {"h24": str(h24)},
             "base_token_price_usd": "200.0", "quote_token_price_usd": "1.0"}
    if extra_attrs:
        attrs.update(extra_attrs)
    return {"data": {"attributes": attrs,
                     "relationships": {"dex": {"data": {"id": "raydium"}}}}}


class FakeCG:
    """Base price doubles over 31 daily candles; quote stays at 1.0."""

    def __init__(self, fail_ohlcv=False, fail_pool=False, pool=None):
        self.fail_ohlcv = fail_ohlcv
        self.fail_pool = fail_pool
        self.pool = pool if pool is not None else pool_resp()

    def onchain_pool(self, net, addr):
        if self.fail_pool:
            raise ApiError("pool", 404, "not found")
        return self.pool

    def onchain_pool_ohlcv(self, net, addr, timeframe="day", aggregate=1,
                           limit=31, token="base"):
        if self.fail_ohlcv:
            raise ApiError("ohlcv", 500, "boom")
        if token == "quote":
            return candles([1.0] * 31, [0] * 31)
        closes = [100.0 + (100.0 * i / 30) for i in range(31)]  # 100 -> 200
        return candles(closes, [10_000] * 31)


class TestMath(unittest.TestCase):
    def test_il_no_move(self):
        self.assertAlmostEqual(mathx.impermanent_loss(1.0), 0.0)

    def test_il_double(self):
        self.assertAlmostEqual(mathx.impermanent_loss(2.0), -0.05719, places=4)

    def test_il_symmetric(self):
        self.assertAlmostEqual(mathx.impermanent_loss(0.5),
                               mathx.impermanent_loss(2.0))

    def test_price_ratio_with_quote_move(self):
        # base doubles, quote also doubles -> relative price unchanged
        self.assertAlmostEqual(mathx.price_ratio(100, 200, 50, 100), 1.0)

    def test_fee_income(self):
        # 310k volume, 0.25% tier, 10k position in a 1M pool -> $7.75
        self.assertAlmostEqual(mathx.fee_income(310_000, 0.25, 10_000, 1_000_000), 7.75)

    def test_fee_apr(self):
        apr = mathx.fee_apr(7.75, 10_000, 30)
        self.assertAlmostEqual(apr, 0.9427, places=3)

    def test_breakeven(self):
        self.assertEqual(mathx.breakeven_days(0.0, 100.0, 30), 0.0)
        self.assertIsNone(mathx.breakeven_days(-100.0, 0.0, 30))
        self.assertAlmostEqual(mathx.breakeven_days(-90.0, 30.0, 30), 90.0)


class TestAnalysePool(unittest.TestCase):
    def test_full_run_numbers(self):
        res = analyse_pool(FakeCG(), POOL, 10_000, days=30, fee_tier_pct=0.25)
        self.assertAlmostEqual(res["r"], 2.0)
        self.assertAlmostEqual(res["il_pct"], -5.719, places=2)
        self.assertAlmostEqual(res["il_usd"], -571.91, places=1)
        self.assertAlmostEqual(res["fees_usd"], 7.75)
        self.assertAlmostEqual(res["net_usd"], 7.75 - 571.91, places=1)
        self.assertGreater(res["breakeven_days"], 2000)

    def test_fee_tier_assumption_recorded(self):
        res = analyse_pool(FakeCG(), POOL, 10_000, days=30, fee_tier_pct=0.30)
        self.assertEqual(res["fee_tier_pct"], 0.30)
        self.assertIn("assumption", res["fee_tier_source"])
        self.assertTrue(any("Fee tier not exposed" in e for e in res["errors"]))

    def test_fee_tier_from_api_wins(self):
        pool = pool_resp(extra_attrs={"pool_fee_percentage": "0.05"})
        res = analyse_pool(FakeCG(pool=pool), POOL, 10_000, days=30, fee_tier_pct=0.25)
        self.assertAlmostEqual(res["fee_tier_pct"], 0.05)
        self.assertAlmostEqual(res["fees_usd"], 310_000 * 0.0005 * 0.01)

    def test_ohlcv_failure_degrades(self):
        res = analyse_pool(FakeCG(fail_ohlcv=True), POOL, 10_000, days=30)
        self.assertNotIn("il_pct", res)
        self.assertNotIn("net_usd", res)
        # fallback fee estimate: h24 10k x 30 days, 0.25%, 1% share -> $7.50
        self.assertAlmostEqual(res["fees_usd"], 7.50)
        self.assertTrue(any("OHLCV history unavailable" in e for e in res["errors"]))

    def test_degenerate_reserve_blocks_fee_model(self):
        pool = pool_resp(reserve=0.5, h24=27_000_000)
        res = analyse_pool(FakeCG(pool=pool), POOL, 10_000, days=30)
        self.assertNotIn("fees_usd", res)
        self.assertNotIn("net_usd", res)
        self.assertIn("il_pct", res)  # price-based IL still computable
        self.assertTrue(any("smaller" in e and "not meaningful" in e
                            for e in res["errors"]))

    def test_pool_failure_recorded(self):
        res = analyse_pool(FakeCG(fail_pool=True), POOL, 10_000)
        self.assertTrue(res["errors"])
        self.assertEqual(res["items"], [])

    def test_report_cites_sources_and_disclaimer(self):
        res = analyse_pool(FakeCG(), POOL, 10_000, days=30)
        md = render_single_markdown(res, 10_000, 30)
        self.assertIn("GET /onchain/networks/solana/pools/", md)
        self.assertIn("not financial advice", md.lower())
        self.assertIn("Data gaps", md)
        self.assertIn("CoinGecko API", md)  # attribution
        self.assertIn("<table>", render_html(md, "t"))


class FakeCompareCG(FakeCG):
    """Three pools: B has the most volume, C has a doubling price (IL)."""

    POOLS = {"PoolA": (1_000_000, 10_000, False),
             "PoolB": (1_000_000, 50_000, False),
             "PoolC": (1_000_000, 50_000, True)}

    def onchain_token(self, net, addr):
        return {"data": {"attributes": {"name": "Solana", "symbol": "SOL"}}}

    def onchain_token_pools(self, net, addr):
        return {"data": [{"attributes": {"address": a, "name": f"SOL/USDC-{a[-1]}"}}
                         for a in self.POOLS]}

    def onchain_pool(self, net, addr):
        reserve, h24, _ = self.POOLS[addr]
        return pool_resp(reserve=reserve, h24=h24, name=f"SOL/USDC-{addr[-1]}")

    def onchain_pool_ohlcv(self, net, addr, timeframe="day", aggregate=1,
                           limit=31, token="base"):
        _, vol, rising = self.POOLS[addr]
        if token == "quote":
            return candles([1.0] * 31, [0] * 31)
        closes = ([100.0 + (100.0 * i / 30) for i in range(31)] if rising
                  else [100.0] * 31)
        return candles(closes, [vol] * 31)


class TestCompare(unittest.TestCase):
    def test_ranking_and_verdict(self):
        cmp = compare_token(FakeCompareCG(), "So11111111111111111111111111111111111111112",
                            10_000, days=30)
        self.assertEqual(len(cmp["pools"]), 3)
        nets = {p["pool_address"]: p["net_usd"] for p in cmp["pools"]}
        self.assertGreater(nets["PoolB"], nets["PoolA"])
        self.assertGreater(nets["PoolA"], nets["PoolC"])  # C: same fees as B, minus IL
        self.assertIn("SOL/USDC-B", cmp["verdict"])
        md = render_compare_markdown(cmp, 10_000, 30, 0.25)
        self.assertIn("## Verdict", md)
        self.assertIn("Comparison", md)


if __name__ == "__main__":
    unittest.main()
