# Step: Rounds 2-3: Kalshi serves old trades from a separate endpoint; this merges them so trade files are complete. Status: data.  Index: SCRIPTS.md
"""Merge Kalshi /historical/trades (pre-cutoff) with live /markets/trades file; dedupe by trade_id."""
import json,sys,time,urllib.request,urllib.error
B="https://api.elections.kalshi.com/trade-api/v2"
def get(p):
    while True:
        try: return json.loads(urllib.request.urlopen(B+p,timeout=60).read())
        except urllib.error.HTTPError as e:
            if e.code==429: time.sleep(float(e.headers.get('x-ratelimit-reset',3))+0.3); continue
            raise
for tk in sys.argv[1:]:
    t0=time.time(); h=[]; cur=""
    while True:
        d=get(f"/historical/trades?ticker={tk}&limit=1000"+(f"&cursor={cur}" if cur else "")); h+=d["trades"]; cur=d.get("cursor")
        if not cur or not d["trades"]: break
    live=json.load(open(f"kalshi/trades_{tk}.json"))
    allt={x["trade_id"]:x for x in h+live}; L=sorted(allt.values(),key=lambda x:x["created_time"])
    json.dump(L,open(f"kalshi/trades_{tk}.json","w"))
    print(f"{tk}: historical={len(h)} live={len(live)} merged={len(L)} span={L[0]['created_time'][:19]}..{L[-1]['created_time'][:19]} secs={time.time()-t0:.0f}")
