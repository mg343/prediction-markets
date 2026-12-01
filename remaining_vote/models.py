"""Public models of the remaining vote vs Kalshi, one P(Colom wins) per count update (MS Senate 2026).

The hypothesis: if smart money trades on public information, Kalshi's price should track a good public model's
P(win) about 1:1 at every count update (perhaps a few minutes behind). Each model below gives ONE number per update,
using only what was public at that moment. Nothing is tuned to Kalshi or to the final result.

Inputs, all public (cached in data/raw/):
  civicAPI county counts at each update (time = civicAPI first-seen) .......... what was counted, county by county
  2024 presidential county results (tonmcg/US_County_Level_Election_Results) ... baseline partisanship and turnout
  NYT 2020 MS results, Wayback captures (same seat: Hyde-Smith vs Espy) ........ 2020 county margins, and how ballots
                                                                                 counted AFTER a county showed 100%
                                                                                 leaned (+0.17 bluer; the "late tail")
  NYT 2026 results JSON, Wayback captures ...................................... AP expected total vote, and NYT's own
                                                                                 live model (margin quantiles)
  Kalshi SENATEMS-26-D one-minute mid price .................................... the market

When the models run: at every civicAPI count update, and whenever AP's expected total vote changes (latest count
carried forward). Each run uses only what was public then.

Shared by all three models: turnout and the late tail.
  - Turnout is tied to AP's expected total vote (as of the latest NYT capture; AP sets it before polls close, so its
    first value is used from the start), sd 2% of the total (NYT's own turnout quantiles at the time).
  - Until Nov 6, civicAPI's "% reporting" is the share of PRECINCTS in. Counties hit 100% and still kept adding
    ballots for days (the late tail). The gap between AP's total and the model's expected count is split by where the
    counted votes are: the part belonging to counties already at 100% is their late tail; the rest is turnout still to
    come in counties still counting.
  - From Nov 6 18:53 ET, civicAPI's "% reporting" is AP's expected-vote share per county (capped at 99%), so each
    county's late tail is read directly at every update: n / pct - n.
  - Late ballots lean like their county's share + delta, delta ~ N(+0.174, 0.08): in 2020 (same seat), ballots added
    after a county showed all precincts in were 17 points bluer than that county's count then (66/73 counties).

The three models (each gives a projected final margin M with sd S, and P = Phi(M/S)):
  1. Simple county model (Tier 1). Votes still out in a county lean like the votes counted there; counties not yet
     reporting use 2024 plus tonight's average swing. Fixed errors: 0.10 shared across the state, 0.15 per county.
  2. Hierarchical Bayesian swing model (multilevel, partial pooling; empirical Bayes). Each county's final share =
     2024 share + regression on (2024 share, Espy-2020-over-2024) + county effect (sd tau). A county's partial count is
     a noisy reading of its final share, noisier the less of it is counted (sd omega * sqrt((1-p)/p)), so it is shrunk
     toward the regression. omega is fixed in advance from 2020 (how far partial county counts sat from their full
     count: 0.12); tau is fit by maximum marginal likelihood at each update. The regression's uncertainty is shared by
     every county, which gives the statewide correlation.
  3. Conformal regression (the Washington Post live model's approach, elex-model). Train on counties that are fully
     in: regress county share and log turnout on (2024 share, 2020 Senate share, log size). Predict every county that
     is not fully in, as a whole unit (its partial count only bounds it). Error sizes come from leave-one-out
     residuals, calibrated so 90% intervals cover 90% (jackknife+), plus a shared bias term.
Confidence bars: 90% range of P when the counties each model learns from are resampled (county bootstrap, B=100), i.e.
how much the forecast depends on which counties happened to be in.

Outputs:
  data/ms_models_by_update.csv      one row per count update: time, count, Kalshi (+0/5/10 min), each model's P, 90%
                                    bar, projected margin and sd, late-tail size
  data/ms_models_fit.csv            1:1 check per model and phase (Kalshi 0/5/10 min after each update): mean |gap|,
                                    logit slope/intercept (1:1 means slope 1, intercept 0)
  plots/ms_model_simple_vs_kalshi.png   simple model vs Kalshi over the vote bars
  plots/ms_models_vs_kalshi.png         all models (+ NYT's published model) vs Kalshi over the vote bars
Usage: instinct_testbed/.venv/bin/python models.py   (needs numpy, scipy, pandas, matplotlib)
"""
import glob
import json
import os
import shutil
import time
import urllib.parse

