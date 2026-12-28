# Step: Round 6: MS prices through market close (Nov 11). Status: data.  Index: SCRIPTS.md
"""Public Kalshi API (no auth): 1-min candles for SENATEMS-26-D from Nov 4 00:00 ET through Nov 17 00:00 ET
(the market closed 2026-11-11 23:04:39 UTC, so data stops there). Chunks of 4000 minutes per request.
Writes kalshi/candles_SENATEMS-26-D_ext_1m.json and kalshi/ext_pull_log.json (requests, status codes, gaps).
Usage: python3 pull_kalshi_extended.py"""
import json, time, urllib.request, urllib.error
from datetime import datetime, timezone

B = "https://api.elections.kalshi.com/trade-api/v2"
SERIES, TK = "SENATEMS-26", "SENATEMS-26-D"
ts = lambda s: int(datetime.fromisoformat(s).replace(tzinfo=timezone.utc).timestamp())
START, END, CHUNK = ts("2026-11-04T05:00:00"), ts("2026-11-17T05:00:00"), 4000 * 60

def get(path):
    for _ in range(6):
        try:
            with urllib.request.urlopen(B + path, timeout=60) as r:
                return r.status, json.loads(r.read())
        except urllib.error.HTTPError as e:
            if e.code == 429:
                time.sleep(float(e.headers.get("x-ratelimit-reset", 3)) + 0.3); continue
            return e.code, e.read()[:300].decode("utf-8", "replace")
    return 429, "gave up after retries"

log, allc, a = [], [], START
while a < END:
    b = min(END, a + CHUNK)
    path = f"/series/{SERIES}/markets/{TK}/candlesticks?start_ts={a}&end_ts={b}&period_interval=1"
    t0 = time.perf_counter(); code, d = get(path)
    n = len(d.get("candlesticks", [])) if code == 200 else 0
    log.append({"endpoint": B + path, "status": code, "ms": round((time.perf_counter() - t0) * 1000), "candles": n,
                "error": None if code == 200 else d})
    print(log[-1]["status"], f"{log[-1]['ms']}ms", n, "candles", datetime.fromtimestamp(a, timezone.utc), "->",
          datetime.fromtimestamp(b, timezone.utc))
    if code == 200:
        allc += d["candlesticks"]
    a = b

allc = sorted({c["end_period_ts"]: c for c in allc}.values(), key=lambda c: c["end_period_ts"])
e = [c["end_period_ts"] for c in allc]
gaps = [(datetime.fromtimestamp(x, timezone.utc).isoformat(), datetime.fromtimestamp(y, timezone.utc).isoformat(), (y - x) // 60)
        for x, y in zip(e, e[1:]) if y - x > 30 * 60]
json.dump(allc, open(f"kalshi/candles_{TK}_ext_1m.json", "w"))
json.dump({"requests": log, "n_candles": len(allc),
           "first": datetime.fromtimestamp(e[0], timezone.utc).isoformat() if e else None,
           "last": datetime.fromtimestamp(e[-1], timezone.utc).isoformat() if e else None,
           "gaps_over_30min": gaps}, open("kalshi/ext_pull_log.json", "w"), indent=1)
print(f"total {len(allc)} candles, {datetime.fromtimestamp(e[0], timezone.utc)} .. {datetime.fromtimestamp(e[-1], timezone.utc)}")
print("gaps > 30 min (start, end, minutes):", *gaps, sep="\n  ")
