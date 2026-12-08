"""Render LP planner reports as Markdown and standalone HTML.

Every key figure is followed by the endpoint that produced it.
Unavailable data is stated explicitly — never estimated silently.
"""
from __future__ import annotations

import html
from datetime import datetime, timezone

DISCLAIMER = ("This report is generated automatically from public API data "
              "for research purposes only. It is **not financial advice**. "
              "Past volume and price movement do not predict future fees "
              "or impermanent loss. Verify every figure against the cited "
              "source before acting.")

ATTRIBUTION = "Data attribution: CoinGecko API (https://www.coingecko.com/en/api)"


def _now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")


def _usd(v) -> str:
    if v is None:
        return "unavailable"
    try:
        f = float(v)
    except (TypeError, ValueError):
        return "unavailable"
    if f != 0 and abs(f) < 0.01:
        return "$" + f"{f:.8f}".rstrip("0")
    return f"${f:,.2f}" if abs(f) < 1000 else f"${f:,.0f}"


def _pct(v) -> str:
    return "unavailable" if v is None else f"{float(v):.2f}%"


def _assumptions(res: dict, size: float, days: int) -> list:
    lines = [
        f"- Hypothetical position size: {_usd(size)} (user-supplied input).",
        f"- Lookback window requested: {days} days.",
        f"- Fee tier used: {res.get('fee_tier_pct', 'unavailable')}% — source: {res.get('fee_tier_source', 'unknown')}.",
        "- Pool model: constant-product AMM (x * y = k), position spread over the full price range. For concentrated-liquidity pools (Orca Whirlpools, Raydium CLMM, Meteora DLMM) real IL for a narrow range is larger, so the IL figure here is a lower bound.",
        "- Fee income assumes the position was present for the whole window, earns the share (position size / pool reserve) of all pool fees, and the pool reserve stayed roughly constant.",
    ]
    w = res.get("window")
    if w:
        lines.append(f"- Window actually used: {w['candles']} daily candles, {w['start']} to {w['end']} (UTC).")
    return lines


def _math_section(res: dict, size: float) -> list:
    lines = ["", "## The math", ""]
    if res.get("r") is not None:
        lines.append(f"- Price ratio: r = (base end / base start) / (quote end / quote start) = {res['r']:.4f}")
        lines.append(f"- Impermanent loss: IL = 2*sqrt(r)/(1+r) - 1 = {_pct(res.get('il_pct'))}; on a {_usd(size)} position that is {_usd(res.get('il_usd'))}.")
    else:
        lines.append("- Impermanent loss: unavailable (no usable price history — see Data gaps).")
    if res.get("fees_usd") is not None:
        lines.append(f"- Fee income = sum(daily volume) x fee tier x (position / reserve) = {_usd(res.get('total_volume_usd'))} x {res.get('fee_tier_pct')}% x ({_usd(size)} / {_usd(res.get('reserve_usd'))}) = {_usd(res.get('fees_usd'))}.")
        lines.append(f"- Fee APR = fee income / position x 365 / window days = {_pct(res.get('fee_apr_pct'))}.")
    else:
        lines.append("- Fee income: unavailable (missing volume or reserve — see Data gaps).")
    if res.get("net_usd") is not None:
        be = res.get("breakeven_days")
        be_txt = ("no IL to offset" if be == 0.0 else
                  ("never at the observed volume" if be is None else f"{be:.1f} days"))
        lines.append(f"- Net = fee income + IL x position = {_usd(res.get('net_usd'))}. Break-even: {be_txt}.")
    return lines


def _pool_block(res: dict, size: float, days: int, heading: str) -> list:
    lines = [f"## {heading}", ""]
    if res.get("items"):
        lines += ["| Metric | Value | Source endpoint |", "|---|---|---|"]
        for it in res["items"]:
            lines.append(f"| {it['label']} | {it['value']} | `{it['source']}` |")
    else:
        lines.append("Pool data unavailable (see Data gaps).")
    lines += ["", "### Assumptions", ""]
    lines += _assumptions(res, size, days)
    lines += _math_section(res, size)
    return lines


