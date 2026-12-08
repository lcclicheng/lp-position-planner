"""CLI entry point.

Examples:
  python -m lp_planner --pool <POOL_ADDRESS> --size 10000
  python -m lp_planner --pool <POOL_ADDRESS> --size 10000 --days 30 --fee-tier 0.25
  python -m lp_planner --token So11111111111111111111111111111111111111112 --size 10000
"""
from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

from .client import CoinGeckoClient
from .planner import analyse_pool, compare_token
from .report import (render_compare_markdown, render_html,
                     render_single_markdown)


def _load_dotenv() -> None:
    env_file = Path(".env")
    if env_file.exists():
        for line in env_file.read_text().splitlines():
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip())


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        prog="lp_planner",
        description="LP Position Planner for Solana pools (CoinGecko Onchain)")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--pool", help="Solana pool address (CoinGecko Onchain)")
    group.add_argument("--token", help="Solana token mint address (compares its top pools)")
    parser.add_argument("--size", type=float, required=True,
                        help="hypothetical position size in USD")
    parser.add_argument("--days", type=int, default=30,
                        help="lookback window in days (default 30)")
    parser.add_argument("--fee-tier", type=float, default=0.25,
                        help="fee tier in percent, used when the API does not "
                             "expose the pool's fee tier (default 0.25)")
    parser.add_argument("--top", type=int, default=3,
                        help="pools to compare in --token mode (default 3)")
    parser.add_argument("--out", default="out", help="output directory (default ./out)")
    args = parser.parse_args(argv)

    _load_dotenv()
    cg = CoinGeckoClient()
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)

    if args.pool:
        res = analyse_pool(cg, args.pool, args.size, days=args.days,
                           fee_tier_pct=args.fee_tier)
        md = render_single_markdown(res, args.size, args.days)
        slug = f"pool-{args.pool[:8]}"
        title = f"LP Position Report — {res.get('name') or args.pool}"
        errors = res.get("errors", [])
    else:
        cmp = compare_token(cg, args.token, args.size, days=args.days,
                            fee_tier_pct=args.fee_tier, top=args.top)
        md = render_compare_markdown(cmp, args.size, args.days, args.fee_tier)
        slug = f"compare-{args.token[:8]}"
        title = f"LP Pool Comparison — {cmp.get('token_name') or args.token}"
        errors = list(cmp.get("errors", []))
        for p in cmp.get("pools", []):
            errors += [f"[{p.get('name') or p['pool_address']}] {e}"
                       for e in p.get("errors", [])]

    md_path = out / f"report-{slug}.md"
    html_path = out / f"report-{slug}.html"
    md_path.write_text(md)
    html_path.write_text(render_html(md, title))
    print(f"Wrote {md_path}")
    print(f"Wrote {html_path}")
    if errors:
        print("Data gaps (also listed in the report):", file=sys.stderr)
        for e in errors:
            print(f"  - {e}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