import numpy as np
import pandas as pd
from scipy.stats import norm
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
import matplotlib.patheffects as pe
from matplotlib.lines import Line2D
from matplotlib.patches import Patch

import warnings
warnings.filterwarnings("ignore", category=RuntimeWarning)   # numpy/Accelerate matmul false alarms on macOS

import data as D

HERE, RAW, ET = D.HERE, D.RAW, D.ET
FLIP = pd.Timestamp("2026-11-04 05:56:37", tz="UTC")           # count first shows Colom ahead
MIN_N = 200                                                      # a county's count is used once it has this many votes
DELTA_SD, SIG_S, SIG_C, AP_SD = 0.08, 0.10, 0.15, 0.02
B = 100
rng = np.random.default_rng(20261103)


# ---------------------------------------------------------------- data
def counts():
    rows = []
    for t, d in D.civicapi_snapshots():
        d = d.get("data", d)
        for r in d["region_results"].values():
            v = {c["name"]: c["votes"] for c in r["candidates"]}
            rows.append((pd.Timestamp(t).tz_convert("UTC") if pd.Timestamp(t).tzinfo else pd.Timestamp(t, tz="UTC"),
                         int(r["fips"]), r["name"], float(r.get("percent_reporting") or 0),
                         v.get("Scott Colom", 0), v.get("Cindy Hyde-Smith", 0), v.get("Ty Pinkins", 0)))
    return pd.DataFrame(rows, columns=["t", "fips", "county", "pct", "c", "h", "p"])


def baseline_2024():
    path = os.path.join(RAW, "baseline", "pres2024_county.csv")
    if not os.path.exists(path):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        tb = os.path.join(HERE, "instinct_testbed", "probe2", "baseline", "pres2024_county.csv")
        if os.path.exists(tb):
            shutil.copy(tb, path)
        else:
            open(path, "wb").write(D.http("https://raw.githubusercontent.com/tonmcg/US_County_Level_Election_Results_08-24/"
                                          "master/2024_US_County_Level_Presidential_Results.csv"))
    b = pd.read_csv(path)
    b = b[b.state_name == "Mississippi"].copy()
    b["fips"] = b.county_fips.astype(int)
    b["b24"] = (b.votes_dem - b.votes_gop) / b.total_votes
    return b.set_index("fips")[["b24", "total_votes"]].rename(columns={"total_votes": "tot24"})


def ms2020():
    """2020 MS Senate (Espy vs Hyde-Smith) from NYT state-page captures: county final margins, and the late-tail lean."""
    url = "https://static01.nyt.com/elections-assets/2020/data/api/2020-11-03/state-page/mississippi.json"
    out = os.path.join(RAW, "nyt2020")
    os.makedirs(out, exist_ok=True)
    tb = os.path.join(HERE, "instinct_testbed", "probe2", "wayback", "ms2020")
    if not glob.glob(os.path.join(out, "*.json")):
        if os.path.isdir(tb):
            for f in glob.glob(os.path.join(tb, "*.json")):
                shutil.copy(f, out)
        else:
            cdx = D.cached("nyt2020/cdx.json", "https://web.archive.org/cdx/search/cdx?" + urllib.parse.urlencode(
                {"url": url, "from": "20201103", "to": "20201231", "output": "json", "filter": "statuscode:200"}))
            for cap in cdx[1:]:
                try:
                    D.cached(f"nyt2020/{cap[1]}.json", f"https://web.archive.org/web/{cap[1]}id_/{url}")
                except Exception as e:
                    print("  2020 capture", cap[1], "skipped:", type(e).__name__)
                time.sleep(4)
    rows = []
    for f in sorted(glob.glob(os.path.join(out, "*.json"))):
        try:
            d = json.load(open(f))
        except json.JSONDecodeError:
            continue
        race = next(r for r in d["data"]["races"] if r["race_id"] == "MS-G-S-2020-11-03")
        for c in race["counties"]:
            res = c["results"]
            rows.append((os.path.basename(f)[:14], int(c["fips"]), c["name"], sum(res.values()),
                         res["espym"] - res["hyde_smithc"], c["reporting"] >= c["precincts"] > 0,
                         c["reporting"] / c["precincts"] if c["precincts"] else np.nan))
    x = pd.DataFrame(rows, columns=["ts", "fips", "county", "tot", "m", "full", "frac"]).sort_values("ts")
    fin = x.groupby("fips").last()
    first = x[x.full & (x.tot > 0)].groupby("fips").first()
    late = pd.DataFrame({"at_full": first.tot, "late": fin.tot - first.tot, "late_m": fin.m - first.m,
                         "ms_at_full": first.m / first.tot}).dropna()
    late = late[late.late > 0]
    delta = float((late.late_m - late.late * late.ms_at_full).sum() / late.late.sum())
    bluer = int(((late.late_m / late.late) > late.ms_at_full).sum())
    print(f"2020 late tail: {late.late.sum():,.0f} ballots after counties showed all precincts; lean {delta:+.3f} "
          f"vs the county's count then (bluer in {bluer}/{len(late)} counties)")
    # How far a county's partial count sits from its share once all precincts are in, as a function of how much is in:
    # (partial share - full share) ~ N(0, omega^2 (1-p)/p). Fixes the hierarchical model's partial-count noise ex ante.
    part = x[(x.frac > 0) & (x.frac < 1) & (x.tot >= MIN_N)].join((first.m / first.tot).rename("s_full"), on="fips").dropna()
    f = (1 - part.frac) / part.frac
    omega = float(np.sqrt(np.mean((part.m / part.tot - part.s_full) ** 2 / f)))
    print(f"2020 partial counts: {len(part)} county readings with some precincts out; omega = {omega:.3f}")
    return (fin.m / fin.tot).rename("s20"), delta, omega


