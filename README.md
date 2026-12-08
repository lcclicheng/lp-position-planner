# LP Position Planner

**Should you actually provide liquidity to that Solana pool?** This tool
answers with real data and shown math — not vibes.

Give it a Solana DEX pool address (or a token mint, to compare its top
pools). From CoinGecko Onchain data it reconstructs the last 30 days of
that pool: how much volume actually traded, how far the price actually
moved. Then it runs the two numbers every LP needs side by side —
**estimated fee income** for a hypothetical position versus the
**impermanent loss** that same price move would have caused — and prints
a Markdown + HTML report in which **every figure is followed by the exact
API endpoint that produced it**, with the formulas written out. If an
endpoint fails or a figure does not exist, the report says so in a
"Data gaps" section — nothing is estimated silently or invented.

Built for the **CoinGecko × Superteam "Long Tail" Hackathon — Trading &
Financial Markets track** (December 2026). This is a new project built
from scratch during the hackathon window (from 1 Dec 2026); it is a
different project from the Token Due-Diligence Agent entered in the AI
Agents track of the same hackathon.

**Demo video:** https://www.youtube.com/watch?v=GZz3VNREziw

## Quick start (judges: this is all you need)

```bash
git clone <this-repo-url>
cd lp-planner
python3 -m venv .venv && source .venv/bin/activate   # Python 3.11+
pip install -r requirements.txt
cp .env.example .env   # fill in COINGECKO_API_KEY (Onchain API needs a key)
# Pro / Analyst keys: also set COINGECKO_API_BASE=https://pro-api.coingecko.com/api/v3

# Analyse one pool: top SOL/USDC pool on Orca, $10,000 position, 30 days
PYTHONPATH=src python -m lp_planner \
  --pool Czfq3xZZDmsdGdUyrNLtRhGc47cXcZtLG4crryfu44zE \
  --size 10000 --days 30 --out out
# -> out/report-pool-Czfq3xZZ.md  and  out/report-pool-Czfq3xZZ.html

# Compare the top 3 Solana pools for a token (wrapped SOL here)
PYTHONPATH=src python -m lp_planner \
  --token So11111111111111111111111111111111111111112 \
  --size 10000 --days 30 --out out
# -> out/report-compare-So111111.md  and  .html
```

Open the `.md` file, or the `.html` file in any browser.

### Options

| Flag | Meaning | Default |
|---|---|---|
| `--pool` | Solana pool address to analyse | — |
| `--token` | Solana token mint; compares its top pools | — |
| `--size` | Hypothetical position size in USD (required) | — |
| `--days` | Lookback window in days | 30 |
| `--fee-tier` | Fee tier in %, used only when the API does not expose the pool's fee tier; always printed as an assumption | 0.25 |
| `--top` | Pools to compare in `--token` mode | 3 |
| `--out` | Output directory | `./out` |

Never commit a real key: `.env` is git-ignored and the repo contains only
`.env.example`.

## What the planner computes

For the chosen pool and window (daily OHLCV candles from CoinGecko
Onchain):

1. **Price ratio** — r = (base end / base start) / (quote end / quote
   start), from the pool's own base- and quote-token candle closes, so a
   move in the quote asset (e.g. SOL in a JUP/SOL pool) is not mistaken
   for a move in the pair price.
2. **Impermanent loss** — IL = 2·√r/(1+r) − 1, the constant-product
   formula, stated as a **lower bound** for concentrated-liquidity pools.
3. **Fee income** — sum(daily volume) × fee tier × (position size / pool
   reserve), with the share-of-liquidity assumption printed. The fee tier
   comes from the API if the pool response exposes one; otherwise the
   `--fee-tier` value is used and labelled an assumption.
4. **Fee APR** on the position, **net** (fees + IL × position), and a
   **break-even** line: days at the observed average daily fee income
   for fees to offset the observed IL.
5. **Sanity guards** — if the pool's reported reserve is smaller than
   the hypothetical position, the share-of-liquidity model is meaningless
   and fee figures are withheld with an explicit note (this triggers on
   real data: a two-day-old pumpswap pool in the wrapped-SOL top-3
   reported a reserve of $0.0013 — see `examples/`). Pools younger than
   the window are likewise flagged.

**Compare mode** (`--token`) runs the same analysis on the token's top 3
Solana pools and emits a ranked table (reserve, window volume, fee APR,
IL, net) plus a plain-language verdict.

## Example output (live run, 8 Dec 2026, Analyst key)

Top SOL/USDC pool on Orca (`Czfq3xZZ…fu44zE`), $10,000 position, 30-day
window, 0.25% assumed fee tier — full report in
`examples/report-pool-Czfq3xZZ.md`:

