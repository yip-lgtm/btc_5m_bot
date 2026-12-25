# Drawdown Guardian

A risk guardrail for retail and prop-firm traders, built around one idea:
**most blow-ups are concentration accidents, not bad predictions.**

Copying one trade across many accounts feels diversified, but one stop-loss
hits every account at once and the weakest drawdown buffer decides survival.
Drawdown Guardian makes that aggregate risk visible before entry, and backs
its "skip" recommendations with evidence instead of hype.

> Educational / experimental project. Not financial advice. Backtest results
> do not guarantee future returns. All demo numbers are simulated; no real
> account data, balances or credentials are included.

## What's in this repo

- `btc_5m_bot.py` — sanitized dry-run (signal-only) edition of the BTC 5m
  Markov signal bot. Live order execution and all credentials removed;
  Telegram settings are read from environment variables (see `.env.example`).
- `demo.html` — anonymized interactive demo: copied-trade concentration
  check (traffic light), consistency check, and the backtest results table.
  Open it in any browser; no build step.
- `project-story.md` — the competition write-up (problem, method, results,
  disclosures).
- `results-chart.png` — net PnL by policy on 11,088 out-of-sample signals.

## Signal engine (case study): BTC 5-minute Markov bot

The guardrail was motivated by a live signal bot the author runs in
**dry-run (signal-only) mode** for BTC 5-minute up/down markets:

- Fetches BTC 5m candles (OKX public API, up to 1,440 candles).
- Builds a Markov transition matrix over candle-direction streak states,
  filtered by ATR(14) and volume versus their rolling averages.
- Compares the model probability p̂ against the prediction market's implied
  price q (Polymarket Gamma API) and only signals when edge Δ = p̂ − q
  clears a minimum threshold, with counter-trend and recent-loss filters.
- Risk caps are hard-coded: small max position, a daily loss limit, and an
  automatic pause after consecutive losses. Signals are logged, settled
  against actual market outcomes, and tracked (win rate / PnL by direction).
- Thresholds relax gradually if no signal fires for a long time — a design
  choice the guardrail research now questions, because relaxing filters to
  force trades is exactly how concentration accidents happen.

The published bot is a sanitized dry-run edition: live order execution,
wallet/private-key handling and all hardcoded credentials were removed before
publication. Secrets belong in environment variables, never in source code.

## Evidence: why skipping is a feature

Walk-forward backtest, 13,859 signals (8 strategies × 4 futures instruments),
evaluation window 11,088 out-of-sample signals, net of $5/trade cost,
$100 nominal risk:

| Policy | Take rate | Net PnL | Max drawdown |
|---|---:|---:|---:|
| Take every signal | 100% | −$56,144 | $57,341 |
| Random skipping (same take rate) | 32.0% | −$17,359 | $19,636 |
| Bandit filter (Thompson sampling) | 32.0% | −$6,371 | $11,403 |
| Greedy + forgetting decay | 26.6% | −$379 | $5,930 |
| Static rule: only 2 proven strategies | 32.4% | +$3,988 | $9,236 |

The bandit cut losses by ~$49.8k versus taking everything and beat random
skipping, but did **not** beat the simple static rule — exploration cost ate
the edge. So the guardian recommends the static rule today and keeps the
bandit in shadow mode until live paper data proves otherwise.

## Disclosures

- Pre-existing work: strategy backtest log, bandit prototype, and the BTC 5m
  signal bot are the author's prior personal research.
- Built for the Global FinTech Innovation Challenge 2026: this sanitized
  public package, the anonymized demo calculator, results chart and write-up.
- AI tools assisted with code, analysis and writing; methods and results
  were reviewed by the author.
