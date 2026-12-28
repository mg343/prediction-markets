"""Feasibility: list every closed Polymarket market whose end date falls after the 2020 / 2022 US elections."""
import json, sys, time, urllib.request
UA = {"User-Agent": "research-client"}
def get(u):
    for i in range(4):
        try:
            return json.load(urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=60))
        except Exception as e:
            err = e; time.sleep(2 * (i + 1))
    print("fail", u, err); return None
out = []
for lo, hi in [("2020-11-01", "2022-03-01"), ("2022-11-01", "2023-03-01")]:
    off = 0
    while True:
        d = get(f"https://gamma-api.polymarket.com/markets?limit=100&offset={off}&end_date_min={lo}T00:00:00Z&end_date_max={hi}T00:00:00Z&closed=true")
        if not d: break
        out += d; off += 100; time.sleep(0.3)
        if len(d) < 100: break
json.dump(out, open(sys.argv[1], "w"))
print(len(out))