- Pool reserve $14,362,221; 31 daily candles, total volume $2,958,394,747
- SOL price $86.34 → $60.40 over the window; r = 0.7005
- Impermanent loss −1.56% (−$156.38); estimated fee income $5,150
  (fee APR 626.54%); **net +$4,993**; break-even 0.9 days

An independent recomputation from the raw API responses (separate code
path) reproduced these figures within live-data drift on the in-progress
daily candle (fees $5,145, IL −1.61%).

## How CoinGecko API is used

CoinGecko's **Onchain API** is the data core — the planner cannot produce
a report without it:

| Purpose | Endpoint |
|---|---|
| Pool snapshot (name, DEX, reserve, 24h volume, token prices) | `GET /onchain/networks/solana/pools/{pool_address}` |
| Daily price + USD volume history (base token) | `GET /onchain/networks/solana/pools/{pool_address}/ohlcv/day?token=base&currency=usd` |
| Daily price history (quote token, for the relative price ratio) | `GET /onchain/networks/solana/pools/{pool_address}/ohlcv/day?token=quote&currency=usd` |
| Token identity (compare mode) | `GET /onchain/networks/solana/tokens/{mint}` |
| Top pools for a token (compare mode) | `GET /onchain/networks/solana/tokens/{mint}/pools?sort=h24_volume_usd_desc` |

Both bases are supported via `COINGECKO_API_BASE`
(`https://api.coingecko.com/api/v3` for Demo/free,
`https://pro-api.coingecko.com/api/v3` for Pro/Analyst), with the matching
key header (`x-cg-demo-api-key` / `x-cg-pro-api-key`), retry/backoff on
429/5xx, and CoinGecko attribution in every generated report, per the
CoinGecko attribution guide.

## How Solana is used

Everything analysed here **is** Solana onchain activity: the pools are
Solana DEX pool accounts (Orca, Raydium, Meteora, pumpswap, …) on the
`solana` network of the CoinGecko Onchain API, addressed by their Solana
pool addresses, and the tokens by their Solana mint addresses. Reserves,
volumes and candle history are the pools' real onchain trading record —
the planner's fee and IL figures are computed from that record, not from
any off-chain price feed.

## Project structure

```
src/lp_planner/
  client.py   CoinGecko client (key handling, retries)
  mathx.py    pure math: IL, price ratio, fee income/APR, break-even
  planner.py  gather -> analyse (each fact carries its source endpoint)
  report.py   Markdown + HTML report rendering
  cli.py      argument parsing, .env loading, file output
tests/        unit tests with mock/recorded responses (no network)
examples/     reports from real live runs (Analyst key, 8 Dec 2026)
```

## Tests

```bash
PYTHONPATH=src python -m unittest discover -s tests -v
# 15 tests, all offline (mock CoinGecko client), covering:
# IL math (r=1 -> 0, r=2 -> -5.72%, symmetry), fee income/APR,
# break-even edge cases, fee-tier assumption vs API value,
# OHLCV-failure degradation, degenerate-reserve guard,
# compare-mode ranking, and report source citations.
```

## Screenshots

Rendered from the live runs in `examples/` (Analyst key, 8 Dec 2026):

- Terminal: the planner run on the Orca SOL/USDC pool, report paths
  printed, the fee-tier assumption listed as the only data gap.
- Report (HTML): SOL/USDC key figures — reserve $14,362,221, window
  volume $2,958,394,747, IL −1.56%, fee income $5,150, net +$4,993.
- Compare report: the wrapped-SOL top-3 table with the degenerate
  pumpswap pool's fee model explicitly withheld (reserve $0.0013) and
  the two SOL/USDC pools ranked by net.
- Tests: `python -m unittest discover -s tests -v` — 15 tests, all passing.

The full reports behind these shots are committed under `examples/`.

## Known limitations (stated honestly)

- CoinGecko Onchain does not consistently expose pool fee tiers; when it
  doesn't, the report uses the `--fee-tier` assumption and says so in
  three places (Assumptions, Data gaps, stderr).
- IL is the constant-product, full-range figure — a lower bound for
  concentrated-liquidity positions.
- Fee income assumes constant reserve and full-window presence; a pool
  whose reserve moved a lot inside the window will be less accurate.
- The last daily candle is the in-progress day; figures move slightly
  between runs on the same day.
- Onchain endpoints need an API key; without one they fail and the
  report records the failure instead of guessing.

## License

MIT — see `LICENSE`.

*This tool produces research reports from public data. It is not financial advice.*
