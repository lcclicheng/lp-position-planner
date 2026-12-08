# Superteam Earn Submission Copy — Long Tail (Trading & Financial Markets track)

Copy-paste into the submission form. Replace the bracketed placeholders.

## Project name
LP Position Planner

## Team / contact
- Builder: Ernest Li
- X handle: [@rillvela](https://x.com/rillvela)
- GitHub repo: https://github.com/lcclicheng/lp-position-planner
- Live demo: the repo itself (CLI tool) + live example reports in `examples/`; demo video: https://www.youtube.com/watch?v=GZz3VNREziw

## One-line description
A planner that tells a Solana LP whether a pool position is worth it — estimated fee income versus impermanent loss, computed from the pool's real CoinGecko Onchain volume and price history, with every figure cited to its endpoint and every formula shown.

## Description
Liquidity providers usually decide with two numbers they cannot see at the same time: what a pool actually earned in fees, and what impermanent loss the same period's price move actually cost. The LP Position Planner puts both on one page. Give it a Solana pool address and a hypothetical position size, and it pulls the pool's reserve, its daily OHLCV history for the base and quote tokens (CoinGecko Onchain API), computes the relative price ratio r, impermanent loss via the constant-product formula 2·√r/(1+r) − 1 (stated as a lower bound for concentrated-liquidity pools), fee income as total window volume × fee tier × the position's share of pool reserve, the fee APR, the net, and the break-even time at the observed volume. In compare mode it runs the same analysis on a token's top 3 Solana pools and ranks them with a plain-language verdict. The tool is honest about what it does not know: CoinGecko Onchain does not consistently expose fee tiers, so the fee tier is an explicit, printed assumption unless the API provides one; a pool whose reported reserve is smaller than the position gets its fee model withheld rather than extrapolated (this fires on real data — a two-day-old pumpswap pool in the wrapped-SOL top-3 reported a $0.0013 reserve); every endpoint failure lands in a Data gaps section. Verified live on the top Orca SOL/USDC pool: over the 30 days to 8 Dec 2026, SOL fell $86.34 → $60.40 (IL −1.56%, −$156 on $10,000) while the pool's $2.96B of volume would have paid the position an estimated $5,150 in fees — net +$4,993, break-even 0.9 days. An independent recomputation from the raw API responses reproduced the figures. The project includes 15 offline unit tests with mock API responses.

## How CoinGecko API is used
CoinGecko's Onchain API is the data core: `GET /onchain/networks/solana/pools/{pool_address}` for the pool snapshot (reserve, 24h volume, DEX, token prices); `GET /onchain/networks/solana/pools/{pool_address}/ohlcv/day` twice — `token=base` for base-token USD closes and USD volume, `token=quote` for quote-token USD closes, so the price ratio is the pair's relative move, not a USD move; and in compare mode `GET /onchain/networks/solana/tokens/{mint}` plus `…/pools?sort=h24_volume_usd_desc` to find the token's top pools. The client supports both the Demo base (`api.coingecko.com`) and the Pro/Analyst base (`pro-api.coingecko.com`) via environment variables, retries with backoff, and attributes all data to CoinGecko in every report.

## How Solana is used
The objects under analysis are Solana onchain objects: DEX pool accounts on Orca, Raydium, Meteora and others, addressed by their Solana pool addresses, and tokens by their Solana mint addresses, all on the `solana` network of the CoinGecko Onchain API. Reserves, volumes and candle history are the pools' real onchain trading record; the fee and impermanent-loss figures are computed from that record.

## What was built during the hackathon
The entire project — client, math module, planner, report renderer, CLI, tests, docs — was written from scratch during the Long Tail build window (from 1 Dec 2026) for the Trading & Financial Markets track. It is a separate, new project from the Token Due-Diligence Agent entered in the AI Agents track of the same hackathon (one project, one track, as the rules require); only general engineering patterns (env-based key handling, source-cited reports, explicit data gaps) carry over.

## Anything else
Research tool only — every report carries a "not financial advice" note and a reminder that past volume and price movement do not predict future fees or IL. MIT licensed.
