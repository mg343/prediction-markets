# Step: Q2 (correlation neglect), answered by one number. Status: current. Index: SCRIPTS.md
"""Question 2: do traders price House races as if they were independent?

Why: if traders ignored that races share a national swing, the market for Democrats' total House seats would be about as
narrow as the spread implied by treating each district market as an independent coin.
What: on 27 Oct 2026 (a week before Election Day), compares the seat-count spread implied by the national ladder
(KXDHOUSEWON, "at least k seats") with the spread implied by the district markets (KXHOUSERACE) assumed independent.
Output: printed ladder, implied SD, independent SD, and their variance ratio R. Uses cached daily candles in data/candles/.
"""
import json
import os

import numpy as np
import pandas as pd
from scipy.stats import norm

HERE = os.path.dirname(os.path.abspath(__file__))
os.chdir(HERE)
import sys; sys.path.insert(0, HERE)
import calibration as C  # noqa: E402

DAY = pd.Timestamp("2026-10-27", tz="UTC")


def mid_on(ticker):
    p = f"data/candles/{ticker}.json"
    if not os.path.exists(p):
        return np.nan
    best = None
    for c in json.load(open(p)):
        ts = pd.to_datetime(c["end_period_ts"], unit="s", utc=True)
        if DAY - pd.Timedelta(days=1) <= ts <= DAY:
            best = c
    if best is None:
        return np.nan
    b = C.num(best.get("yes_bid"), "close_dollars", "close")
    a = C.num(best.get("yes_ask"), "close_dollars", "close")
    return (b + a) / 2 if b > 0 and a < 1 else np.nan


M = pd.read_pickle("data/markets.pkl")
L = M[M.event_ticker.str.startswith("KXDHOUSEWON")].copy()
L["k"] = L.yes_sub_title.str.extract(r"(\d+)")[0].astype(int)
L["p"] = [mid_on(t) for t in L.ticker]
L = L.dropna(subset=["p"]).sort_values("k")
print(L[["k", "p"]].to_string(index=False))
# fit a normal to the "at least k" ladder: P(seats >= k) = 1 - Phi((k - 0.5 - mu) / sd)
z = norm.ppf(1 - L.p.clip(0.01, 0.99))
sd, mu = np.polyfit(z, L.k - 0.5, 1)
H = M[M.event_ticker.str.startswith("KXHOUSERACE") & M.ticker.str.endswith("-D")]
d = np.array([mid_on(t) for t in H.ticker])
d = d[np.isfinite(d)]
ind_sd = np.sqrt((d * (1 - d)).sum())
print(f"ladder: mean {mu:.0f} seats, SD {sd:.1f}; {len(d)} priced districts, independent SD {ind_sd:.1f}; "
      f"variance ratio R = {(sd / ind_sd) ** 2:.1f}")
