# Step: Round 9: calibrate the county model's error sizes on 2020 replays. Status: current.  Index: SCRIPTS.md
"""Calibrate the Tier 1 baseline on a past election night (2020), then apply it to MS 2026.

Why: every error size in our public models is hand-set (Tier 1: 0.10 statewide, 0.15 per county), and the models
disagree by up to 60 points before the flip. The README's Tier 1 spec says to "take the uncertainty from how wrong this
exact rule was when it was applied to past elections". This script does that.

Data (public, no keys): NYT 2020 state-page JSON on the Wayback Machine, for 10 Southern states, every capture from
Nov 4 00:30 UTC to Nov 13 (thinned to one per 40 min), plus the last capture through Dec 31 as the final count. Each
capture has every county's votes by candidate, precincts reporting, and Edison's expected total vote for the county at
that moment (the 2020 counterpart of AP's expected vote). Baseline: 2016 presidential county results (tonmcg).

The rule (Tier 1, identical to the simple model in ../models.py without the 2020 late-ballot add-on), for the race's
top two candidates (A = the Democrat where there is one), at each capture:
  - remaining votes per county R_i = expected total - counted, with expected total either
      "expected": Edison's county expected vote at that time (what a trader saw live), or
      "precinct": extrapolated from precincts reporting (what civicAPI gives in 2026), 2016 turnout x tonight's ratio
                  for counties not yet in;
  - remaining lean d_i = the county's counted margin share (2016 + tonight's swing for counties with < 200 votes);
  - projected final margin M = counted margin + sum R_i d_i.
Error = actual final margin - M. Error model: err ~ N(beta * R, sigma_S^2 R^2 + sigma_C^2 sum R_i^2), R = sum R_i.
  beta = systematic lean of what was left beyond what the rule assumes (margin per remaining vote);
  sigma_S = shared (statewide) lean error per remaining vote; sigma_C = county-level error.
Fit by maximum likelihood; tested by leave-one-state-out coverage of 50% and 90% intervals (fit on 9 states, test on 1),
against the hand-set errors (beta 0, sigma_S 0.10, sigma_C 0.15).

Then MS 2026: the same rule with AP-anchored turnout (as in ../models.py), with hand-set vs calibrated errors, against
Kalshi at each count update.

Inputs: Wayback (cached to probe2/wayback/calib2020/, local), probe2/baseline/pres2016_county.csv (fetched, local),
        probe2/civicapi/series_81004.csv, probe2/baseline/pres2024_county.csv, kalshi/candles_SENATEMS-26-D_*_1m.json,
        ../data/ms_models_by_update.csv (read only: AP expected total vote at each 2026 update)
Outputs: probe2/calib2020_points.csv, probe2/calib2020_fit.csv, probe2/tier1_calibrated_2026.csv,
         probe2/plots/calib2020.png
Usage: .venv/bin/python calib2020.py [--fetch-only]
"""
import glob
import gzip
import json
import os
import sys
import time
import urllib.parse
import urllib.request

import numpy as np
import pandas as pd
from scipy.optimize import minimize
from scipy.stats import norm

STATES = ["mississippi", "alabama", "louisiana", "arkansas", "south-carolina", "tennessee", "georgia", "kentucky",
          "north-carolina", "oklahoma"]
URL = "https://static01.nyt.com/elections-assets/2020/data/api/2020-11-03/state-page/{}.json"
CACHE = "probe2/wayback/calib2020"
UA = {"User-Agent": "remaining-vote-research"}
MIN_N = 200
HAND = (0.0, 0.10, 0.15)


def get(url, tries=6):
    for i in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=120) as r:
                b = r.read()
            return gzip.decompress(b) if b[:2] == b"\x1f\x8b" else b       # Wayback sometimes serves the gzip bytes
        except Exception:
            if i == tries - 1:
                raise
            time.sleep(5 * (i + 1))