def nyt2026():
    """AP expected total vote and NYT's live model P(Colom), at each Wayback capture of NYT's results JSON."""
    files = sorted(glob.glob(os.path.join(RAW, "nyt", "2026*.json")))
    if not files:
        D.pull_nyt()
        files = sorted(glob.glob(os.path.join(RAW, "nyt", "2026*.json")))
    rows = []
    for f in files:
        try:
            race = next(r for r in json.load(open(f))["races"] if r["nyt_id"] == D.NYT_RACE)
        except Exception:
            continue
        st = next(u for u in race["reporting_units"] if u["level"] == "state")
        q = (st.get("nyt_model_estimates") or {}).get("margin_quantile")
        p = None
        if q and race.get("model_settings", {}).get("model_status") == "active":
            sd = (q[3] - q[1]) / (2 * norm.ppf(0.75))          # quantiles are 2.5/25/50/75/97.5% of Colom's margin
            p = float(norm.cdf(q[2] / sd))
        cap = pd.Timestamp(os.path.basename(f)[:14], tz="UTC")
        end = (race.get("model_settings") or {}).get("end_time")
        rows.append({"t": cap, "ap_expected": st.get("total_expected_vote"), "nyt_p": p,
                     "t_model": min(cap, pd.Timestamp(end)) if end else cap,
                     "run": (st.get("nyt_model_estimates") or {}).get("source_run_id")})
    return pd.DataFrame(rows).sort_values("t").reset_index(drop=True)


# ---------------------------------------------------------------- models
def anchor(u, ctx, E):
    """Tie the model's expected turnout to AP's expected total vote, as the NYT and WaPo models do.
    Precinct era: the gap G = AP total - model total is split by where the counted votes are. The part belonging to
    counties already at 100% becomes their late ballots (spread by their counts, 2020-style lean). The rest is turnout
    the model has not yet expected in counties still counting (spread by their expected totals, leaning like them).
    A negative gap shrinks what is left in counties still counting. Expected-vote era (civicAPI from Nov 6 18:53 ET):
    each county's own late-ballot figure. Returns (adjusted expected totals, late ballots per county)."""
    n = u["n"]
    if u["Tvec"] is not None:
        return E, u["Tvec"]
    full = u["p"] >= 100
    G = ctx["ap"] - E.sum()
    Tv = np.zeros_like(n)
    if G >= 0:
        sfull = n[full].sum() / n.sum() if (~full).any() else 1.0
        if full.any():
            Tv = G * sfull * n * full / n[full].sum()
        if (~full).any():
            E = E + G * (1 - sfull) * E * ~full / (E * ~full).sum()
    else:
        R = np.maximum(E - n, 0) * ~full
        if R.sum() > 0:
            E = n + (E - n) * np.where(full, 1, max(0.0, 1 + G / R.sum()))
    return E, Tv


def tail(Tv, share, delta, ap):
    """Late ballots Tv (per county), each leaning that county's share + delta. Returns mean and variance."""
    T = Tv.sum()
    sdT = AP_SD * ap
    lean = float(Tv @ share) / T + delta if T > 0 else delta
    var = (T ** 2) * DELTA_SD ** 2 + (lean ** 2) * sdT ** 2 + sdT ** 2 * DELTA_SD ** 2 + SIG_C ** 2 * float(Tv @ Tv)
    return T * lean, var


