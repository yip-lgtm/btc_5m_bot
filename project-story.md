## Inspiration
Five-minute BTC up/down markets move fast and are priced by the crowd in real time. I wanted to know whether simple, explainable statistics — how often a candle-direction streak has historically continued — could disagree with the market price often enough to matter, and to build a system that only speaks up when that disagreement is real. Just as important: a bot that fires constantly is a liability, so the project is as much about filters, risk caps and honest self-tracking as it is about prediction.

## What it does
BTC 5m Bot is a dry-run (signal-only) bot for BTC 5-minute up/down prediction markets:

1. Fetches up to 1,440 BTC 5-minute candles from the OKX public API.
2. Builds a Markov transition matrix over candle-direction streak states, using only candles whose ATR(14) and volume clear fractions of their rolling averages, so quiet noise does not dilute the statistics.
3. Fetches the next 5-minute market from the Polymarket Gamma API and computes edge Δ = p̂ − q, where p̂ is the Markov continuation probability and q is the market's implied price.
4. Signals only when probability, edge, ATR and volume checks all pass, plus counter-trend and recent-loss filters that veto signals fighting a strong move or repeating a losing direction.
5. Applies hard risk caps: small maximum position, direction-aware sizing (the historically weaker direction gets half size), a daily loss limit, and an automatic pause after consecutive losses.
6. Logs every signal and settles it against the actual market outcome, tracking cumulative win rate and PnL by direction, with Telegram alerts for manual review. If no signal fires for a long time, thresholds relax gradually within fixed floors.

The published edition cannot place trades: live order execution and all credentials were removed, and Telegram settings are read from environment variables.

## How we built it
- Python (asyncio, urllib) with no heavy dependencies: OKX public candles API for market data, Polymarket Gamma API for implied prices, Telegram Bot API for alerts.
- The Markov state is the recent streak pattern; transition counts are rebuilt each cycle from filtered history, so the model adapts as the regime changes instead of freezing yesterday's statistics.
- Settlement is asynchronous: pending signals are checked after their window closes and marked win/loss from the market's final prices, with expired/archived handling for markets that disappear from the API.
- State, configuration and relaxation progress persist to disk so restarts do not reset the bot's memory or its risk counters.

**Disclosures:** the original bot is my pre-existing personal research. Built for this competition: the sanitized public edition (live order execution, wallet/private-key handling and hardcoded credentials removed), the runner script cleanup, and this write-up. AI tools assisted with code, analysis and writing; I reviewed the methods and can explain them. No real account balances, credentials or private financial information are included. This is an educational/experimental project, not financial advice; past signal performance does not guarantee future results.

## Backtest (walk-forward, Nov 10 – Dec 25, 2026)
I backtested the exact signal logic on 13,000 OKX BTC-USDT 5-minute candles: each signal used only the previous 1,440 candles to build its Markov matrix, with the bot's live parameters (state window 4, ATR multiplier 0.8, volume multiplier 0.6, minimum probability 0.50, minimum edge 0.005, UP $0.50 / DOWN $1.50 sizing, counter-trend and recent-loss filters). Historical Polymarket implied prices are not available, so entry price q is modelled at three levels. Dynamic threshold relaxation was not simulated.

| Entry price q | Signals | Win rate | PnL | Max drawdown |
|---|---:|---:|---:|---:|
| 0.50 | 446 | 50.9% | +$10.00 | $20.00 |
| 0.52 | 446 | 50.9% | −$8.50 | $21.31 |
| 0.55 | 446 | 50.9% | −$33.73 | $35.23 |

The honest read: average predicted probability was 0.616 but realised win rate was 50.9% — the model is badly overconfident, and after any realistic spread the edge disappears. That calibration failure is exactly why the bot runs in dry-run mode and why the next step is calibration reporting before any live use. The backtest script and results are in the repo so anyone can reproduce this.

## Challenges we ran into
- **Noise vs signal:** unfiltered streak statistics are dominated by quiet periods. ATR and volume filtering helped, but thresholds that are too strict mean the bot never speaks — hence gradual relaxation with hard floors.
- **The market is usually right:** implied prices already contain the crowd's information, so genuine edge is rare and small. The edge threshold is the whole game; lowering it to force signals destroys the point.
- **Asymmetry by direction:** up and down signals historically performed differently, so sizing and loss filters are direction-aware rather than one-size-fits-all.
- **Operational reality:** markets expire, APIs drop old slugs, and processes restart. Settlement, persistence and duplicate-signal checks took as much work as the model itself.
- **Secrets hygiene:** an earlier private version hardcoded credentials. The public edition reads everything from environment variables, and any exposed credential must be treated as compromised and rotated — a lesson learned the hard way.

## Accomplishments that we're proud of
- A complete loop — data, model, filters, edge check, risk caps, alerts, settlement, self-tracking — in one explainable Python file.
- The bot knows when to stay silent: most cycles end with a reasoned "no signal", not a forced trade.
- Every signal is settled and scored, so performance claims come from the bot's own log, not cherry-picked screenshots.

## What we learned
Prediction is the easy part; discipline is the product. Filters, position caps, loss pauses and honest settlement tracking matter more than a cleverer model, and a probability estimate is only useful when compared against the price you would actually pay.

## What's next for BTC 5m Bot
- Longer shadow-mode evaluation with calibration reporting (does p̂ = 0.6 actually win 60% of the time?).
- Richer context features (volatility regime, session, funding) with hierarchical smoothing instead of hard state splitting.
- A small dashboard for signal history, calibration and filter pass rates.
- Stricter relaxation policy: evidence-based floors instead of time-based easing.
