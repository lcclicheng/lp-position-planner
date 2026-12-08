# LP Position Report — SOL / USDC

- Pool address (Solana): `Czfq3xZZDmsdGdUyrNLtRhGc47cXcZtLG4crryfu44zE`
- Generated: 2026-12-08 12:08 UTC
- Data attribution: CoinGecko API (https://www.coingecko.com/en/api)

## Pool analysis

| Metric | Value | Source endpoint |
|---|---|---|
| Pool | SOL / USDC | `GET /onchain/networks/solana/pools/Czfq3xZZDmsdGdUyrNLtRhGc47cXcZtLG4crryfu44zE` |
| DEX | orca | `GET /onchain/networks/solana/pools/Czfq3xZZDmsdGdUyrNLtRhGc47cXcZtLG4crryfu44zE` |
| Pool reserve (USD) | $14,362,221 | `GET /onchain/networks/solana/pools/Czfq3xZZDmsdGdUyrNLtRhGc47cXcZtLG4crryfu44zE` |
| Pool 24h volume (USD) | $76,285,516 | `GET /onchain/networks/solana/pools/Czfq3xZZDmsdGdUyrNLtRhGc47cXcZtLG4crryfu44zE` |
| Total volume over window (USD, 31 daily candles) | $2,958,394,747 | `GET /onchain/networks/solana/pools/Czfq3xZZDmsdGdUyrNLtRhGc47cXcZtLG4crryfu44zE/ohlcv/day?token=base&currency=usd` |
| Base price at window start (USD) | $86.34 | `GET /onchain/networks/solana/pools/Czfq3xZZDmsdGdUyrNLtRhGc47cXcZtLG4crryfu44zE/ohlcv/day?token=base&currency=usd` |
| Base price at window end (USD) | $60.40 | `GET /onchain/networks/solana/pools/Czfq3xZZDmsdGdUyrNLtRhGc47cXcZtLG4crryfu44zE/ohlcv/day?token=base&currency=usd` |
| Price ratio r (base vs quote, computed) | 0.7005 | `GET /onchain/networks/solana/pools/Czfq3xZZDmsdGdUyrNLtRhGc47cXcZtLG4crryfu44zE/ohlcv/day (base and quote closes, computed)` |
| Impermanent loss (computed) | -1.56% ($-156.38 on the position) | `IL = 2*sqrt(r)/(1+r) - 1 (constant-product model)` |
| Estimated fee income over window (computed) | $5,150 | `sum(daily volume) x fee tier x (position / reserve)` |
| Estimated fee APR on position (computed) | 626.54% | `fee income / position x 365 / window days` |
| Net (fees + IL, computed) | $4,993 | `fee income + IL x position size` |
| Break-even at observed volume (computed) | 0.9 days | `|IL| / average daily fee income` |

### Assumptions

- Hypothetical position size: $10,000 (user-supplied input).
- Lookback window requested: 30 days.
- Fee tier used: 0.25% — source: user-supplied assumption (CoinGecko Onchain does not expose this pool's fee tier).
- Pool model: constant-product AMM (x * y = k), position spread over the full price range. For concentrated-liquidity pools (Orca Whirlpools, Raydium CLMM, Meteora DLMM) real IL for a narrow range is larger, so the IL figure here is a lower bound.
- Fee income assumes the position was present for the whole window, earns the share (position size / pool reserve) of all pool fees, and the pool reserve stayed roughly constant.
- Window actually used: 31 daily candles, 2026-11-08 to 2026-12-08 (UTC).

## The math

- Price ratio: r = (base end / base start) / (quote end / quote start) = 0.7005
- Impermanent loss: IL = 2*sqrt(r)/(1+r) - 1 = -1.56%; on a $10,000 position that is $-156.38.
- Fee income = sum(daily volume) x fee tier x (position / reserve) = $2,958,394,747 x 0.25% x ($10,000 / $14,362,221) = $5,150.
- Fee APR = fee income / position x 365 / window days = 626.54%.
- Net = fee income + IL x position = $4,993. Break-even: 0.9 days.

## Data gaps

- Fee tier not exposed by the CoinGecko Onchain pool response; using the user-supplied assumption of 0.25% — see Assumptions.

---

This report is generated automatically from public API data for research purposes only. It is **not financial advice**. Past volume and price movement do not predict future fees or impermanent loss. Verify every figure against the cited source before acting.