def fetch():
    for st in STATES:
        d = os.path.join(CACHE, st)
        os.makedirs(d, exist_ok=True)
        cdxf = os.path.join(d, "cdx.json")
        if not os.path.exists(cdxf):
            q = urllib.parse.urlencode({"url": URL.format(st), "from": "20201104", "to": "20201231", "output": "json",
                                        "filter": "statuscode:200", "fl": "timestamp"})
            open(cdxf, "wb").write(get("https://web.archive.org/cdx/search/cdx?" + q))
            time.sleep(2)
        ts = sorted({x[0] for x in json.load(open(cdxf))[1:]})
        night = [t for t in ts if "20201104003000" <= t < "20201113000000"]
        keep, last = [], None
        for t in night:
            tt = pd.Timestamp(t)
            if last is None or (tt - last) >= pd.Timedelta(minutes=40):
                keep.append(t); last = tt
        want = keep
        late = [t for t in reversed(ts) if t >= "20201120000000"]
        have_final = any(os.path.exists(os.path.join(d, f"{t}.json")) for t in late)
        for t in ([] if have_final else late[:8]):                       # final count: latest capture that parses
            f = os.path.join(d, f"{t}.json")
            if os.path.exists(f) or (st == "mississippi"):
                break
            try:
                b = get(f"https://web.archive.org/web/{t}id_/{URL.format(st)}")
                json.loads(b)["data"]["races"]
                open(f, "wb").write(b)
                break
            except Exception as e:
                print(f"  {st} final {t}: unusable ({type(e).__name__}), trying an earlier one")
                time.sleep(3)
        if st == "mississippi":                                          # already downloaded for the 2020 late-tail work
            have = {os.path.basename(f)[:14] for f in glob.glob("probe2/wayback/ms2020/*.json")}
        else:
            have = set()
        for t in want:
            f = os.path.join(d, f"{t}.json")
            if os.path.exists(f) or t in have:
                continue
            try:
                b = get(f"https://web.archive.org/web/{t}id_/{URL.format(st)}")
                json.loads(b)
                open(f, "wb").write(b)
            except Exception as e:
                print(f"  {st} {t}: skipped ({type(e).__name__})")
            time.sleep(3)
        print(f"{st}: {len(want)} captures wanted, {len(glob.glob(os.path.join(d, '2020*.json')))} cached")


def baseline16():
    path = "probe2/baseline/pres2016_county.csv"
    if not os.path.exists(path):
        open(path, "wb").write(get("https://raw.githubusercontent.com/tonmcg/US_County_Level_Election_Results_08-24/"
                                   "master/2016_US_County_Level_Presidential_Results.csv"))
    b = pd.read_csv(path)
    b["fips"] = b.combined_fips.astype(int)
    b["b16"] = (b.votes_dem - b.votes_gop) / b.total_votes
    return b.set_index("fips")[["b16", "total_votes"]].rename(columns={"total_votes": "tot16"})


def files(st):
    f = sorted(glob.glob(os.path.join(CACHE, st, "2020*.json")))
    if st == "mississippi":
        f = sorted(set(f) | set(glob.glob("probe2/wayback/ms2020/*.json")), key=os.path.basename)
    return f


def load(st):
    """Rows: ts, race, fips, a, b, n (all votes), p (precincts share), exp (Edison expected), for president + senate."""
    rows = []
    for f in files(st):
        try:
            races = json.load(open(f))["data"]["races"]
        except Exception:
            continue
        ts = os.path.basename(f)[:14]
        for r in races:
            if r["race_type"] not in ("president", "senate") or not r.get("counties"):
                continue
            rows.append((ts, r["race_id"], r))
    return rows


def project(c, base, mode):
    """Tier 1 projection for one race at one capture. c: DataFrame by county with a, b, n, p, exp."""
    n, m, p = c.n.to_numpy(float), (c.a - c.b).to_numpy(float), c.p.to_numpy(float)
    b16 = base.b16.reindex(c.index).fillna(0).to_numpy()
    tot16 = base.tot16.reindex(c.index).fillna(n.mean()).to_numpy(float)
    if mode == "expected":
        E = np.maximum(c.exp.to_numpy(float), n)
    else:
        full = p >= 1
        r = (n * full).sum() / max((tot16 * full).sum(), 1) if full.any() else 1.0
        E = np.where(full, n, np.where((p > 0) & (n > 0), n + (1 - p) * np.maximum(tot16 * r, n), tot16 * r))
    obs = n >= MIN_N
    swing = ((m - n * b16) * obs).sum() / max((n * obs).sum(), 1)
    d = np.where(obs, m / np.maximum(n, 1), b16 + swing)
    R = np.maximum(E - n, 0)
    return m.sum() + R @ d, R.sum(), (R ** 2).sum(), n.sum()


