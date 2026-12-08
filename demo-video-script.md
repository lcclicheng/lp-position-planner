# Demo Video Script — LP Position Planner (≤ 3 minutes)

Record screen + voiceover (or captions). Total target: **~2:00**.
Show the terminal and the generated HTML reports only — no slides.

## Scene 1 — The LP's blind spot (0:00–0:25)
- **Screen:** A Solana pool page (Orca / GeckoTerminal), cursor circling the "APR" figure and the reserve number.
- **VO:** "Every liquidity provider sees the same headline: a big APR number. What it hides is the other half of the trade — while you were earning fees, the price moved, and impermanent loss quietly took its cut. Was the position actually worth it? For most pools, nobody can tell you — the volume history and the price history never appear on the same page."
- **VO:** "So I built a planner that puts them on the same page, from the pool's real trading record."

## Scene 2 — One pool, full picture (0:25–1:05)
- **Screen:** Terminal. Type live:
  `PYTHONPATH=src python -m lp_planner --pool Czfq3xZZDmsdGdUyrNLtRhGc47cXcZtLG4crryfu44zE --size 10000 --days 30 --out out`
- **VO:** "Give it a Solana pool address and a position size — ten thousand dollars, thirty days. It pulls the pool's reserves and a month of daily candles from CoinGecko's Onchain API — for the base token and the quote token, so the price ratio is the pair's real relative move."
- **Screen:** Open `out/report-pool-Czfq3xZZ.html`; scroll the key figures table and "The math" section.
- **VO:** "Here is the top SOL/USDC pool on Orca. SOL fell from eighty-six to sixty dollars — impermanent loss, minus one point six percent, a hundred fifty-six dollars. But the pool traded almost three billion dollars in that window, and a ten-thousand-dollar position's share of the fees comes to about five thousand one hundred fifty. Net: plus four thousand nine hundred ninety-three — and every figure names the endpoint it came from, with the formulas written out."

## Scene 3 — Compare mode, and the honesty guard (1:05–1:40)
- **Screen:** Terminal. Type live:
  `PYTHONPATH=src python -m lp_planner --token So11111111111111111111111111111111111111112 --size 10000 --out out`
- **Screen:** Open the compare report; show the ranked table, then the QRL/SOL pool detail and its Data gaps note.
- **VO:** "Give it a token instead, and it ranks that token's top three Solana pools by net. And watch what it refuses to do: the top pool by volume is a two-day-old pumpswap pool whose reported reserve is a tenth of a cent. A naive tool would divide by that reserve and promise you billions in fees. This one withholds the fee model, says exactly why, and ranks the two real SOL/USDC pools instead."

## Scene 4 — Assumptions out loud (1:40–1:55)
- **Screen:** Scroll to the Assumptions and Data gaps sections.
- **VO:** "Same honesty everywhere: CoinGecko doesn't expose this pool's fee tier, so the report uses a quarter-percent assumption — and labels it an assumption in three places. The impermanent-loss figure is the constant-product lower bound, and the report says that too."

## Scene 5 — Close (1:55–2:10)
- **Screen:** README on GitHub; the "How CoinGecko API is used" and "How Solana is used" sections.
- **VO:** "LP Position Planner: real CoinGecko Onchain volume and price history, fees versus impermanent loss, math shown, gaps admitted. Code, tests and live example reports are in the repo. It's a research tool, not financial advice — thanks for watching."

## Recording checklist
- [ ] Terminal font large; fresh shell; repo cloned per README Quick start
- [ ] `.env` with the Analyst key in place before recording (never show `.env` on screen); pre-run both commands once so rate-limit retries don't eat recording time, then re-run live on camera
- [ ] If SOL's price has moved a lot since 8 Dec, update the Scene 2 numbers from a fresh run before recording
- [ ] Export ≤ 3:00, upload unlisted/public to YouTube or Loom; paste the link into README.md and submission-copy.md