def m_simple(u, ctx, idx=None):
    n, m, p, b24 = u["n"], u["m"], u["p"], u["b24"]
    E, Tv = anchor(u, ctx, u["E"])
    obs = n >= MIN_N
    use = obs if idx is None else np.isin(np.arange(len(n)), idx) & obs
    swing = ((m - n * b24) * use).sum() / max((n * use).sum(), 1)
    d = np.where(obs, m / np.maximum(n, 1), b24 + swing)
    R = np.maximum(E - n, 0)
    M = m.sum() + R @ d
    V = (SIG_S * R.sum()) ** 2 + SIG_C ** 2 * (R ** 2).sum()
    tm, tv = tail(Tv, d, ctx["delta"], ctx["ap"])
    return M + tm, np.sqrt(V + tv), Tv.sum()


def eb_fit(z, X, kap_base, frac, S0inv, omega):
    """Maximum marginal likelihood for tau (county effect sd), on a grid. omega (partial-count noise) is fixed from 2020."""
    best = (-np.inf, None)
    S0 = np.linalg.inv(S0inv)
    for tau in np.linspace(0.01, 0.15, 29):
        for om in (omega,):
            C = X @ S0 @ X.T + np.diag(tau ** 2 + kap_base + om ** 2 * frac)
            s, ld = np.linalg.slogdet(C)
            ll = -0.5 * (ld + z @ np.linalg.solve(C, z))
            if ll > best[0]:
                best = (ll, (tau, om))
    return best[1]


def m_hier(u, ctx, idx=None, hyper=None):
    n, m, p, b24, s20 = u["n"], u["m"], u["p"], u["b24"], u["s20"]
    E, Tv = anchor(u, ctx, u["E"])
    X = np.column_stack([np.ones_like(b24), b24, s20 - b24])
    S0inv = np.diag(1 / np.array([0.10, 0.5, 1.0]) ** 2)
    obs = (n >= MIN_N) & (p > 0)
    oi = np.flatnonzero(obs) if idx is None else np.asarray([i for i in idx if obs[i]])
    y = m / np.maximum(n, 1)
    kap_base = (1 - y ** 2) / np.maximum(n, 1)
    frac = (1 - np.minimum(p, 1)) / np.maximum(p, 0.05)
    if hyper is None:
        hyper = eb_fit((y - b24)[oi], X[oi], kap_base[oi], frac[oi], S0inv, ctx["omega"]) if len(oi) else (0.06, ctx["omega"])
    tau, om = hyper
    kap = kap_base + om ** 2 * frac
    lam = np.where(obs, tau ** 2 / (tau ** 2 + kap), 0.0)
    if len(oi):
        W = 1 / (tau ** 2 + kap[oi])
        Vb = np.linalg.inv(S0inv + (X[oi] * W[:, None]).T @ X[oi])
        bh = Vb @ ((X[oi] * W[:, None]).T @ (y - b24)[oi])
    else:
        Vb, bh = np.linalg.inv(S0inv), np.zeros(3)
    z = np.where(obs, y - b24, 0)
    theta = b24 + lam * z + (1 - lam) * (X @ bh)
    full = p >= 100
    theta = np.where(full, y, theta)
    vu = np.where(full, 0, (1 - lam) * tau ** 2)
    g = (E * np.where(full, 0, 1 - lam)) @ X
    R = np.maximum(E - n, 0)
    M = E @ theta
    V = g @ Vb @ g + (E ** 2) @ vu + ((0.10 * R) ** 2) @ (theta ** 2)
    tm, tv = tail(Tv, theta, ctx["delta"], ctx["ap"])
    return M + tm, np.sqrt(V + tv), Tv.sum(), hyper


