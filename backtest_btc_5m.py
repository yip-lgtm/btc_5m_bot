#!/usr/bin/env python3
"""Walk-forward backtest of the BTC 5m Markov signal logic.

Faithful to btc_5m_bot.py parameters (STATE_WINDOW=4, ATR_MULT=0.8,
VOL_MULT=0.6, MIN_PROB=0.50, MIN_EDGE=0.005, direction sizing UP $0.50 /
DOWN $1.50, recent-loss and counter-trend filters), with two unavoidable
approximations, stated openly:
  1. Historical Polymarket implied prices are unavailable, so entry price q
     is modelled at 0.50 / 0.52 / 0.55 sensitivity levels.
  2. Dynamic threshold relaxation is not simulated.
Data: OKX public BTC-USDT 5m candles (no API key). No orders are placed.
"""
import json, time, urllib.request, statistics

STATE_WINDOW, ATR_MULT, VOL_MULT = 4, 0.8, 0.6
MIN_PROB, MIN_EDGE = 0.50, 0.005
TRAIN = 1440          # candles the live bot fetches each cycle
TARGET = 12960        # ~45 days of 5m candles

def fetch():
    candles, after = [], None
    while len(candles) < TARGET:
        url = 'https://www.okx.com/api/v5/market/history-candles?instId=BTC-USDT&bar=5m&limit=100'
        if after:
            url += f'&after={after}'
        req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
        with urllib.request.urlopen(req, timeout=20) as r:
            data = json.loads(r.read().decode()).get('data', [])
        if not data:
            break
        candles.extend(data)
        after = data[-1][0]
        time.sleep(0.15)
    candles.reverse()
    # [ts, open, high, low, close, vol, ...]
    return [(int(c[0]), float(c[1]), float(c[2]), float(c[3]), float(c[4]), float(c[5]))
            for c in candles]

def atr(kl, i, period=14):
    if i < period:
        return 0.0
    trs = []
    for j in range(1, period + 1):
        h, l, pc = kl[i-j+1][2], kl[i-j+1][3], kl[i-j][4]
        trs.append(max(h-l, abs(h-pc), abs(l-pc)))
    return sum(trs)/len(trs)

def run(kl):
    dirs = ['UP' if k[4] > k[1] else 'DOWN' for k in kl]
    streaks, cur = [], 1
    for i, d in enumerate(dirs):
        if i == 0:
            streaks.append(1)
        elif dirs[i-1] == d:
            cur += 1; streaks.append(cur)
        else:
            cur = 1; streaks.append(1)
    atrs = [atr(kl, i) for i in range(len(kl))]
    # Precompute per-candle filter flags and states, then slide transition
    # counts over the training window (approximation: filter averages are
    # taken at each historical candle instead of at signal time).
    atr_avg_at = [statistics.mean([atrs[j] for j in range(max(0,i-20), i) if atrs[j] > 0] or [50]) for i in range(len(kl))]
    vol_avg_at = [statistics.mean([kl[j][5] for j in range(max(0,i-20), i)] or [1]) for i in range(len(kl))]
    state_at = [''.join(str(x) for x in streaks[j-STATE_WINDOW:j]) if j >= STATE_WINDOW else None
                for j in range(len(kl))]
    filt = [atrs[j] > atr_avg_at[j] * ATR_MULT and kl[j][5] > vol_avg_at[j] * VOL_MULT
            for j in range(len(kl))]
    trans = {}
    def add(j, delta):
        if j < STATE_WINDOW or j + 1 >= len(kl) or not filt[j]:
            return
        c = trans.setdefault(state_at[j], {'UP': 0, 'DOWN': 0})
        c[dirs[j+1]] += delta
    for j in range(0, TRAIN):
        add(j, +1)
    signals = []
    recent = []
    for i in range(TRAIN, len(kl) - 1):
        # training transitions are j in [i-TRAIN, i-1] with j+1 <= i
        state = ''.join(str(x) for x in streaks[i-STATE_WINDOW+1:i+1])
        last_dir = dirs[i]
        counts = trans.get(state)
        if not counts or sum(counts.values()) <= 0:
            p, n = 0.5, 0
        else:
            total = sum(counts.values())
            p, n = counts[last_dir] / total, total
        edge = p - 0.50
        atr_avg, vol_avg = atr_avg_at[i], vol_avg_at[i]
        ok = (atrs[i] > atr_avg * ATR_MULT and kl[i][5] > vol_avg * VOL_MULT
              and p >= MIN_PROB and edge >= MIN_EDGE)
        if ok:
            recent_dirs = dirs[i-4:i+1]
            if last_dir == 'UP' and all(d == 'DOWN' for d in recent_dirs): ok = False
            if last_dir == 'DOWN' and all(d == 'UP' for d in recent_dirs): ok = False
            losses = sum(1 for d, r in recent[-8:] if d == last_dir and r == 'LOSS')
            if losses >= 4: ok = False
        if ok:
            outcome = dirs[i+1]
            result = 'WIN' if outcome == last_dir else 'LOSS'
            size = 0.50 if last_dir == 'UP' else 1.50
            signals.append({'ts': kl[i][0], 'dir': last_dir, 'p': round(p, 4),
                            'n': n, 'result': result, 'size': size})
            recent.append((last_dir, result))
        # slide window: drop j=i-TRAIN, add j=i (transition i -> i+1 becomes
        # known only after candle i+1, so add it for the next iteration
        # where it satisfies j+1 <= i+1)
        add(i - TRAIN, -1)
        add(i, +1)
    return signals

def summarise(signals, q):
    if not signals:
        return {'q': q, 'signals': 0}
    wins = [s for s in signals if s['result'] == 'WIN']
    pnl = sum(s['size'] * ((1-q)/q) if s['result'] == 'WIN' else -s['size'] for s in signals)
    equity, peak, maxdd = 0.0, 0.0, 0.0
    for s in signals:
        equity += s['size'] * ((1-q)/q) if s['result'] == 'WIN' else -s['size']
        peak = max(peak, equity); maxdd = max(maxdd, peak - equity)
    by_dir = {}
    for d in ('UP', 'DOWN'):
        sub = [s for s in signals if s['dir'] == d]
        if sub:
            by_dir[d] = {'signals': len(sub),
                         'win_rate': round(sum(1 for s in sub if s['result']=='WIN')/len(sub), 4)}
    return {'q': q, 'signals': len(signals), 'wins': len(wins),
            'win_rate': round(len(wins)/len(signals), 4),
            'pnl_usd': round(pnl, 2), 'max_drawdown_usd': round(maxdd, 2),
            'avg_p': round(statistics.mean(s['p'] for s in signals), 4),
            'by_direction': by_dir}

if __name__ == '__main__':
    kl = fetch()
    from datetime import datetime, timezone
    fmt = lambda ts: datetime.fromtimestamp(ts/1000, timezone.utc).isoformat()
    signals = run(kl)
    out = {'candles': len(kl), 'from': fmt(kl[0][0]), 'to': fmt(kl[-1][0]),
           'train_window': TRAIN, 'params': {'STATE_WINDOW': STATE_WINDOW,
           'ATR_MULT': ATR_MULT, 'VOL_MULT': VOL_MULT, 'MIN_PROB': MIN_PROB,
           'MIN_EDGE': MIN_EDGE},
           'results': [summarise(signals, q) for q in (0.50, 0.52, 0.55)]}
    print(json.dumps(out, indent=2))
    with open('backtest-results.json', 'w') as f:
        json.dump(out, f, indent=2)
    with open('backtest-signals.json', 'w') as f:
        json.dump(signals, f)
