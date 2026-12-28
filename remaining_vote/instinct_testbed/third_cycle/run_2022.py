# Step: third-cycle replication of P1 (favourite underpricing) and P2 (half-learned national swing) on Polymarket 2022.
"""Polymarket 2022 Senate + governor markets: do Rounds 10-12's two election-night patterns hold in a third year?

  P1: at poll close, favourites lose less often than prices imply (race level, Poisson-binomial p, as xreplicate.upsets).
  P2: competitive (D 5-95% at 5:55pm ET) two-way races closing >= 2 h after 5:55pm ET move toward the overperforming
      party before their own poll close, but close only part of the gap (as xreplicate.gap).

Prices are printed AMM trade prices decoded from on-chain FPMMBuy/FPMMSell logs (pull_2022.py):
  buy  price = (investmentAmount - feeAmount) / outcomeTokensBought
  sell price = (returnAmount + feeAmount) / outcomeTokensSold
converted to the eventual winner's side (binary market: p_other = 1 - p). Staleness rule: the price at t is the last
trade in (t - 60 min, t]; none -> missing. Robustness: 6 h window.
Poll close: NYT's state poll-closing times (same convention as Rounds 10-12; taken from the NYT 2024 feed, since state
closing laws were the same in 2022), on Nov 8 2022 (EST).
Outputs: results/races_2022.csv, results/summary_2022.csv
"""
import json
import os
import sys

import numpy as np
import pandas as pd

H = os.path.dirname(os.path.abspath(__file__))
D, OUT = os.path.join(H, "data"), os.path.join(H, "results")
ET = "America/New_York"
DAY = pd.Timestamp("2022-11-08", tz=ET)
BASE = (DAY + pd.Timedelta(hours=17, minutes=55)).tz_convert("UTC")
EIGHT = (DAY + pd.Timedelta(hours=8)).tz_convert("UTC")
rng = np.random.default_rng(3)
NYT_CLOSE_ET = {"AK": "01:00", "AZ": "21:00", "CO": "21:00", "FL": "19:00", "GA": "19:00", "IA": "21:00", "KS": "20:00",
                "ME": "20:00", "MI": "20:00", "MN": "21:00", "NC": "19:30", "NH": "19:00", "NM": "21:00", "NV": "22:00",
                "NY": "21:00", "OH": "19:30", "OK": "20:00", "OR": "23:00", "PA": "20:00", "TX": "20:00", "UT": "22:00",
                "VT": "19:00", "WA": "23:00", "WI": "21:00"}
ST = {"Michigan": "MI", "Wisconsin": "WI", "Pennsylvania": "PA", "Arizona": "AZ", "Georgia": "GA", "Nevada": "NV", "Maine": "ME",
      "Minnesota": "MN", "New Mexico": "NM", "Kansas": "KS", "Texas": "TX", "Florida": "FL", "Oregon": "OR", "Alaska": "AK",
      "Oklahoma": "OK", "New York": "NY", "New Hampshire": "NH", "Vermont": "VT", "Iowa": "IA", "Colorado": "CO", "Ohio": "OH",
      "North Carolina": "NC", "Utah": "UT", "Washington": "WA"}
EXCLUDE = {("S", "GA"): "no winner on Nov 8: went to the Dec 6 runoff"}


def poll_close(st):
    h, m = map(int, NYT_CLOSE_ET[st].split(":"))
    t = DAY + pd.Timedelta(hours=h, minutes=m)
    return (t + pd.Timedelta(days=1) if h < 6 else t).tz_convert("UTC")