def m_conformal(u, ctx, idx=None):
    n, m, p, b24, s20, tot24 = u["n"], u["m"], u["p"], u["b24"], u["s20"], u["tot24"]
    X = np.column_stack([np.ones_like(b24), b24, s20, np.log(tot24)])
    tr = (p >= 100) & (n >= MIN_N)
    ti = np.flatnonzero(tr) if idx is None else np.asarray([i for i in idx if tr[i]])
    if len(ti) < 10:
        return np.nan, np.nan, np.nan
    y, lt = m / np.maximum(n, 1), np.log(np.maximum(n, 1) / tot24)
    Xt = X[ti]
    A = np.linalg.inv(Xt.T @ Xt + 1e-6 * np.eye(4))
    h = np.einsum("ij,jk,ik->i", Xt, A, Xt)
    bs, bt = A @ Xt.T @ y[ti], A @ Xt.T @ lt[ti]
    es = (y[ti] - Xt @ bs) / (1 - h)                               # leave-one-out residuals
    et = (lt[ti] - Xt @ bt) / (1 - h)
    k = len(ti)
    lev = min(1, np.ceil(0.9 * (k + 1)) / k)
    qs, qt = np.quantile(np.abs(es), lev), np.quantile(np.abs(et), lev)   # conformal 90% half-widths
    sd_s, sd_t = qs / norm.ppf(0.95), qt / norm.ppf(0.95)
    nr = ~tr
    yh = X @ bs + es.mean()
    Ehc, Tv = anchor(u, ctx, np.where(nr, np.maximum(tot24 * np.exp(X @ bt), n), n))
    Eh = Ehc
    fm = np.where(nr, np.clip(Eh * yh, m - (Eh - n), m + (Eh - n)), m)    # whole-unit prediction, bounded by its count
    M = fm.sum()
    V = ((Ehc * sd_s) ** 2 * nr).sum() + ((Ehc * nr).sum() * es.std() / np.sqrt(k)) ** 2 + ((yh * Ehc * sd_t) ** 2 * nr).sum()
    share = np.where(nr, yh, y)
    tm, tv = tail(Tv, share, ctx["delta"], ctx["ap"])
    return M + tm, np.sqrt(V + tv), Tv.sum()


def P(M, S):
    return float(norm.cdf(M / S)) if S > 0 else float(M > 0)


# ---------------------------------------------------------------- run
def run():
    cc = counts()
    base = baseline_2024()
    s20, delta, omega = ms2020()
    nyt = nyt2026()
    k = D.pull_kalshi().set_index("time_utc").kalshi_colom_pct / 100
    ap = nyt.dropna(subset=["ap_expected"])
    fips = np.sort(cc.fips.unique())
    base, s20 = base.loc[fips], s20.reindex(fips)
    rows = []
    snaps = {t: g.set_index("fips").loc[fips] for t, g in cc[cc.t <= D.KALSHI_CLOSE].groupby("t")}
    st = sorted(snaps)
    apchg = ap[ap.ap_expected.diff().fillna(1) != 0]
    events = [(t, "count") for t in st] + [(t, "AP expected vote") for t in apchg.t if st[0] < t <= D.KALSHI_CLOSE]
    for t, kind in sorted(events):
        g = snaps[max(x for x in st if x <= t)]
        n = (g.c + g.h + g.p).to_numpy(float)
        u = {"n": n, "m": (g.c - g.h).to_numpy(float), "p": g.pct.to_numpy(float) / 100, "b24": base.b24.to_numpy(),
             "s20": s20.to_numpy(), "tot24": base.tot24.to_numpy(float)}
        u["Tvec"] = None
        if (u["p"] >= 1).sum() == 0 and u["p"].max() <= 0.99 and u["p"].min() > 0.5:
            # Expected-vote era: percent_reporting is now AP's expected-vote share per county (capped at 99%). All
            # precincts are in; what is left in each county is its late ballots, n/eevp - n.
            u["Tvec"] = n / u["p"] - n
            u["p"] = np.ones_like(n)
        u["p"] = np.where(u["p"] >= 1, 1.0, u["p"])
        full = u["p"] >= 1
        r = (n * full).sum() / max((u["tot24"] * full).sum(), 1) if full.any() else 0.75
        # partly in: blend the precinct extrapolation with 2024 turnout, weighted by how much is in (n/p is wild when
        # p is small); not yet in: 2024 turnout x tonight's turnout ratio
        u["E"] = np.where(full, n, np.where((u["p"] > 0) & (n > 0), n + (1 - u["p"]) * np.maximum(u["tot24"] * r, n),
                                            u["tot24"] * r))
        u["p"] = u["p"] * 100
        prior = ap[ap.t <= t]
        ctx = {"ap": float((prior if len(prior) else ap).ap_expected.iloc[-1]), "delta": delta, "omega": omega}
        row = {"t_utc": t, "t_et": t.tz_convert(ET).strftime("%Y-%m-%d %H:%M:%S"), "update": kind,
               "colom_minus_hs": int(u["m"].sum()),
               "counted": int(n.sum()), "ap_expected": ctx["ap"]}
        for lag in (0, 5, 10):
            row[f"kalshi_{lag}"] = float(k.asof(t + pd.Timedelta(minutes=lag)))
        obs_all = np.arange(len(n))
        M1, S1, T1 = m_simple(u, ctx)
        M2, S2, T2, hyp = m_hier(u, ctx)
        M3, S3, T3 = m_conformal(u, ctx)
        boots = {1: [], 2: [], 3: []}
        for _ in range(B):
            idx = rng.choice(obs_all, len(obs_all))
            boots[1].append(P(*m_simple(u, ctx, idx)[:2]))
            boots[2].append(P(*m_hier(u, ctx, idx, hyp)[:2]))
            b3 = m_conformal(u, ctx, idx)
            boots[3].append(P(*b3[:2]) if np.isfinite(b3[0]) else np.nan)
        for j, (M, S, T) in {1: (M1, S1, T1), 2: (M2, S2, T2), 3: (M3, S3, T3)}.items():
            row[f"p{j}"] = P(M, S) if np.isfinite(M) else np.nan
            bb = np.array(boots[j], float)
            bb = bb[np.isfinite(bb)]
            enough = len(bb) > B / 2
            row[f"p{j}_lo"], row[f"p{j}_hi"] = (np.quantile(bb, 0.05), np.quantile(bb, 0.95)) if enough else (np.nan, np.nan)
            row[f"p{j}_q25"], row[f"p{j}_q75"] = (np.quantile(bb, 0.25), np.quantile(bb, 0.75)) if enough else (np.nan, np.nan)
            row[f"margin{j}"], row[f"sd{j}"], row[f"tail{j}"] = M, S, T
        row["tau"], row["omega"] = hyp
        rows.append(row)
    out = pd.DataFrame(rows)
    out.round(4).to_csv(os.path.join(HERE, "data", "ms_models_by_update.csv"), index=False)
    return out, nyt, k


