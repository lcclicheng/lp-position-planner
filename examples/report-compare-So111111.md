# LP Pool Comparison — Wrapped SOL (SOL)

- Token mint (Solana): `So11111111111111111111111111111111111111112`
- Hypothetical position per pool: $10,000; window: 30 days; fee tier assumption where needed: 0.25%
- Generated: 2026-12-08 12:09 UTC
- Data attribution: CoinGecko API (https://www.coingecko.com/en/api)

## Comparison (ranked by net, best first)

| Pool | DEX | Reserve (USD) | Volume in window (USD) | Fee APR | IL | Net (USD) |
|---|---|---|---|---|---|---|
| SOL / USDC | orca | $14,368,339 | $2,958,421,887 | 626.28% | -1.61% | $4,987 |
| SOL / USDC | meteora | $3,620,252 | $587,442,980 | 493.56% | -1.60% | $3,897 |
| QRL / SOL | pumpswap | $0.00127978 | $27,957,457 | unavailable | -0.14% | unavailable |

## Verdict

Best of the compared pools: SOL / USDC (orca) — fees covered the observed impermanent loss, net $4,987 on the position over the window. Worst: SOL / USDC (meteora) at $3,897 net.

## Pool detail 1 — SOL / USDC

| Metric | Value | Source endpoint |
|---|---|---|
| Pool | SOL / USDC | `GET /onchain/networks/solana/pools/Czfq3xZZDmsdGdUyrNLtRhGc47cXcZtLG4crryfu44zE` |
| DEX | orca | `GET /onchain/networks/solana/pools/Czfq3xZZDmsdGdUyrNLtRhGc47cXcZtLG4crryfu44zE` |
| Pool reserve (USD) | $14,368,339 | `GET /onchain/networks/solana/pools/Czfq3xZZDmsdGdUyrNLtRhGc47cXcZtLG4crryfu44zE` |
| Pool 24h volume (USD) | $76,321,290 | `GET /onchain/networks/solana/pools/Czfq3xZZDmsdGdUyrNLtRhGc47cXcZtLG4crryfu44zE` |
| Total volume over window (USD, 31 daily candles) | $2,958,421,887 | `GET /onchain/networks/solana/pools/Czfq3xZZDmsdGdUyrNLtRhGc47cXcZtLG4crryfu44zE/ohlcv/day?token=base&currency=usd` |
| Base price at window start (USD) | $86.34 | `GET /onchain/networks/solana/pools/Czfq3xZZDmsdGdUyrNLtRhGc47cXcZtLG4crryfu44zE/ohlcv/day?token=base&currency=usd` |
| Base price at window end (USD) | $60.25 | `GET /onchain/networks/solana/pools/Czfq3xZZDmsdGdUyrNLtRhGc47cXcZtLG4crryfu44zE/ohlcv/day?token=base&currency=usd` |
| Price ratio r (base vs quote, computed) | 0.6971 | `GET /onchain/networks/solana/pools/Czfq3xZZDmsdGdUyrNLtRhGc47cXcZtLG4crryfu44zE/ohlcv/day (base and quote closes, computed)` |
| Impermanent loss (computed) | -1.61% ($-160.63 on the position) | `IL = 2*sqrt(r)/(1+r) - 1 (constant-product model)` |
| Estimated fee income over window (computed) | $5,147 | `sum(daily volume) x fee tier x (position / reserve)` |
| Estimated fee APR on position (computed) | 626.28% | `fee income / position x 365 / window days` |
| Net (fees + IL, computed) | $4,987 | `fee income + IL x position size` |
| Break-even at observed volume (computed) | 0.9 days | `|IL| / average daily fee income` |

### Assumptions

- Hypothetical position size: $10,000 (user-supplied input).
- Lookback window requested: 30 days.
- Fee tier used: 0.25% — source: user-supplied assumption (CoinGecko Onchain does not expose this pool's fee tier).
- Pool model: constant-product AMM (x * y = k), position spread over the full price range. For concentrated-liquidity pools (Orca Whirlpools, Raydium CLMM, Meteora DLMM) real IL for a narrow range is larger, so the IL figure here is a lower bound.
- Fee income assumes the position was present for the whole window, earns the share (position size / pool reserve) of all pool fees, and the pool reserve stayed roughly constant.
- Window actually used: 31 daily candles, 2026-11-08 to 2026-12-08 (UTC).

## The math

- Price ratio: r = (base end / base start) / (quote end / quote start) = 0.6971
- Impermanent loss: IL = 2*sqrt(r)/(1+r) - 1 = -1.61%; on a $10,000 position that is $-160.63.
- Fee income = sum(daily volume) x fee tier x (position / reserve) = $2,958,421,887 x 0.25% x ($10,000 / $14,368,339) = $5,147.
- Fee APR = fee income / position x 365 / window days = 626.28%.
- Net = fee income + IL x position = $4,987. Break-even: 0.9 days.
## Pool detail 2 — SOL / USDC

| Metric | Value | Source endpoint |
|---|---|---|
| Pool | SOL / USDC | `GET /onchain/networks/solana/pools/5rCf1DM8LjKTw4YqhnoLcngyZYeNnQqztScTogYHAS6` |
| DEX | meteora | `GET /onchain/networks/solana/pools/5rCf1DM8LjKTw4YqhnoLcngyZYeNnQqztScTogYHAS6` |
| Pool reserve (USD) | $3,620,252 | `GET /onchain/networks/solana/pools/5rCf1DM8LjKTw4YqhnoLcngyZYeNnQqztScTogYHAS6` |
| Pool 24h volume (USD) | $34,526,852 | `GET /onchain/networks/solana/pools/5rCf1DM8LjKTw4YqhnoLcngyZYeNnQqztScTogYHAS6` |
| Total volume over window (USD, 31 daily candles) | $587,442,980 | `GET /onchain/networks/solana/pools/5rCf1DM8LjKTw4YqhnoLcngyZYeNnQqztScTogYHAS6/ohlcv/day?token=base&currency=usd` |
| Base price at window start (USD) | $86.51 | `GET /onchain/networks/solana/pools/5rCf1DM8LjKTw4YqhnoLcngyZYeNnQqztScTogYHAS6/ohlcv/day?token=base&currency=usd` |
| Base price at window end (USD) | $60.38 | `GET /onchain/networks/solana/pools/5rCf1DM8LjKTw4YqhnoLcngyZYeNnQqztScTogYHAS6/ohlcv/day?token=base&currency=usd` |
| Price ratio r (base vs quote, computed) | 0.6979 | `GET /onchain/networks/solana/pools/5rCf1DM8LjKTw4YqhnoLcngyZYeNnQqztScTogYHAS6/ohlcv/day (base and quote closes, computed)` |
| Impermanent loss (computed) | -1.60% ($-159.53 on the position) | `IL = 2*sqrt(r)/(1+r) - 1 (constant-product model)` |
| Estimated fee income over window (computed) | $4,057 | `sum(daily volume) x fee tier x (position / reserve)` |
| Estimated fee APR on position (computed) | 493.56% | `fee income / position x 365 / window days` |
| Net (fees + IL, computed) | $3,897 | `fee income + IL x position size` |
| Break-even at observed volume (computed) | 1.2 days | `|IL| / average daily fee income` |

### Assumptions

- Hypothetical position size: $10,000 (user-supplied input).
- Lookback window requested: 30 days.
- Fee tier used: 0.25% — source: user-supplied assumption (CoinGecko Onchain does not expose this pool's fee tier).
- Pool model: constant-product AMM (x * y = k), position spread over the full price range. For concentrated-liquidity pools (Orca Whirlpools, Raydium CLMM, Meteora DLMM) real IL for a narrow range is larger, so the IL figure here is a lower bound.
- Fee income assumes the position was present for the whole window, earns the share (position size / pool reserve) of all pool fees, and the pool reserve stayed roughly constant.
- Window actually used: 31 daily candles, 2026-11-08 to 2026-12-08 (UTC).

## The math

- Price ratio: r = (base end / base start) / (quote end / quote start) = 0.6979
- Impermanent loss: IL = 2*sqrt(r)/(1+r) - 1 = -1.60%; on a $10,000 position that is $-159.53.
- Fee income = sum(daily volume) x fee tier x (position / reserve) = $587,442,980 x 0.25% x ($10,000 / $3,620,252) = $4,057.
- Fee APR = fee income / position x 365 / window days = 493.56%.
- Net = fee income + IL x position = $3,897. Break-even: 1.2 days.
## Pool detail 3 — QRL / SOL

| Metric | Value | Source endpoint |
|---|---|---|
| Pool | QRL / SOL | `GET /onchain/networks/solana/pools/FkUatvvWa1SPvRxSvQxfnJJgpiWMPmGe9JyMRjrLVxkH` |
| DEX | pumpswap | `GET /onchain/networks/solana/pools/FkUatvvWa1SPvRxSvQxfnJJgpiWMPmGe9JyMRjrLVxkH` |
| Pool reserve (USD) | $0.00127978 | `GET /onchain/networks/solana/pools/FkUatvvWa1SPvRxSvQxfnJJgpiWMPmGe9JyMRjrLVxkH` |
| Pool 24h volume (USD) | $27,889,077 | `GET /onchain/networks/solana/pools/FkUatvvWa1SPvRxSvQxfnJJgpiWMPmGe9JyMRjrLVxkH` |
| Total volume over window (USD, 2 daily candles) | $27,957,457 | `GET /onchain/networks/solana/pools/FkUatvvWa1SPvRxSvQxfnJJgpiWMPmGe9JyMRjrLVxkH/ohlcv/day?token=base&currency=usd` |
| Base price at window start (USD) | $0.00012829 | `GET /onchain/networks/solana/pools/FkUatvvWa1SPvRxSvQxfnJJgpiWMPmGe9JyMRjrLVxkH/ohlcv/day?token=base&currency=usd` |
| Base price at window end (USD) | $0.00014264 | `GET /onchain/networks/solana/pools/FkUatvvWa1SPvRxSvQxfnJJgpiWMPmGe9JyMRjrLVxkH/ohlcv/day?token=base&currency=usd` |
| Price ratio r (base vs quote, computed) | 1.1135 | `GET /onchain/networks/solana/pools/FkUatvvWa1SPvRxSvQxfnJJgpiWMPmGe9JyMRjrLVxkH/ohlcv/day (base and quote closes, computed)` |
| Impermanent loss (computed) | -0.14% ($-14.43 on the position) | `IL = 2*sqrt(r)/(1+r) - 1 (constant-product model)` |

### Assumptions

- Hypothetical position size: $10,000 (user-supplied input).
- Lookback window requested: 30 days.
- Fee tier used: 0.25% — source: user-supplied assumption (CoinGecko Onchain does not expose this pool's fee tier).
- Pool model: constant-product AMM (x * y = k), position spread over the full price range. For concentrated-liquidity pools (Orca Whirlpools, Raydium CLMM, Meteora DLMM) real IL for a narrow range is larger, so the IL figure here is a lower bound.
- Fee income assumes the position was present for the whole window, earns the share (position size / pool reserve) of all pool fees, and the pool reserve stayed roughly constant.
- Window actually used: 2 daily candles, 2026-12-07 to 2026-12-08 (UTC).

## The math

- Price ratio: r = (base end / base start) / (quote end / quote start) = 1.1135
- Impermanent loss: IL = 2*sqrt(r)/(1+r) - 1 = -0.14%; on a $10,000 position that is $-14.43.
- Fee income: unavailable (missing volume or reserve — see Data gaps).

## Data gaps

- [SOL / USDC] Fee tier not exposed by the CoinGecko Onchain pool response; using the user-supplied assumption of 0.25% — see Assumptions.
- [SOL / USDC] Fee tier not exposed by the CoinGecko Onchain pool response; using the user-supplied assumption of 0.25% — see Assumptions.
- [QRL / SOL] Fee tier not exposed by the CoinGecko Onchain pool response; using the user-supplied assumption of 0.25% — see Assumptions.
- [QRL / SOL] Pool OHLCV history covers only 2 daily candles, fewer than the requested 30-day window (the pool may be younger than the window); all figures describe the shorter window actually returned.
- [QRL / SOL] Pool reserve ($0.00127978) is smaller than the hypothetical position ($10,000): the share-of-liquidity fee model is not meaningful for this pool, so fee income, fee APR and net were not computed.

---

This report is generated automatically from public API data for research purposes only. It is **not financial advice**. Past volume and price movement do not predict future fees or impermanent loss. Verify every figure against the cited source before acting.