def build_points():
    base = baseline16()
    pts = []
    for st in STATES:
        caps = load(st)
        if not caps:
            continue
        by_race = {}
        for ts, rid, r in caps:
            by_race.setdefault(rid, []).append((ts, r))
        for rid, lst in by_race.items():
            lst.sort(key=lambda x: x[0])
            fin = lst[-1][1]
            tot = {c["candidate_key"]: c["votes"] for c in fin["candidates"]}
            party = {c["candidate_key"]: c.get("party_id") for c in fin["candidates"]}
            top = sorted(tot, key=tot.get, reverse=True)[:2]
            A = next((k for k in top if party[k] == "democrat"), top[0])
            B = [k for k in top if k != A][0]
            fc = {int(c["fips"]): c for c in fin["counties"]}
            Mfin = sum(c["results"].get(A, 0) - c["results"].get(B, 0) for c in fc.values())
            Nfin = sum(c["votes"] for c in fc.values())
            if lst[-1][0] < "20201120000000":
                continue                                                   # no late capture: final not trustworthy
            for ts, r in lst[:-1]:
                c = pd.DataFrame([{"fips": int(x["fips"]), "a": x["results"].get(A, 0), "b": x["results"].get(B, 0),
                                   "n": x["votes"], "p": (x["reporting"] / x["precincts"]) if x["precincts"] else 0,
                                   "exp": x.get("tot_exp_vote") or 0} for x in r["counties"]]).set_index("fips")
                if c.n.sum() < 0.05 * Nfin:
                    continue
                for mode in ("expected", "precinct"):
                    M, R, Q, n = project(c, base, mode)
                    pts.append({"state": st, "race": rid, "a": A, "b": B, "ts": ts, "mode": mode, "counted": n,
                                "frac_counted": n / Nfin, "R": R, "Q": Q, "proj": M, "final": Mfin, "final_total": Nfin,
                                "true_remaining": Nfin - n, "err": Mfin - M})
    P = pd.DataFrame(pts)
    P = P[P.R >= 0.005 * P.final_total]                                   # a meaningful amount still expected
    P = P.drop_duplicates(["race", "mode", "counted", "R"])               # unchanged counts: keep the first capture
    P["err_per_R"] = P.err / P.R
    P["w"] = 1 / P.groupby(["race", "mode"]).err.transform("size")       # each race counts once in the fit
    return P


def nll(theta, d):
    beta, ls, lc = theta
    v = (np.exp(ls) * d.R) ** 2 + np.exp(lc) ** 2 * d.Q
    return 0.5 * np.sum(d.w * (np.log(v) + (d.err - beta * d.R) ** 2 / v))


def fit(d):
    r = minimize(nll, x0=[0.0, np.log(0.05), np.log(0.1)], args=(d,), method="Nelder-Mead",
                 options={"maxiter": 4000, "xatol": 1e-6, "fatol": 1e-8})
    return r.x[0], float(np.exp(r.x[1])), float(np.exp(r.x[2]))


def coverage(d, beta, ss, sc):
    """Race-weighted share of results inside the 50% and 90% intervals."""
    z = (d.err - beta * d.R) / np.sqrt((ss * d.R) ** 2 + sc ** 2 * d.Q)
    w = d.w / d.w.sum()
    return float((w * (z.abs() <= norm.ppf(0.75))).sum()), float((w * (z.abs() <= norm.ppf(0.95))).sum()), z