NAMES = {1: "Simple county model", 2: "Hierarchical Bayesian swing model", 3: "Conformal regression (WaPo-style)"}


def fit_table(out):
    lg = lambda x: np.log(np.clip(x, 0.01, 0.99) / (1 - np.clip(x, 0.01, 0.99)))
    rows = []
    for j in NAMES:
        for wname, sel in {"election night (to 6pm Nov 4)": out.t_utc <= D.NIGHT1,
                           "1. Colom behind (9:52pm-12:56am)": out.t_utc < FLIP,
                           "2. Colom +28 to +1,751 (12:56am-6pm Nov 4)": (out.t_utc >= FLIP) & (out.t_utc <= D.NIGHT1),
                           "3. Nov 5 to market close": out.t_utc > D.NIGHT1}.items():
            x = out[sel & out[f"p{j}"].notna()]
            for lag in (0, 5, 10):
                kk = x[f"kalshi_{lag}"]
                slope, icpt = np.polyfit(lg(x[f"p{j}"]), lg(kk), 1) if len(x) > 2 else (np.nan, np.nan)
                rows.append({"model": NAMES[j], "window": wname, "lag_min": lag, "updates": len(x),
                             "mean_kalshi": round(kk.mean(), 3), "mean_model": round(x[f"p{j}"].mean(), 3),
                             "mean_abs_gap_pts": round(100 * (kk - x[f"p{j}"]).abs().mean(), 1),
                             "logit_slope": round(slope, 2), "logit_intercept": round(icpt, 2)})
    f = pd.DataFrame(rows)
    f.to_csv(os.path.join(HERE, "data", "ms_models_fit.csv"), index=False)
    return f


# ---------------------------------------------------------------- graphs
MCOL = {1: "#111111", 2: "#d9480f", 3: "#ae3ec9"}
NYTC = "#f2c200"


ZOOM = (pd.Timestamp("2026-11-04 02:30", tz="UTC"), pd.Timestamp("2026-11-04 06:30", tz="UTC"))   # 9:30pm-1:30am ET
REST = (ZOOM[1], D.NIGHT1)                                                                          # 1:30am-6pm ET


