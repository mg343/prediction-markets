# Step: Rounds 2-3: price data for any closed Kalshi market. Status: data.  Index: SCRIPTS.md
"""Pull Kalshi trades (paginated, 429-backoff) and candlesticks for a closed market. No auth.
usage: python3 pull_kalshi_generic.py SERIES TICKER [TICKER...]"""
import json,time,sys,urllib.request,urllib.error,os
B="https://api.elections.kalshi.com/trade-api/v2"; OUT="kalshi"
stats={"429":0}
def get(path):
    while True:
        try:
            r=urllib.request.urlopen(B+path,timeout=60); return 200,json.loads(r.read()),dict(r.headers)
        except urllib.error.HTTPError as e:
            h=dict(e.headers)
            if e.code==429: stats["429"]+=1; time.sleep(float(h.get('x-ratelimit-reset',h.get('X-Ratelimit-Reset',3)))+0.3); continue
            return e.code,e.read()[:300],h
def ts(s): import datetime as D; return int(D.datetime.fromisoformat(s).replace(tzinfo=D.timezone.utc).timestamp())
series=sys.argv[1]
WIN={"night_1m":(ts("2026-11-03T18:00:00"),ts("2026-11-05T12:00:00"),1),   # ~1pm ET Nov 3 -> 7am ET Nov 5
     "nov10_19_1m":(ts("2026-11-10T00:00:00"),ts("2026-11-19T00:00:00"),1),
     "life_60m":(ts("2024-12-03T00:00:00"),ts("2026-11-19T00:00:00"),60),
     "life_1d":(ts("2024-12-03T00:00:00"),ts("2026-11-19T00:00:00"),1440)}
for tk in sys.argv[2:]:
    t0=time.time(); trades=[]; cur=""; pages=0
    while True:
        c,d,h=get(f"/markets/trades?ticker={tk}&limit=1000"+(f"&cursor={cur}" if cur else ""))
        pages+=1
        if c!=200: print(tk,"trades err",c,d); break
        trades+=d["trades"]; cur=d.get("cursor")
        if not cur or not d["trades"]: break
    json.dump(trades,open(f"{OUT}/trades_{tk}.json","w"))
    ct=[x["created_time"] for x in trades]
    print(f"{tk} trades={len(trades)} pages={pages} secs={time.time()-t0:.0f} span={min(ct) if ct else None}..{max(ct) if ct else None} 429s={stats['429']}")
    for name,(s,e,p) in WIN.items():
        # API caps candles per request; chunk the window
        allc=[]; step=p*60*4000; a=s
        while a<e:
            b=min(e,a+step); c,d,h=get(f"/series/{series}/markets/{tk}/candlesticks?start_ts={a}&end_ts={b}&period_interval={p}")
            if c!=200: print("  candles err",name,c,d); break
            allc+=d.get("candlesticks",[]); a=b
        json.dump(allc,open(f"{OUT}/candles_{tk}_{name}.json","w"))
        e_=[x["end_period_ts"] for x in allc]
        import datetime as D; f=lambda t:D.datetime.utcfromtimestamp(t).strftime("%m-%d %H:%M")
        print(f"   candles {name}: {len(allc)} rows, {os.path.getsize(f'{OUT}/candles_{tk}_{name}.json')/1e6:.1f} MB, {f(min(e_)) if e_ else '-'} .. {f(max(e_)) if e_ else '-'}")