def decode(logs, bt, addr_meta):
    """FPMMBuy / FPMMSell logs -> trades. The two events share a layout (3 data words, outcomeIndex in topics[2]);
    tell them apart by the fee ratio: buy fee = fee*investment, sell fee = fee/(1-fee)*returnAmount."""
    rows = []
    for l in logs:
        a = l["address"].lower()
        if a not in addr_meta or len(l["topics"]) != 3 or len(l["data"]) != 2 + 64 * 3:
            continue
        w = [int(l["data"][2 + 64 * i: 2 + 64 * (i + 1)], 16) for i in range(3)]
        amt, fee, tok = w
        if amt == 0 or tok == 0:
            continue
        rows.append({"addr": a, "sig": l["topics"][0], "ts": bt[l["blockNumber"]], "idx": int(l["topics"][2], 16),
                     "amt": amt / 1e6, "fee": fee / 1e6, "tok": tok / 1e6, "fee_ratio": fee / amt,
                     "log": int(l["logIndex"], 16), "block": int(l["blockNumber"], 16)})
    T = pd.DataFrame(rows)
    sigs = T.groupby("sig").fee_ratio.median()
    buy = sigs.idxmin()                                   # buy: fee/investment = f ; sell: fee/return = f/(1-f) > f
    print("event signatures (median fee ratio):", {k[:10]: round(v, 5) for k, v in sigs.items()}, "-> buy =", buy[:10])
    T["side"] = np.where(T.sig == buy, "buy", "sell")
    T["price"] = np.where(T.side == "buy", (T.amt - T.fee) / T.tok, (T.amt + T.fee) / T.tok)
    T["t"] = pd.to_datetime(T.ts, unit="s", utc=True)
    return T.sort_values(["block", "log"])


def at(s, t, win):
    x = s[(s.index <= t) & (s.index > t - win)]
    return float(x.iloc[-1]) if len(x) else np.nan


def upsets(x):
    x = np.asarray(x, float)
    x = x[np.isfinite(x)]
    fav = np.maximum(x, 1 - x)
    k = int((x < 0.5).sum())
    sims = (rng.random((100000, len(fav))) > fav).sum(1)
    return {"races": len(x), "expected_upsets": round(float((1 - fav).sum()), 2), "actual_upsets": k,
            "p_at_most_actual": round(float((sims <= k).mean()), 4)}


def gap(c):
    e0, e1, w = c.pD_6pm.to_numpy(), c.pD_own_close.to_numpy(), c.D_won.to_numpy()
    f = lambda i: (e1[i].sum() - e0[i].sum()) / (w[i].sum() - e0[i].sum()) if abs(w[i].sum() - e0[i].sum()) > 0.5 else np.nan
    bs = np.array([f(rng.integers(0, len(c), len(c))) for _ in range(4000)]) if len(c) else np.array([np.nan])
    move = e1 - e0
    toward = np.sign(w.sum() - e0.sum())
    return {"competitive_races": len(c), "D_expected_6pm": round(e0.sum(), 2), "D_expected_own_close": round(e1.sum(), 2),
            "D_won": w.sum(), "moved_toward_overperformer": int((np.sign(move) == toward)[np.abs(move) >= 0.02].sum()),
            "moved_against": int((np.sign(move) == -toward)[np.abs(move) >= 0.02].sum()),
            "gap_closed": f(np.arange(len(c))) if len(c) else np.nan,
            "gap_closed_lo90": np.nanquantile(bs, .05) if np.isfinite(bs).any() else np.nan,
            "gap_closed_hi90": np.nanquantile(bs, .95) if np.isfinite(bs).any() else np.nan}


