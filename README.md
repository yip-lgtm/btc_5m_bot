# BTC 5m Bot

A dry-run (signal-only) bot for BTC 5-minute up/down prediction markets. It
estimates the probability that the current candle-direction streak continues,
compares that estimate with the market's implied price, and only signals when
the edge is large enough — with volatility, volume, counter-trend and
recent-loss filters, hard risk caps, and automatic settlement tracking of
every signal it fires.

> Educational / experimental project. Not financial advice. This published
> edition cannot place trades: live order execution and all credentials were
> removed. Past signal performance does not guarantee future results.

## How it works

1. **Data** — fetches up to 1,440 BTC 5-minute candles from the OKX public API.
2. **Markov model** — builds a transition matrix over candle-direction streak
   states (e.g. three up candles then one down), counting how often each state
   was followed by an up or down candle.
3. **Filters** — only candles with ATR(14) and volume above fractions of their
   rolling averages enter the matrix, so quiet, noisy periods do not dilute
   the statistics. A signal must also pass current ATR/volume checks,
   a counter-trend check, and a recent-loss check.
4. **Edge check** — fetches the next 5-minute market from the Polymarket
   Gamma API and computes edge Δ = p̂ − q, where p̂ is the Markov continuation
   probability and q is the market's implied price. No edge, no signal.
5. **Risk caps** — small maximum position, a daily loss limit, direction-aware
   sizing (the historically weaker direction gets half size), and an
   automatic pause after consecutive losses.
6. **Settlement tracking** — every signal is logged and later settled against
   the actual market outcome, producing cumulative win rate and PnL by
   direction. If no signal fires for a long time, thresholds relax gradually
   within fixed floors.

## What's in this repo

- `btc_5m_bot.py` — sanitized dry-run edition of the bot. Telegram settings
  are read from environment variables; see `.env.example`.
- `run_btc_5m_loop.sh` — runs one cycle every 81 seconds.
- `project-story.md` — the competition write-up (problem, method, challenges,
  disclosures).
- `.env.example` — configuration template. Never commit a real `.env`.

## Run it

```bash
cp .env.example .env   # fill in your own Telegram token and chat ID
python3 btc_5m_bot.py  # one cycle
./run_btc_5m_loop.sh   # continuous loop
```

Signals are printed and, if Telegram is configured, sent as alerts for manual
review. The bot places no orders.

## Backtest (walk-forward, Nov 10 – Dec 25, 2026)
Walk-forward backtest of the exact signal logic the exact signal logic on 13,000 OKX BTC-USDT 5-minute candles: each signal used only the previous 1,440 candles to build its Markov matrix, with the bot's live parameters (state window 4, ATR multiplier 0.8, volume multiplier 0.6, minimum probability 0.50, minimum edge 0.005, UP $0.50 / DOWN $1.50 sizing, counter-trend and recent-loss filters). Historical Polymarket implied prices are not available, so entry price q is modelled at three levels. Dynamic threshold relaxation was not simulated.

| Entry price q | Signals | Win rate | PnL | Max drawdown |
|---|---:|---:|---:|---:|
| 0.50 | 446 | 50.9% | +$10.00 | $20.00 |
| 0.52 | 446 | 50.9% | −$8.50 | $21.31 |
| 0.55 | 446 | 50.9% | −$33.73 | $35.23 |

The honest read: average predicted probability was 0.616 but realised win rate was 50.9% — the model is badly overconfident, and after any realistic spread the edge disappears. That calibration failure is exactly why the bot runs in dry-run mode and why the next step is calibration reporting before any live use. Reproduce with `python3 backtest_btc_5m.py` (public OKX data, no key needed); results in `backtest-results.json`.

## Disclosures

- The original bot is the author's pre-existing personal research.
- Built for the Global FinTech Innovation Challenge 2026: this sanitized
  public edition (live execution and hardcoded credentials removed), the
  runner script cleanup, and the write-up.
- AI tools assisted with code, analysis and writing; methods were reviewed
  by the author.
- No real account balances, credentials or private financial information are
  included.
