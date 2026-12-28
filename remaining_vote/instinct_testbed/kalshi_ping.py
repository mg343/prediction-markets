# Step: Round 1 (data feasibility): one-off API connectivity check. Status: tool.  Index: SCRIPTS.md
"""One read-only, unauthenticated GET to the public Kalshi API (connectivity test).
Fetches 1-minute candles for SENATEMS-26-D around the 12:56am ET count flip (05:50-05:58 UTC Nov 4 2026).
Usage: python3 kalshi_ping.py   (writes nothing; prints endpoint, status, latency, sample rows)"""
import json, time, urllib.request, urllib.error
from datetime import datetime, timezone

BASE = "https://api.elections.kalshi.com/trade-api/v2"
start = int(datetime(2026, 11, 4, 5, 50, tzinfo=timezone.utc).timestamp())
end = int(datetime(2026, 11, 4, 5, 58, tzinfo=timezone.utc).timestamp())
url = f"{BASE}/series/SENATEMS-26/markets/SENATEMS-26-D/candlesticks?start_ts={start}&end_ts={end}&period_interval=1"

print("endpoint:", url)
t0 = time.perf_counter()
try:
    with urllib.request.urlopen(urllib.request.Request(url, headers={"Accept": "application/json"}), timeout=20) as r:
        status, body = r.status, r.read()
    err = None
except urllib.error.HTTPError as e:
    status, body, err = e.code, e.read(), f"HTTPError {e.code} {e.reason}"
except Exception as e:  # network / DNS / timeout
    status, body, err = None, b"", f"{type(e).__name__}: {e}"
ms = (time.perf_counter() - t0) * 1000
print(f"status: {status}   latency: {ms:.0f} ms   bytes: {len(body)}")
if err:
    print("error:", err, body[:300].decode("utf-8", "replace"))
else:
    candles = json.loads(body).get("candlesticks", [])
    print(f"candles returned: {len(candles)}")
    print(f"{'end_utc':<20} {'end_ET':<9} {'bid':>6} {'ask':>6} {'last':>6} {'vol':>8}")
    for c in candles[:6]:
        ts = datetime.fromtimestamp(c["end_period_ts"], timezone.utc)
        et = datetime.fromtimestamp(c["end_period_ts"] - 5 * 3600, timezone.utc)  # EST (UTC-5) on Nov 4
        last = (c.get("price") or {}).get("close_dollars")
        print(f"{ts:%Y-%m-%d %H:%M}Z {et:%I:%M%p} {c['yes_bid']['close_dollars']:>6} "
              f"{c['yes_ask']['close_dollars']:>6} {str(last):>6} {str(c.get('volume_fp', c.get('volume'))):>8}")