def main():
    os.makedirs(OUT, exist_ok=True)
    ev = json.load(open(os.path.join(D, "events22.json")))
    L = json.load(open(os.path.join(D, "logs22.json")))
    meta = {}
    for e in ev:
        for m in e["markets"]:
            q = m["question"]
            office = "S" if q.strip().startswith("Senate") else "G"
            state = ST[q.rstrip("?").split(" win in ")[-1].strip()]
            outs, px = json.loads(m["outcomes"]), [float(v) for v in json.loads(m["outcomePrices"])]
            meta[m["marketMakerAddress"].lower()] = {"q": q, "office": office, "state": state, "outcomes": outs,
                                                     "winner_idx": int(np.argmax(px)), "winner_px": max(px),
                                                     "volume_total": float(m.get("volume") or 0)}
    T = decode(L["logs"], L["bt"], meta)
    T.to_csv(os.path.join(D, "trades22.csv"), index=False)
    rows = []
    for a, m in meta.items():
        st, office = m["state"], m["office"]
        tr = T[T.addr == a]
        wp = np.where(tr.idx == m["winner_idx"], tr.price, 1 - tr.price)          # winner's price
        s = pd.Series(wp, index=pd.DatetimeIndex(tr.t)).groupby(level=0).last().sort_index()
        pc = poll_close(st)
        winner = m["outcomes"][m["winner_idx"]]
        party = {"Democrat": "D", "Republican": "R"}.get(winner, "other")
        two_way_dr = set(m["outcomes"]) == {"Democrat", "Republican"}
        rec = {"race": f"{office}-{st}", "office": office, "state": st, "question": m["q"], "winner": winner,
               "winner_resolution_px": round(m["winner_px"], 4), "excluded": EXCLUDE.get((office, st), ""),
               "poll_close_et": pc.tz_convert(ET).strftime("%m-%d %H:%M"), "hours_before_own_close": (pc - BASE).total_seconds() / 3600,
               "trades_nov7_12utc_to_poll_close": int((s.index <= pc).sum()),
               "usd_traded_day_to_close": round(float(tr[(tr.t >= EIGHT) & (tr.t <= pc)].amt.sum()), 0),
               "volume_total": m["volume_total"]}
        for lab, win in (("", pd.Timedelta(minutes=60)), ("_6h", pd.Timedelta(hours=6))):
            rec[f"p_winner_8am{lab}"] = at(s, EIGHT, win)
            rec[f"p_winner_poll_close{lab}"] = at(s, pc, win)
            p0, p1 = at(s, BASE, win), at(s, pc - pd.Timedelta(minutes=1), win)
            if two_way_dr:
                rec[f"pD_6pm{lab}"] = p0 if party == "D" else 1 - p0
                rec[f"pD_own_close{lab}"] = p1 if party == "D" else 1 - p1
        if two_way_dr:
            rec["D_won"] = float(party == "D")
        last = s[s.index <= pc]
        rec["last_trade_before_close_min"] = round((pc - last.index[-1]).total_seconds() / 60, 1) if len(last) else np.nan
        rec["p_winner_last_trade_before_close"] = float(last.iloc[-1]) if len(last) else np.nan
        rows.append(rec)
    R = pd.DataFrame(rows).sort_values(["office", "state"])
    R.to_csv(os.path.join(OUT, "races_2022.csv"), index=False)
    U = R[R.excluded == ""]
    pd.set_option("display.width", 250)
    print(R[["race", "winner", "poll_close_et", "trades_nov7_12utc_to_poll_close", "usd_traded_day_to_close", "last_trade_before_close_min",
             "p_winner_poll_close", "p_winner_poll_close_6h", "p_winner_last_trade_before_close", "excluded"]].round(3).to_string(index=False))
    S = []
    for lab, name in (("", "<=60 min (primary)"), ("_6h", "<=6 h (robustness)")):
        for col, cp in ((f"p_winner_8am{lab}", "8am ET"), (f"p_winner_poll_close{lab}", "poll close")):
            S.append({"test": "P1", "staleness": name, "checkpoint": cp, **upsets(U[col])})
        c = U.drop(columns=["pD_6pm", "pD_own_close"] if lab else []).dropna(subset=[f"pD_6pm{lab}", f"pD_own_close{lab}"])
        c = c[(c.hours_before_own_close >= 2) & c[f"pD_6pm{lab}"].between(0.05, 0.95)]
        c = c.rename(columns={f"pD_6pm{lab}": "pD_6pm", f"pD_own_close{lab}": "pD_own_close"})
        g = gap(c)
        S.append({"test": "P2", "staleness": name, "checkpoint": "5:55pm ET -> own close", **g,
                  "races_list": ", ".join(f"{r.race} {r.pD_6pm:.2f}->{r.pD_own_close:.2f} (D won {int(r.D_won)})" for r in c.itertuples())})
    # all-race (any-age) last trade: the AMM's standing price between trades, reported for context only
    S.append({"test": "P1", "staleness": "last trade, any age (AMM standing price; context)", "checkpoint": "poll close",
              **upsets(U.p_winner_last_trade_before_close)})
    Sd = pd.DataFrame(S)
    Sd.to_csv(os.path.join(OUT, "summary_2022.csv"), index=False)
    print(Sd.drop(columns=["races_list"], errors="ignore").to_string(index=False))
    for r in Sd[Sd.test == "P2"].itertuples():
        print(r.staleness, ":", r.races_list)


if __name__ == "__main__":
    main()