def panel(ax, out, nyt, k, which, x0, x1, tick, show_y):
    ax.set_facecolor(D.SURF)
    # background: share of votes counted at each count update, each bar held until the next one
    st = counts_state()
    st = st[st.t <= x1]
    start, end = st.t.clip(lower=x0), st.t.shift(-1).fillna(x1).clip(upper=x1)
    keep = end > x0
    st, start, end = st[keep], start[keep], end[keep]
    tot = st.c + st.h + st.p
    xs, w = mdates.date2num(start), mdates.date2num(end) - mdates.date2num(start)
    pc, ph, pp = 100 * st.c / tot, 100 * st.h / tot, 100 * st.p / tot
    kw = dict(align="edge", linewidth=0, alpha=0.26)
    ax.bar(xs, pc, w, color=D.COLOM, **kw)
    ax.bar(xs, ph, w, bottom=pc, color=D.HYDE, **kw)
    ax.bar(xs, pp, w, bottom=pc + ph, color=D.PINK, **kw)
    ax.axhline(50, color=D.INK2, lw=0.6, ls=":", zorder=1)
    for t, label, where in D.EVENTS:
        t = pd.Timestamp(t, tz="UTC")
        if "n" in where and x0 <= t <= x1:
            ax.axvline(t, color=D.INK, lw=0.8, ls=(0, (4, 3)), zorder=2)
            ax.text(t, 99, label + " ", rotation=90, ha="right", va="top", fontsize=8, color=D.INK, zorder=9,
                    bbox=dict(boxstyle="square,pad=0.15", fc=D.SURF, ec="none", alpha=0.85))
    o = out[(out.t_utc >= x0) & (out.t_utc <= x1)]
    cu, au = o[o["update"] == "count"].t_utc, o[o["update"] != "count"].t_utc
    ax.vlines(cu, 0, 2.4, color=D.INK, lw=0.7, zorder=6)                       # count updates
    ax.vlines(au, 0, 5, color=NYTC, lw=2, zorder=6)                            # AP expected-vote updates
    kk = k[(k.index >= x0 - pd.Timedelta(minutes=1)) & (k.index <= x1)]
    ax.step(kk.index, kk * 100, where="post", color=D.KAL, lw=2.2, zorder=5,
            path_effects=[pe.Stroke(linewidth=4.4, foreground=D.SURF), pe.Normal()])
    span = (x1 - x0).total_seconds()
    for j in which:
        x = out[out[f"p{j}"].notna()]
        # carry the line in from the last update before the panel and out to the panel's edge
        before, inside = x[x.t_utc < x0].tail(1), x[(x.t_utc >= x0) & (x.t_utc <= x1)]
        tt = inside.t_utc + pd.Timedelta(seconds=(j - 2) * span / 1400 if len(which) > 1 else 0)
        lx = ([x0] if len(before) else []) + list(tt) + [x1]
        last_in = inside[f"p{j}"].iloc[-1] if len(inside) else (before[f"p{j}"].iloc[-1] if len(before) else np.nan)
        ly = ([100 * before[f"p{j}"].iloc[-1]] if len(before) else []) + list(100 * inside[f"p{j}"]) + [100 * last_in]
        # 90% band: shaded, joined linearly between updates like the line
        def ext(col):
            last = inside[col].iloc[-1] if len(inside) else (before[col].iloc[-1] if len(before) else np.nan)
            return np.array(([before[col].iloc[-1]] if len(before) else []) + list(inside[col]) + [last], float) * 100
        # conformal: 50% range instead of 90% (see the footnote); the others: 90%
        lo, hi = (ext(f"p{j}_q25"), ext(f"p{j}_q75")) if j == 3 else (ext(f"p{j}_lo"), ext(f"p{j}_hi"))
        ok = np.isfinite(lo) & np.isfinite(hi)
        ax.fill_between(mdates.date2num(pd.DatetimeIndex(lx)), lo, hi, where=ok, color=MCOL[j], alpha=0.18, lw=0, zorder=3)
        ax.plot(lx, ly, color=MCOL[j], lw=1.4, zorder=5, path_effects=[pe.Stroke(linewidth=3, foreground=D.SURF, alpha=0.7), pe.Normal()])
        ax.plot(tt, 100 * inside[f"p{j}"], "o", ms=2.4, color=MCOL[j], zorder=5)
    if len(which) > 1:
        n_ = nyt[nyt.nyt_p.notna()].drop_duplicates("run")
        n_ = n_[(n_.t_model >= x0) & (n_.t_model <= x1)]
        ax.scatter(n_.t_model, 100 * n_.nyt_p, marker="*", s=190, color=NYTC, edgecolor=D.INK, lw=0.8, zorder=8)
    ax.set_ylim(0, 100); ax.set_yticks(range(0, 101, 25))
    if show_y:
        ax.set_ylabel("percent")
    else:
        ax.tick_params(labelleft=False)
    ax.set_xlim(x0, x1)
    ax.xaxis.set_major_locator(tick)
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%-I:%M %p\n%b %-d", tz=ET))