def main():
    fetch()
    if "--fetch-only" in sys.argv:
        return
    P = build_points()
    P.round(4).to_csv("probe2/calib2020_points.csv", index=False)
    print(f"\n{len(P)} test points: {P.groupby('mode').size().to_dict()}, races {P.race.nunique()}, states {P.state.nunique()}")
    rows = []
    for mode in ("expected", "precinct"):
        d = P[P["mode"] == mode]
        beta, ss, sc = fit(d)
        c50h, c90h, _ = coverage(d, *HAND)
        c50f, c90f, _ = coverage(d, beta, ss, sc)
        lo = []                                                           # leave one state out
        for st in d.state.unique():
            tr, te = d[d.state != st], d[d.state == st]
            b_, s_, c_ = fit(tr)
            lo.append(pd.DataFrame({"z": coverage(te, b_, s_, c_)[2], "w": te.w}))
        zl = pd.concat(lo)
        wl = zl.w / zl.w.sum()
        rows.append({"mode": mode, "points": len(d), "beta": round(beta, 3), "sigma_S": round(ss, 3), "sigma_C": round(sc, 3),
                     "median_err_per_R": round(d.err_per_R.median(), 3),
                     "hand_cov50": round(c50h, 2), "hand_cov90": round(c90h, 2),
                     "fit_cov50_in_sample": round(c50f, 2), "fit_cov90_in_sample": round(c90f, 2),
                     "fit_cov50_leave_state_out": round(float((wl * (zl.z.abs() <= norm.ppf(0.75))).sum()), 2),
                     "fit_cov90_leave_state_out": round(float((wl * (zl.z.abs() <= norm.ppf(0.95))).sum()), 2),
                     "races": d.race.nunique()})
    F = pd.DataFrame(rows)
    F.to_csv("probe2/calib2020_fit.csv", index=False)
    pd.set_option("display.width", 250)
    print(F.to_string(index=False))
    print("\nerror per remaining vote, by state (expected mode, median):")
    print(P[P["mode"] == "expected"].groupby("state").agg(points=("err", "size"), med_err_per_R=("err_per_R", "median"),
                                                          med_frac_counted=("frac_counted", "median")).round(3).to_string())
    apply_2026(F)


