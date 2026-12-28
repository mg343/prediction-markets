# Step: Round 1 (data feasibility): first pull of MS Senate trades and 1/60/1440-min candles from Kalshi's public API, to see what price data exists. Writes trades_<ticker>.json and candles_<ticker>_<p>m.json. Status: data.  Index: SCRIPTS.md
import json,time,urllib.request,urllib.error,sys
B="https://api.elections.kalshi.com/trade-api/v2"
def get(path):
    t=time.time()
    try:
        r=urllib.request.urlopen(B+path,timeout=30); body=r.read(); code=r.status; h=dict(r.headers)
    except urllib.error.HTTPError as e:
        body=e.read(); code=e.code; h=dict(e.headers)
    return code,time.time()-t,body,h
log=[]
for tk in ["SENATEMS-26-D","SENATEMS-26-R"]:
    trades=[];cur="";pages=0;t0=time.time()
    while True:
        code,dt,body,h=get(f"/markets/trades?ticker={tk}&limit=1000"+(f"&cursor={cur}" if cur else ""))
        pages+=1
        if code==429:
            n429=globals().get('n429',0)+1; globals()['n429']=n429
            time.sleep(float(h.get('x-ratelimit-reset',h.get('X-Ratelimit-Reset','3')))+0.2); continue
        if code!=200: log.append((tk,"trades",code,body[:200].decode())); break
        d=json.loads(body); trades+=d["trades"]; cur=d.get("cursor")
        if not cur: break
    json.dump(trades,open(f"trades_{tk}.json","w"))
    rl={k:v for k,v in h.items() if 'rate' in k.lower() or 'limit' in k.lower()}
    log.append((tk,"trades",len(trades),pages,round(time.time()-t0,1),globals().get("n429",0),trades[-1]["created_time"] if trades else None,trades[0]["created_time"] if trades else None,rl))
    # election night 2026-11-03 18:00 ET -> 11-05 06:00 ET, 1-min candles
    s=1793833200-6*3600; e=s+48*3600
    for p in (1,60):
        code,dt,body,h=get(f"/series/SENATEMS/markets/{tk}/candlesticks?start_ts={s}&end_ts={e}&period_interval={p}")
        n=len(json.loads(body).get("candlesticks",[])) if code==200 else body[:200]
        open(f"candles_{tk}_{p}m.json","wb").write(body)
        log.append((tk,f"candles {p}m",code,round(dt,2),len(body),n))
# burst test for rate limit
codes=[]; t0=time.time()
for i in range(40): codes.append(get("/markets/SENATEMS-26-D")[0])
log.append(("burst 40 sequential GETs",round(time.time()-t0,1),{c:codes.count(c) for c in set(codes)}))
for l in log: print(l)
