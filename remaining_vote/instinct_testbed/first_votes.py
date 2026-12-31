# Step: Round 31 data: when did each state's first votes appear? Status: data. Index: SCRIPTS.md
"""First-vote time per state on election night (all races in a state report through the same count).

2024: the cached NYT results-president.json captures (kalshi/diffyear/nyt/, from 7:55pm ET, dense to 10pm ET). First
      vote = the AP update time (provider_updated_at) in the first capture where the state shows votes, bounded
      below by the previous capture. States that already had votes in the first capture (7:55pm) get NaN (unknown,
      somewhere between poll close and 7:55pm).
2026: civicAPI history for one statewide race per state (Senate if any, else governor). First vote = earliest
      snapshot with statewide votes > 0 from 6pm ET on election day (binary search over snapshot timestamps).
Output: probe2/first_votes.csv (year, state, first_vote_utc, prev_obs_utc, source)
"""
import glob
import json
import os
import time
import urllib.parse
import urllib.request

import pandas as pd

import xreplicate as XR

API = "https://civicapi.org/api/v2/race"
UA = {"User-Agent": "research-testbed"}
CACHE = "probe2/civicapi/first_votes"


def get(u):
    for i in range(6):
        try:
            with urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=60) as r:
                return json.loads(r.read())
        except Exception:
            time.sleep(2 * (i + 1))
    raise RuntimeError(u)


def cget(u, name):
    p = os.path.join(CACHE, name)
    if os.path.exists(p):
        return json.load(open(p))
    d = get(u)
    json.dump(d, open(p, "w"))
    time.sleep(0.4)
    return d


def y2024():
    fs = sorted(glob.glob("kalshi/diffyear/nyt/2*.json"))
    first, prev_t, seen = {}, None, set()
    for i, f in enumerate(fs):
        t = pd.Timestamp(os.path.basename(f)[:14], tz="UTC")
        for r in json.load(open(f))["races"]:
            u = r["reporting_units"][0]
            st = u.get("state_postal")
            if not st or st in seen or not (u.get("total_votes") or 0) > 0:
                continue
            seen.add(st)
            if i == 0:
                first[st] = (pd.NaT, pd.NaT)
            else:
                upd = pd.Timestamp(u["provider_updated_at"]) if u.get("provider_updated_at") else t
                first[st] = (max(min(upd, t), prev_t), prev_t)
        prev_t = t
    return [{"year": 2024, "state": s, "first_vote_utc": a, "prev_obs_utc": b, "source": "NYT captures"} for s, (a, b) in first.items()]


def y2026(states):
    os.makedirs(CACHE, exist_ok=True)
    day = pd.Timestamp("2026-11-03 23:00", tz="UTC")             # 6pm ET: skips stray afternoon entries (NH: 7 votes at 4:37pm)
    out = []
    for st in sorted(states):
        races = cget(f"{API}/search?startDate=2026-11-03&endDate=2026-11-04&country=US&province={st}&limit=100",
                     f"search_{st}.json")["races"]
        pick = [r for r in races if r["type"] in ("US Senate", "Senate") and "State" not in r["election_name"]] or \
               [r for r in races if r["type"] == "Governor"]
        if not pick:
            print("no civicAPI race for", st); continue
        rid = pick[0]["id"]
        ts = sorted(pd.Timestamp(x) for x in cget(f"{API}/{rid}/history", f"hist_{rid}.json")["timestamps"])
        ts = [t for t in ts if t >= day]

        def votes(t):
            iso = t.strftime("%Y-%m-%dT%H:%M:%S.") + f"{t.microsecond // 1000:03d}Z"
            d = cget(f"{API}/{rid}/history/{urllib.parse.quote(iso)}", f"snap_{rid}_{iso.replace(':', '-')}.json")
            d = d.get("data", d)
            return sum((c.get("votes") or 0) for c in d.get("candidates", []))

        lo, hi = 0, len(ts) - 1                                    # first index with votes > 0
        if not ts or votes(ts[hi]) == 0:
            print("no votes in history for", st); continue
        while lo < hi:
            m = (lo + hi) // 2
            if votes(ts[m]) > 0:
                hi = m
            else:
                lo = m + 1
        out.append({"year": 2026, "state": st, "first_vote_utc": ts[lo], "prev_obs_utc": ts[lo - 1] if lo else pd.NaT,
                    "source": f"civicAPI race {rid}"})
    return out


def main():
    states26 = {r["state"] for r in XR.panel26()}
    F = pd.DataFrame(y2024() + y2026(states26))
    F.to_csv("probe2/first_votes.csv", index=False)
    F["fv_et"] = pd.to_datetime(F.first_vote_utc, utc=True).dt.tz_convert("America/New_York").dt.strftime("%H:%M")
    F["gap_min"] = (pd.to_datetime(F.first_vote_utc, utc=True) - pd.to_datetime(F.prev_obs_utc, utc=True)).dt.total_seconds() / 60
    print(F[["year", "state", "fv_et", "gap_min", "source"]].to_string(index=False))


if __name__ == "__main__":
    main()