# ---------------------------------------------------------------- MS 2026
def apply_2026(F):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import matplotlib.dates as mdates
    ET = "America/New_York"
    s = pd.read_csv("probe2/civicapi/series_81004.csv")
    s["t"] = pd.to_datetime(s.snapshot_utc, utc=True)
    cty = s[s.region != "__STATE__"]
    w = cty.pivot_table(index=["t", "fips"], columns="candidate", values="votes", aggfunc="first")
    pct = cty.groupby(["t", "fips"]).pct_reporting.first()
    b = pd.read_csv("probe2/baseline/pres2024_county.csv")
    b = b[b.state_name == "Mississippi"].copy()
    b["fips"] = b.county_fips.astype(int)
    b = b.set_index("fips")
    b["b24"] = (b.votes_dem - b.votes_gop) / b.total_votes
    ap = pd.read_csv("../data/ms_models_by_update.csv")[["t_utc", "update", "ap_expected"]]
    ap["t"] = pd.to_datetime(ap.t_utc, utc=True)
    ap = ap.set_index("t").ap_expected
    kc = json.load(open("kalshi/candles_SENATEMS-26-D_ext_1m.json")) + json.load(open("kalshi/candles_SENATEMS-26-D_night_1m.json"))
    k = pd.DataFrame([{"t": pd.to_datetime(x["end_period_ts"], unit="s", utc=True),
                       "mid": 50 * (float(x["yes_bid"]["close_dollars"]) + float(x["yes_ask"]["close_dollars"]))} for x in kc])
    k = k.drop_duplicates("t").set_index("t").sort_index().mid
    fx = F.set_index("mode").loc["expected"]
    params = {"hand-set": HAND, "calibrated (2020 spread, no bias)": (0.0, fx.sigma_S, fx.sigma_C),
              "calibrated (2020 spread + bias)": (fx.beta, fx.sigma_S, fx.sigma_C)}
    rows = []
    for t in sorted(w.index.get_level_values(0).unique()):
        if t > pd.Timestamp("2026-11-11 23:00", tz="UTC"):
            break
        g = w.loc[t]
        fips = g.index.to_numpy(int)
        n = (g["Scott Colom"] + g["Cindy Hyde-Smith"] + g["Ty Pinkins"]).to_numpy(float)
        m = (g["Scott Colom"] - g["Cindy Hyde-Smith"]).to_numpy(float)
        p = pct.loc[t].reindex(fips).to_numpy(float) / 100
        b24, tot24 = b.b24.reindex(fips).to_numpy(), b.total_votes.reindex(fips).to_numpy(float)
        eevp_era = (p >= 1).sum() == 0 and p.max() <= 0.99 and p.min() > 0.5
        if eevp_era:                                                     # civicAPI's pct is AP's expected-vote share
            E = n / p
        else:
            full = p >= 1
            r = (n * full).sum() / max((tot24 * full).sum(), 1) if full.any() else 0.75
            E = np.where(full, n, np.where((p > 0) & (n > 0), n + (1 - p) * np.maximum(tot24 * r, n), tot24 * r))
            apv = ap[ap.index <= t]
            A = float(apv.iloc[-1]) if len(apv) else float(ap.iloc[0])
            G = A - E.sum()                                                # AP anchor: spread the gap over expected
            if G > 0:
                E = E + G * E / E.sum()
            else:
                Rr = np.maximum(E - n, 0)
                E = n + Rr * max(0.0, 1 + G / max(Rr.sum(), 1))
        obs = n >= MIN_N
        swing = ((m - n * b24) * obs).sum() / max((n * obs).sum(), 1)
        d = np.where(obs, m / np.maximum(n, 1), b24 + swing)
        R = np.maximum(E - n, 0)
        M0 = m.sum() + R @ d
        row = {"t_utc": t, "t_et": t.tz_convert(ET).strftime("%m-%d %H:%M:%S"), "margin": int(m.sum()), "R": R.sum(),
               "proj_margin": M0, "kalshi": float(k.asof(t + pd.Timedelta(minutes=5)))}
        for name, (beta, ss, sc) in params.items():
            sd = np.sqrt((ss * R.sum()) ** 2 + sc ** 2 * (R ** 2).sum())
            row[name] = float(norm.cdf((M0 + beta * R.sum()) / sd)) * 100 if sd > 0 else 100.0 * (M0 > 0)
        rows.append(row)
    T = pd.DataFrame(rows)
    T.round(3).to_csv("probe2/tier1_calibrated_2026.csv", index=False)
    flip = pd.Timestamp("2026-11-04 05:56:37", tz="UTC")
    n1 = pd.Timestamp("2026-11-04 23:00", tz="UTC")
    print("\nMS 2026, Tier 1 with AP-anchored turnout: mean P(Colom) vs Kalshi 5 min later")
    for lab, sel in {"Colom behind (to 12:56am)": T.t_utc < flip,
                     "Colom ahead, to 6pm Nov 4": (T.t_utc >= flip) & (T.t_utc <= n1),
                     "Nov 5 - close": T.t_utc > n1}.items():
        x = T[sel]
        print(f"  {lab:28s} n={len(x):3d}  Kalshi {x.kalshi.mean():5.1f}  " +
              "  ".join(f"{nm.split(' (')[0] if nm == 'hand-set' else nm}: {x[nm].mean():5.1f} (gap {(x.kalshi - x[nm]).abs().mean():4.1f})"
                        for nm in params))

    # ---- plot
    INK, INK2, GRID, SURF, BLUE, KAL = "#0b0b0b", "#52514e", "#e4e3df", "#fcfcfb", "#2a78d6", "#16a34a"
    COL = {"hand-set": "#111111", "calibrated (2020 spread, no bias)": "#d9480f", "calibrated (2020 spread + bias)": "#ae3ec9"}
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9.5, "axes.edgecolor": INK2, "axes.labelcolor": INK2,
                         "xtick.color": INK2, "ytick.color": INK2, "axes.spines.top": False, "axes.spines.right": False})
    P = pd.read_csv("probe2/calib2020_points.csv")
    d = P[P["mode"] == "expected"]
    fig = plt.figure(figsize=(16, 9))
    fig.patch.set_facecolor(SURF)
    gs = fig.add_gridspec(2, 2, height_ratios=[1, 1.1], hspace=0.42, wspace=0.18)
    a1, a2, a3 = fig.add_subplot(gs[0, 0]), fig.add_subplot(gs[0, 1]), fig.add_subplot(gs[1, :])
    for a in (a1, a2, a3):
        a.set_facecolor(SURF); a.grid(color=GRID, lw=0.8)
    for mode, col in (("expected", BLUE), ("precinct", "#c2410c")):
        x = P[P["mode"] == mode]
        a1.scatter(100 * x.frac_counted, x.err_per_R.clip(-1, 1), s=10, alpha=0.5, color=col,
                   label="turnout = Edison expected vote" if mode == "expected" else "turnout = precinct extrapolation")
    a1.axhline(0, color=INK, lw=0.8)
    a1.axhline(fx.beta, color=BLUE, lw=1.2, ls="--")
    a1.set_xlabel("% of final vote counted at the capture"); a1.set_ylabel("error per remaining vote (clipped to +-1)")
    a1.set_title("1. 2020, 10 states, president + Senate: how wrong was Tier 1?\n(+ = what was left leaned more to the "
                 "Democrat than the rule assumed; dashed: fitted bias)", loc="left", fontsize=10)
    a1.legend(fontsize=8, frameon=False)
    labels = ["hand-set\n(0.10 / 0.15)", "2020 fit,\nin sample", "2020 fit,\nleave state out"]
    for i, (mode, col) in enumerate((("expected", BLUE), ("precinct", "#c2410c"))):
        r = F.set_index("mode").loc[mode]
        v50 = [r.hand_cov50, r.fit_cov50_in_sample, r.fit_cov50_leave_state_out]
        v90 = [r.hand_cov90, r.fit_cov90_in_sample, r.fit_cov90_leave_state_out]
        xs = np.arange(3) + (i - 0.5) * 0.38
        a2.bar(xs - 0.09, np.array(v50) * 100, 0.17, color=col, alpha=0.55)
        a2.bar(xs + 0.09, np.array(v90) * 100, 0.17, color=col)
    a2.axhline(50, color=INK2, lw=0.8, ls=":"); a2.axhline(90, color=INK2, lw=0.8, ls=":")
    a2.set_xticks(np.arange(3), labels); a2.set_ylim(0, 100); a2.set_ylabel("% of actual results inside the interval")
    a2.set_title("2. Coverage of 50% (light) and 90% (dark) intervals; dotted = target\nblue: Edison expected vote, "
                 "orange: precinct extrapolation", loc="left", fontsize=10)
    x0, x1 = pd.Timestamp("2026-11-04 02:30", tz="UTC"), pd.Timestamp("2026-11-04 23:00", tz="UTC")
    kk = k[(k.index >= x0) & (k.index <= x1)]
    a3.step(kk.index, kk, where="post", color=KAL, lw=2, label="Kalshi")
    tt = T[(T.t_utc >= x0) & (T.t_utc <= x1)]
    for nm, col in COL.items():
        a3.plot(list(tt.t_utc) + [x1], list(tt[nm]) + [tt[nm].iloc[-1]], "o-", ms=2.5, lw=1.3, color=col, label="Tier 1, " + nm)
    a3.axvline(flip, color=INK, lw=0.8, ls=(0, (4, 3)))
    a3.set_xlim(x0, x1); a3.set_ylim(0, 100); a3.set_ylabel("P(Colom wins), %")
    a3.xaxis.set_major_locator(mdates.HourLocator(byhour=range(0, 24, 2), tz=ET))
    a3.xaxis.set_major_formatter(mdates.DateFormatter("%-I %p\n%b %-d", tz=ET))
    a3.set_title("3. MS 2026: Tier 1 (AP-anchored turnout) with hand-set vs 2020-calibrated errors, at each count update "
                 "(dashed: Colom takes the lead)", loc="left", fontsize=10)
    a3.legend(fontsize=8, frameon=False, loc="lower right")
    fig.suptitle("Calibrating the Tier 1 baseline on 2020: how wrong is the simple rule, and what does that do to MS 2026?",
                 x=0.01, ha="left", fontsize=13)
    fig.subplots_adjust(left=0.05, right=0.99, top=0.9, bottom=0.07)
    fig.savefig("probe2/plots/calib2020.png", dpi=150, facecolor=SURF)
    print("saved probe2/plots/calib2020.png")


if __name__ == "__main__":
    main()