def draw(out, nyt, k, which, path, title):
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10, "axes.edgecolor": D.INK2, "axes.labelcolor": D.INK2,
                         "xtick.color": D.INK2, "ytick.color": D.INK2, "axes.spines.top": False, "axes.spines.right": False})
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(15, 7.6), gridspec_kw={"width_ratios": [1.7, 1], "wspace": 0.03})
    fig.patch.set_facecolor(D.SURF)
    panel(a1, out, nyt, k, which, *ZOOM, mdates.MinuteLocator(byminute=[0, 30], tz=ET), True)
    panel(a2, out, nyt, k, which, *REST, mdates.HourLocator(byhour=range(0, 24, 3), tz=ET), False)
    a1.set_title("9:30pm - 1:30am ET: where ~80 count updates land", loc="left", fontsize=10, color=D.INK2)
    a2.set_title("1:30am - 6pm ET Nov 4", loc="left", fontsize=10, color=D.INK2)
    fig.suptitle(title, x=0.01, ha="left", fontsize=13, color=D.INK)
    handles = [Line2D([], [], color=D.KAL, lw=2.2, label="Kalshi: chance Colom wins")]
    handles += [Line2D([], [], color=MCOL[j], lw=1.4, marker="o", ms=3, label=NAMES[j] + ("*" if j == 3 else "") + ": P(Colom wins)")
                for j in which]
    if len(which) > 1:
        handles.append(Line2D([], [], ls="", marker="*", ms=13, mfc=NYTC, mec=D.INK, label="NYT live model, as published (at its run time; last run 3am)"))
    handles += [Patch(color=D.INK2, alpha=0.22, label="band: 90% range when counties are resampled")]
    if 3 in which:
        handles.append(Patch(color=MCOL[3], alpha=0.22, label="*conformal band: 50% range, not 90% (see note)"))
    handles += [
                Line2D([], [], color=D.INK, lw=0.8, marker="|", ls="", ms=8, label="tick: count update (civicAPI)"),
                Line2D([], [], color=NYTC, lw=2, marker="|", ls="", ms=11, mew=2, label="tick: AP expected vote changes"),
                Patch(color=D.COLOM, alpha=0.26, label="Colom % of votes counted"),
                Patch(color=D.HYDE, alpha=0.26, label="Hyde-Smith %"), Patch(color=D.PINK, alpha=0.26, label="Pinkins %")]
    fig.legend(handles=handles, loc="lower center", bbox_to_anchor=(0.5, 0.05), ncol=3, fontsize=8.5, frameon=False)
    fig.text(0.01, 0.008, "Models use only what was public at each update: civicAPI county counts, 2024 and 2020 results, "
             "AP's expected vote. Lines join the updates linearly. Kalshi: SENATEMS-26-D mid, 1-min. Times ET.",
             fontsize=7.5, color=D.INK2)
    if 3 in which:
        fig.text(0.01, 0.028, "*The conformal model learns only from counties that are fully counted. Before about 1am only a "
                 "handful were, so its 90% range spans almost 0-100% and would cover the chart; its band shows the 50% range "
                 "instead (the 90% range is in data/ms_models_by_update.csv).", fontsize=7.5, color=D.INK2)
    fig.subplots_adjust(left=0.05, right=0.975, top=0.88, bottom=0.26)
    fig.savefig(path, dpi=150, facecolor=D.SURF)
    plt.close(fig)
    print("saved", os.path.relpath(path, HERE))


_STATE = None


def counts_state():
    global _STATE
    if _STATE is None:
        _STATE = counts().groupby("t")[["c", "h", "p"]].sum().reset_index().sort_values("t")
    return _STATE


def main():
    out, nyt, k = run()
    f = fit_table(out)
    pd.set_option("display.width", 220)
    print(f[f.lag_min == 5].to_string(index=False))
    show = out[out.t_et.str[11:16].isin(["21:52", "22:35", "23:00", "23:52", "00:56", "03:03", "12:42", "14:16", "17:52"])]
    print(show[["t_et", "update", "colom_minus_hs", "kalshi_5", "p1", "p2", "p3", "margin1", "margin2", "margin3", "tail2", "tau", "omega"]]
          .round(3).to_string(index=False))
    print(nyt.dropna(subset=["nyt_p"]).drop_duplicates("run")[["t", "ap_expected", "nyt_p"]].to_string(index=False))
    draw(out, nyt, k, [1], os.path.join(HERE, "plots", "ms_model_simple_vs_kalshi.png"),
         "Mississippi Senate 2026, election night: simple county model vs Kalshi, at each count update")
    draw(out, nyt, k, [1, 2, 3], os.path.join(HERE, "plots", "ms_models_vs_kalshi.png"),
         "Mississippi Senate 2026, election night: public models vs Kalshi, at each count update")


if __name__ == "__main__":
    main()