def render_single_markdown(res: dict, size: float, days: int) -> str:
    name = res.get("name") or res["pool_address"]
    lines = [
        f"# LP Position Report — {name}",
        "",
        f"- Pool address (Solana): `{res['pool_address']}`",
        f"- Generated: {_now()}",
        f"- {ATTRIBUTION}",
        "",
    ]
    lines += _pool_block(res, size, days, "Pool analysis")
    lines += ["", "## Data gaps", ""]
    if res.get("errors"):
        for e in res["errors"]:
            lines.append(f"- {e}")
    else:
        lines.append("- None: every planned endpoint returned data.")
    lines += ["", "---", "", DISCLAIMER, ""]
    return "\n".join(lines)


def render_compare_markdown(cmp: dict, size: float, days: int,
                            fee_tier_pct: float) -> str:
    tname = cmp.get("token_name") or cmp["token"]
    tsym = f" ({cmp['token_symbol']})" if cmp.get("token_symbol") else ""
    lines = [
        f"# LP Pool Comparison — {tname}{tsym}",
        "",
        f"- Token mint (Solana): `{cmp['token']}`",
        f"- Hypothetical position per pool: {_usd(size)}; window: {days} days; fee tier assumption where needed: {fee_tier_pct}%",
        f"- Generated: {_now()}",
        f"- {ATTRIBUTION}",
        "",
        "## Comparison (ranked by net, best first)",
        "",
        "| Pool | DEX | Reserve (USD) | Volume in window (USD) | Fee APR | IL | Net (USD) |",
        "|---|---|---|---|---|---|---|",
    ]
    ranked = sorted(cmp.get("pools", []),
                    key=lambda p: (p.get("net_usd") is not None, p.get("net_usd") or 0),
                    reverse=True)
    for p in ranked:
        lines.append(
            f"| {p.get('name') or p['pool_address']} | {p.get('dex') or 'unavailable'} | "
            f"{_usd(p.get('reserve_usd'))} | {_usd(p.get('total_volume_usd'))} | "
            f"{_pct(p.get('fee_apr_pct'))} | {_pct(p.get('il_pct'))} | {_usd(p.get('net_usd'))} |")
    lines += ["", "## Verdict", "", cmp.get("verdict", "unavailable"), ""]
    for i, p in enumerate(ranked, 1):
        lines += _pool_block(p, size, days,
                             f"Pool detail {i} — {p.get('name') or p['pool_address']}")
    lines += ["", "## Data gaps", ""]
    gaps = list(cmp.get("errors", []))
    for p in cmp.get("pools", []):
        for e in p.get("errors", []):
            gaps.append(f"[{p.get('name') or p['pool_address']}] {e}")
    if gaps:
        for g in gaps:
            lines.append(f"- {g}")
    else:
        lines.append("- None: every planned endpoint returned data.")
    lines += ["", "---", "", DISCLAIMER, ""]
    return "\n".join(lines)


def render_html(markdown_text: str, title: str) -> str:
    # Minimal, dependency-free Markdown -> HTML for the subset we emit
    # (same approach as the sibling token-dd-agent memo renderer).
    body, in_table = [], False
    for line in markdown_text.splitlines():
        s = line.strip()
        if s.startswith("|") and s.endswith("|"):
            cells = [c.strip() for c in s.strip("|").split("|")]
            if all(set(c) <= set("-: ") for c in cells):
                continue
            tag = "th" if not in_table else "td"
            if not in_table:
                body.append("<table>"); in_table = True
            body.append("<tr>" + "".join(f"<{tag}>{html.escape(c)}</{tag}>" for c in cells) + "</tr>")
            continue
        if in_table:
            body.append("</table>"); in_table = False
        if s.startswith("# "):
            body.append(f"<h1>{html.escape(s[2:])}</h1>")
        elif s.startswith("## "):
            body.append(f"<h2>{html.escape(s[3:])}</h2>")
        elif s.startswith("### "):
            body.append(f"<h3>{html.escape(s[4:])}</h3>")
        elif s.startswith("- "):
            body.append(f"<p>• {html.escape(s[2:])}</p>")
        elif s in ("", "---"):
            continue
        else:
            body.append(f"<p>{html.escape(s)}</p>")
    if in_table:
        body.append("</table>")
    css = ("body{font-family:system-ui,sans-serif;max-width:860px;margin:2rem auto;padding:0 1rem}"
           "table{border-collapse:collapse}td,th{border:1px solid #ccc;padding:4px 8px;text-align:left}")
    return ("<!doctype html><html lang='en'><head><meta charset='utf-8'>"
            f"<title>{html.escape(title)}</title>"
            f"<style>{css}</style></head><body>" + "\n".join(body) + "</body></html>\n")
