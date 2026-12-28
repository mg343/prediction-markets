"""Minimal Polygon JSON-RPC helper (public endpoints, no keys)."""
import json, time, urllib.request
RPCS = ["https://polygon.gateway.tenderly.co", "https://polygon.api.onfinality.io/public"]
UA = {"User-Agent": "research-client", "Content-Type": "application/json"}
def call(method, params, rpc=0):
    body = json.dumps({"jsonrpc": "2.0", "id": 1, "method": method, "params": params}).encode()
    last = None
    for i in range(6):
        u = RPCS[(rpc + i) % len(RPCS)]
        try:
            r = json.load(urllib.request.urlopen(urllib.request.Request(u, data=body, headers=UA), timeout=90))
            if "error" in r:
                last = r["error"]; time.sleep(1.5 * (i + 1)); continue
            time.sleep(0.3)
            return r["result"]
        except Exception as e:
            last = e; time.sleep(1.5 * (i + 1))
    raise RuntimeError(f"{method} {params} -> {last}")
def block_ts(n):
    return int(call("eth_getBlockByNumber", [hex(n), False])["timestamp"], 16)
def block_at(ts, lo=10_000_000, hi=None):
    hi = hi or int(call("eth_blockNumber", []), 16)
    while hi - lo > 1:
        m = (lo + hi) // 2
        if block_ts(m) < ts: lo = m
        else: hi = m
    return hi
