"""Pull every Polymarket 2022 Senate/governor AMM (FPMM) trade on Polygon, Nov 7 12:00 UTC -> Nov 10 12:00 UTC.

Polymarket's 2022 markets ran on a fixed-product market maker, not the CLOB, so the Data API's /v2/trades has no
rows for them. The trades exist on-chain as FPMMBuy / FPMMSell events emitted by each market's marketMakerAddress.
Writes data/events22.json (Gamma metadata) and data/logs22.json (raw logs). Usage: ../.venv/bin/python -I pull_2022.py
"""
import json, os, sys, time, urllib.request
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pandas as pd
import rpc
UA = {"User-Agent": "research-client"}
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")
SLUGS = ["2022-us-gubernatorial-elections-will-a-democrat-or-republican-win-this-state",
         "2022-us-senate-elections-will-a-dem-or-rep-win-this-state"]
def main():
    p = os.path.join(D, "events22.json")
    if not os.path.exists(p):
        ev = []
        for s in SLUGS:
            ev += json.load(urllib.request.urlopen(urllib.request.Request(f"https://gamma-api.polymarket.com/events?slug={s}", headers=UA)))
            time.sleep(0.3)
        json.dump(ev, open(p, "w"))
    ev = json.load(open(p))
    addrs = [m["marketMakerAddress"] for e in ev for m in e["markets"]]
    print(len(addrs), "market makers")
    a = rpc.block_at(int(pd.Timestamp("2022-11-07 12:00", tz="UTC").timestamp()), 35_000_000, 35_600_000)
    b = rpc.block_at(int(pd.Timestamp("2022-11-10 12:00", tz="UTC").timestamp()), 35_000_000, 35_600_000)
    print("blocks", a, b)
    lp = os.path.join(D, "logs22.json")
    logs = json.load(open(lp)) if os.path.exists(lp) else {"done_to": a - 1, "logs": []}
    step = 5000
    s = logs["done_to"] + 1
    while s <= b:
        e = min(b, s + step - 1)
        r = rpc.call("eth_getLogs", [{"address": addrs, "fromBlock": hex(s), "toBlock": hex(e)}])
        logs["logs"] += r; logs["done_to"] = e
        json.dump(logs, open(lp, "w"))
        print(s, e, len(r), flush=True)
        s = e + 1
    # block timestamps: anchor every 500 blocks, linear interpolation in between (Polygon ~2 s blocks; error of seconds)
    import numpy as np
    anc = logs.get("anchors", {})
    for n in range(a - 500, b + 1000, 500):
        if str(n) not in anc:
            anc[str(n)] = rpc.block_ts(n)
    logs["anchors"] = anc
    xs = np.array(sorted(int(k) for k in anc)); ys = np.array([anc[str(k)] for k in xs])
    logs["bt"] = {l["blockNumber"]: int(round(float(np.interp(int(l["blockNumber"], 16), xs, ys)))) for l in logs["logs"]}
    json.dump(logs, open(lp, "w"))
    print("logs", len(logs["logs"]), "anchors", len(anc))
main()
