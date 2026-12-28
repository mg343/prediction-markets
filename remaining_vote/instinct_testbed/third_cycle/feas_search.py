"""Feasibility: Polymarket public-search for 2020 and 2022 state-level presidential / Senate / governor markets."""
import json, sys, time, urllib.parse, urllib.request
sys.path.insert(0, "..")
UA = {"User-Agent": "research-client"}
STATES = ["alabama","alaska","arizona","arkansas","california","colorado","connecticut","delaware","florida","georgia","hawaii","idaho",
 "illinois","indiana","iowa","kansas","kentucky","louisiana","maine","maryland","massachusetts","michigan","minnesota","mississippi",
 "missouri","montana","nebraska","nevada","new hampshire","new jersey","new mexico","new york","north carolina","north dakota","ohio",
 "oklahoma","oregon","pennsylvania","rhode island","south carolina","south dakota","tennessee","texas","utah","vermont","virginia",
 "washington","west virginia","wisconsin","wyoming"]
def get(u):
    for i in range(4):
        try:
            return json.load(urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=60))
        except Exception:
            time.sleep(2 * (i + 1))
    return {}
seen = {}
for st in STATES:
    for q in (f"{st} 2020", f"{st} senate 2022", f"{st} governor 2022", f"{st} senate 2020"):
        d = get("https://gamma-api.polymarket.com/public-search?" + urllib.parse.urlencode({"q": q, "limit_per_type": 20, "events_status": "closed"}))
        for e in d.get("events", []) or []:
            seen[e["slug"]] = {"slug": e["slug"], "title": e.get("title"), "start": e.get("startDate"), "end": e.get("endDate"),
                               "volume": e.get("volume"), "markets": [{"q": m.get("question"), "cid": m.get("conditionId"),
                               "outcomes": m.get("outcomes"), "prices": m.get("outcomePrices"), "vol": m.get("volume")} for m in e.get("markets", [])]}
        time.sleep(0.3)
json.dump(list(seen.values()), open(sys.argv[1], "w"))
print(len(seen))
