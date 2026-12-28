# Step: PA 2024 loaders and models (testbed copy of ../pa2024_trump_graph.py). Status: tool.  Index: SCRIPTS.md
"""Testbed copy of ../pa2024_trump_graph.py (same code; cache in kalshi/pa2024/, plot in plots/), so testbed scripts
run from the instinct branch alone.

Pennsylvania 2024 (Trump vs Harris): public models vs Kalshi on election night. One file, no project imports.

    1. GRAB DATA     Kalshi 1-minute prices, NYT's live state results, Pennsylvania's own county results, past results
    2. MODELS        Hierarchical Bayesian swing model and Conformal regression (WaPo-style), the two statistical county
                     models from plots/ms_models_vs_kalshi.png; two statewide remaining-vote models; NYT's own model
    3. RUN           run every model at every update
    4. PLOT          Kalshi line, model lines, vote-share bars, and a ticker strip of when new info arrived

Data (all public, no keys; downloads are cached in kalshi/pa2024/, so later runs are instant):
  - Kalshi market PRESPARTYPA-24-R ("Republican wins PA"), 1-minute candles, historical API.
  - NYT results-president.json (state totals, AP's expected total vote, NYT's model), from Wayback Machine captures and
    the git history of github.com/alex/nyt-2024-election-scraper; timed at AP's own update time.
  - Pennsylvania Department of State results site (electionreturns.pa.gov, GetCountyBreak, President), 51 Wayback
    captures from 7:45pm to 3:47am ET: every county's votes per candidate. Timed at the capture (first-seen) time.
  - County presidential results 2020 and 2016 (github.com/tonmcg/US_County_Level_Election_Results_08-24): baselines.

Usage:  .venv/bin/python pa2024_core.py      (needs numpy, pandas, scipy, matplotlib; e.g. instinct_testbed/.venv/bin/python)
Output: plots/pa2024_trump_models_vs_kalshi.png (in instinct_testbed)
"""
import gzip
import io
import warnings
import json
import os
import time
import urllib.parse
import urllib.request

import numpy as np
import pandas as pd
from scipy.stats import norm
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
from matplotlib.patches import Patch

warnings.filterwarnings("ignore", category=RuntimeWarning)   # numpy linear-algebra false alarms on macOS

HERE = os.path.dirname(os.path.abspath(__file__))
CACHE = os.path.join(HERE, "kalshi", "pa2024")             # testbed cache (gitignored)
OUT = os.path.join(HERE, "plots", "pa2024_trump_models_vs_kalshi.png")   # testbed plots/
ET = "America/New_York"
RACE = "PA-G-P-2024-11-05"
NYT_URL = "https://static01.nyt.com/elections-assets/pages/data/2024-11-05/results-president.json"
SCRAPER = "alex/nyt-2024-election-scraper"
KALSHI = "https://api.elections.kalshi.com/trade-api/v2/historical/markets/PRESPARTYPA-24-R/candlesticks"
PADOS = "www.electionreturns.pa.gov/api/ElectionReturn/GetCountyBreak"
TONMCG = "https://raw.githubusercontent.com/tonmcg/US_County_Level_Election_Results_08-24/master/{}_US_County_Level_Presidential_Results.csv"


# =============================================================================================== 1. GRAB DATA
def fetch(url):
    """GET a URL (retries), un-gzip if needed, return bytes."""
    for i in range(5):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "research-script"})
            b = urllib.request.urlopen(req, timeout=90).read()
            return gzip.decompress(b) if b[:2] == b"\x1f\x8b" else b
        except Exception:
            time.sleep(3 * (i + 1))
    raise RuntimeError(f"could not fetch {url}")


def cached(name, url, check_json=True):
    """Return the bytes of data/raw/pa2024/<name>, downloading it first if it isn't there."""
    path = os.path.join(CACHE, name)
    if not os.path.exists(path):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        body = fetch(url)
        if check_json:
            json.loads(body)                               # only cache valid JSON
        open(path, "wb").write(body)
        time.sleep(1)                                      # be polite to the Wayback Machine
    return open(path, "rb").read()


cached_json = lambda name, url: json.loads(cached(name, url))


def get_kalshi():
    """Kalshi P(Trump wins PA), one value per minute: bid/ask midpoint, else the last trade."""
    a, b = int(pd.Timestamp("2024-11-05 22:00", tz="UTC").timestamp()), int(pd.Timestamp("2024-11-06 18:00", tz="UTC").timestamp())
    candles = []
    for s in range(a, b, 4000 * 60):                       # the API returns at most ~5000 candles per call
        e = min(b, s + 4000 * 60)
        candles += cached_json(f"kalshi_{s}.json", f"{KALSHI}?start_ts={s}&end_ts={e}&period_interval=1").get("candlesticks", [])
    num = lambda d, k: float(d[k]) if d and d.get(k) not in (None, "") else np.nan
    rows = []
    for c in candles:
        bid, ask, last = num(c.get("yes_bid"), "close"), num(c.get("yes_ask"), "close"), num(c.get("price"), "close")
        p = (bid + ask) / 2 if bid > 0 and ask < 1 else last
        rows.append((pd.to_datetime(c["end_period_ts"], unit="s", utc=True), p))
    return pd.Series(dict(rows)).sort_index().ffill()


def get_state_counts():
    """NYT's results file, every archived copy: PA's counted votes, AP's expected total, NYT's P(Harris), AP's update time."""
    files = {}
    cdx = cached_json("wayback_index.json", "https://web.archive.org/cdx/search/cdx?url=" + NYT_URL[8:] +
                      "&from=20241106005500&to=20241106130000&output=json&filter=statuscode:200&fl=timestamp")
    for (ts,) in cdx[1:]:
        try:
            cached(f"wayback/{ts}.json", f"https://web.archive.org/web/{ts}id_/{NYT_URL}")
            files[pd.Timestamp(ts, tz="UTC")] = f"wayback/{ts}.json"
        except Exception:
            print("  skipped NYT capture", ts)
    for c in cached_json("scraper_commits.json", f"https://api.github.com/repos/{SCRAPER}/commits?path=results.json&per_page=100"):
        cached(f"scraper/{c['sha']}.json", f"https://raw.githubusercontent.com/{SCRAPER}/{c['sha']}/results.json")
        files[pd.Timestamp(c["commit"]["committer"]["date"]).tz_convert("UTC")] = f"scraper/{c['sha']}.json"
    rows, call = [], None
    for seen, name in sorted(files.items()):
        race = next(r for r in json.load(open(os.path.join(CACHE, name)))["races"] if r["nyt_id"] == RACE)
        pa = next(u for u in race["reporting_units"] if u["level"] == "state")
        cand = {c["nyt_id"]: c for c in pa["candidates"]}
        nyt = cand["harris-k"].get("nyt_model_estimates") or {}
        t = pd.Timestamp(pa["provider_updated_at"]) if pa.get("provider_updated_at") else seen   # AP's own update time
        rows.append({"t": min(t, seen), "harris": cand["harris-k"]["votes"]["total"], "trump": cand["trump-d"]["votes"]["total"],
                     "counted": pa["total_votes"], "expected": pa["total_expected_vote"], "nyt_p": nyt.get("win_probability"),
                     "nyt_run": nyt.get("id")})
        call = call or ((race.get("outcome") or {}).get("winner_accepted_at") or [None])[0]
    df = pd.DataFrame(rows).sort_values("t")
    df = df[df.counted > 0].drop_duplicates(["harris", "trump", "counted", "expected", "nyt_run"]).reset_index(drop=True)
    return df, pd.Timestamp(call)


def get_county_counts():
    """Pennsylvania's own results site, every archived copy: one row per (capture time, county)."""
    cdx = cached_json("pados_index.json", "https://web.archive.org/cdx/search/cdx?" + urllib.parse.urlencode(
        {"url": PADOS, "matchType": "prefix", "from": "20241105230000", "to": "20241106170000", "output": "json",
         "filter": "statuscode:200", "fl": "timestamp,original"}))
    rows = []
    for ts, url in cdx[1:]:
        q = urllib.parse.parse_qs(urllib.parse.urlparse(url).query)
        if q.get("officeId") != ["1"] or q.get("electionid") != ["105"]:             # President, Nov 2024 general
            continue
        try:
            d = cached_json(f"pados/{ts}.json", f"https://web.archive.org/web/{ts}id_/{url}")
        except Exception:
            print("  skipped PA capture", ts)
            continue
        d = json.loads(d) if isinstance(d, str) else d                              # the site double-encodes its JSON
        for county, cands in d["Election"]["Statewide"][0].items():
            v = {c["CandidateName"]: int(c["Votes"]) for c in cands}
            h = sum(x for k, x in v.items() if "HARRIS" in k)
            t = sum(x for k, x in v.items() if "TRUMP" in k)
            rows.append((pd.Timestamp(ts, tz="UTC"), county.title(), h, t, sum(v.values()) - h - t))
    df = pd.DataFrame(rows, columns=["t", "county", "harris", "trump", "other"]).drop_duplicates(["t", "county"])
    # keep a capture only if some county's numbers changed since the previous one
    wide = df.pivot(index="t", columns="county", values="harris").sort_index()
    changed = wide.diff().abs().sum(axis=1).fillna(1) > 0
    return df[df.t.isin(wide.index[changed])]


def get_baselines():
    """2020 and 2016 presidential results by PA county: Dem-minus-Rep share, and 2020 turnout."""
    out = {}
    for year in (2020, 2016):
        b = pd.read_csv(io.BytesIO(cached(f"pres{year}_county.csv", TONMCG.format(year), check_json=False)))
        b = b[(b.state_name if "state_name" in b else b.state_abbr.replace({"PA": "Pennsylvania"})) == "Pennsylvania"].copy()
        b["county"] = b.county_name.str.replace(" County", "", regex=False).str.title()
        b["share"] = (b.votes_dem - b.votes_gop) / b.total_votes
        out[year] = b.set_index("county")
    return out[2020].share, out[2020].total_votes, out[2016].share


# =============================================================================================== 2. MODELS
# ---- Statewide remaining-vote models (state totals only).
#   margin now m = Harris - Trump counted;  remaining R = AP expected total - counted
#   final margin M = m + R * lean,  sd = R * error,  P(Harris wins) = Phi(M / sd)
ERROR = 0.10        # statewide error in the lean of the remaining votes (the Mississippi simple model's statewide term)
LATE_LEAN = 0.121   # 2020 pattern: votes counted late leaned this much more Democratic (pooled across 10 states)
LATE_SD = 0.08


def statewide_counted_share(harris, trump, counted, expected):
    """The votes still out split exactly like the votes counted so far."""
    m, R = harris - trump, max(expected - counted, 0)
    sd = ERROR * R
    return norm.cdf((m + R * m / counted) / sd) if sd > 0 else float(m > 0)


def statewide_late_lean(harris, trump, counted, expected):
    """Same, but the votes still out lean 12 points more Democratic (2020's late-ballot pattern)."""
    m, R = harris - trump, max(expected - counted, 0)
    sd = np.hypot(ERROR, LATE_SD) * R
    return norm.cdf((m + R * (m / counted + LATE_LEAN)) / sd) if sd > 0 else float(m > 0)


# ---- County models, copied unchanged from models.py (the Mississippi graph). Per county arrays:
#   n votes counted, m Harris-minus-Trump counted, p % counted (0-100), E expected final total,
#   b24 = baseline share (here 2020 president), s20 = earlier share (here 2016 president), tot24 = baseline turnout (2020).
MIN_N, DELTA_SD, AP_SD = 200, 0.08, 0.02
DELTA, OMEGA = 0.121, 0.033   # late-ballot lean and partial-count noise, pooled from 10 states' 2020 counts (as in the 2026 runs)


def anchor(u, ctx, E):
    """Tie expected turnout to AP's expected total vote: the gap is split between late ballots in counties already fully
    counted and extra turnout in counties still counting."""
    n = u["n"]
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
    """Late ballots Tv per county, each leaning that county's share + delta. Returns their margin and its variance."""
    T = Tv.sum()
    sdT = AP_SD * ap
    lean = float(Tv @ share) / T + delta if T > 0 else delta
    var = (T ** 2) * DELTA_SD ** 2 + (lean ** 2) * sdT ** 2 + sdT ** 2 * DELTA_SD ** 2 + 0.15 ** 2 * float(Tv @ Tv)
    return T * lean, var


def eb_fit(z, X, kap_base, frac, S0inv, omega):
    """Maximum marginal likelihood for tau (sd of county effects), on a grid."""
    best = (-np.inf, None)
    S0 = np.linalg.inv(S0inv)
    for tau in np.linspace(0.01, 0.15, 29):
        C = X @ S0 @ X.T + np.diag(tau ** 2 + kap_base + omega ** 2 * frac)
        _, ld = np.linalg.slogdet(C)
        ll = -0.5 * (ld + z @ np.linalg.solve(C, z))
        if ll > best[0]:
            best = (ll, tau)
    return best[1]


def hierarchical_bayesian_swing(u, ctx):
    """Hierarchical Bayesian swing model (multilevel, partial pooling, empirical Bayes). Each county's final share =
    baseline + regression on (baseline, earlier-minus-baseline) + county effect (sd tau). A partial count is a noisy
    reading of the county's final share (noisier the less is counted), so it is shrunk toward the regression."""
    n, m, p, b24, s20 = u["n"], u["m"], u["p"], u["b24"], u["s20"]
    E, Tv = anchor(u, ctx, u["E"])
    X = np.column_stack([np.ones_like(b24), b24, s20 - b24])
    S0inv = np.diag(1 / np.array([0.10, 0.5, 1.0]) ** 2)
    obs = (n >= MIN_N) & (p > 0)
    oi = np.flatnonzero(obs)
    y = m / np.maximum(n, 1)
    kap_base = (1 - y ** 2) / np.maximum(n, 1)
    frac = (1 - np.minimum(p, 1)) / np.maximum(p, 0.05)
    tau = eb_fit((y - b24)[oi], X[oi], kap_base[oi], frac[oi], S0inv, OMEGA) if len(oi) else 0.06
    kap = kap_base + OMEGA ** 2 * frac
    lam = np.where(obs, tau ** 2 / (tau ** 2 + kap), 0.0)
    W = 1 / (tau ** 2 + kap[oi])
    Vb = np.linalg.inv(S0inv + (X[oi] * W[:, None]).T @ X[oi])
    bh = Vb @ ((X[oi] * W[:, None]).T @ (y - b24)[oi])
    theta = b24 + lam * np.where(obs, y - b24, 0) + (1 - lam) * (X @ bh)
    full = p >= 100
    theta = np.where(full, y, theta)
    vu = np.where(full, 0, (1 - lam) * tau ** 2)
    g = (E * np.where(full, 0, 1 - lam)) @ X
    R = np.maximum(E - n, 0)
    M = E @ theta
    V = g @ Vb @ g + (E ** 2) @ vu + ((0.10 * R) ** 2) @ (theta ** 2)
    tm, tv = tail(Tv, theta, DELTA, ctx["ap"])
    return norm.cdf((M + tm) / np.sqrt(V + tv))


def conformal_regression(u, ctx):
    """Conformal regression (the Washington Post live model's approach): train on fully counted counties (county share
    and log turnout on baseline, earlier share, log size), predict every other county as a whole, with errors from
    leave-one-out residuals calibrated so 90% intervals cover 90%. Needs at least 10 fully counted counties."""
    n, m, p, b24, s20, tot24 = u["n"], u["m"], u["p"], u["b24"], u["s20"], u["tot24"]
    X = np.column_stack([np.ones_like(b24), b24, s20, np.log(tot24)])
    ti = np.flatnonzero((p >= 100) & (n >= MIN_N))
    if len(ti) < 10:
        return np.nan
    y, lt = m / np.maximum(n, 1), np.log(np.maximum(n, 1) / tot24)
    Xt = X[ti]
    A = np.linalg.inv(Xt.T @ Xt + 1e-6 * np.eye(4))
    h = np.einsum("ij,jk,ik->i", Xt, A, Xt)
    bs, bt = A @ Xt.T @ y[ti], A @ Xt.T @ lt[ti]
    es, et = (y[ti] - Xt @ bs) / (1 - h), (lt[ti] - Xt @ bt) / (1 - h)          # leave-one-out residuals
    k = len(ti)
    lev = min(1, np.ceil(0.9 * (k + 1)) / k)
    sd_s, sd_t = np.quantile(np.abs(es), lev) / norm.ppf(0.95), np.quantile(np.abs(et), lev) / norm.ppf(0.95)
    nr = p < 100
    yh = X @ bs + es.mean()
    Eh, Tv = anchor(u, ctx, np.where(nr, np.maximum(tot24 * np.exp(X @ bt), n), n))
    fm = np.where(nr, np.clip(Eh * yh, m - (Eh - n), m + (Eh - n)), m)
    V = ((Eh * sd_s) ** 2 * nr).sum() + ((Eh * nr).sum() * es.std() / np.sqrt(k)) ** 2 + ((yh * Eh * sd_t) ** 2 * nr).sum()
    tm, tv = tail(Tv, np.where(nr, yh, y), DELTA, ctx["ap"])
    return norm.cdf((fm.sum() + tm) / np.sqrt(V + tv))


# NYT's live model is not ours: its win probability is shown exactly as NYT published it.


# =============================================================================================== 3. RUN
FULL_AT = 0.98   # PA's site gives no % reporting: a county counts as fully in at 98% of its expected total


def run():
    state, call = get_state_counts()
    counties = get_county_counts()
    base, turnout20, base16 = get_baselines()
    kalshi = 1 - get_kalshi()                                                      # P(Harris)

    # statewide models, at every AP state update
    state["statewide_counted_share"] = [statewide_counted_share(r.harris, r.trump, r.counted, r.expected) for r in state.itertuples()]
    state["statewide_late_lean"] = [statewide_late_lean(r.harris, r.trump, r.counted, r.expected) for r in state.itertuples()]

    # county models, at every PA county capture
    names = sorted(set(counties.county) & set(base.index))
    rows = []
    for t, g in counties.groupby("t"):
        g = g.set_index("county").reindex(names).fillna(0)
        ap = float(state.expected[state.t <= t].iloc[-1]) if (state.t <= t).any() else float(state.expected.iloc[0])
        E = turnout20.loc[names].to_numpy(float) * ap / turnout20.loc[names].sum()  # expected county totals, scaled to AP
        n = (g.harris + g.trump + g.other).to_numpy(float)
        frac = n / E
        full = frac >= FULL_AT
        u = {"n": n, "m": (g.harris - g.trump).to_numpy(float), "p": np.where(full, 100, 100 * np.minimum(frac, 0.99)),
             "E": np.where(full, n, np.maximum(E, n)), "b24": base.loc[names].to_numpy(), "s20": base16.loc[names].to_numpy(),
             "tot24": turnout20.loc[names].to_numpy(float)}
        ctx = {"ap": ap}
        rows.append({"t": t, "hierarchical": hierarchical_bayesian_swing(u, ctx), "conformal": conformal_regression(u, ctx),
                     "full_counties": int(full.sum()), "counted": int(n.sum())})
    cm = pd.DataFrame(rows)

    # what new information arrived when (ticker strip)
    ticks = {"county counts": list(cm.t), "state count": [], "AP exp. vote": [], "NYT run": [], "AP call": [call]}
    prev = None
    for r in state.itertuples():
        if prev is None or (r.harris, r.trump) != (prev.harris, prev.trump):
            ticks["state count"].append(r.t)
        if prev is not None and r.expected != prev.expected:
            ticks["AP exp. vote"].append(r.t)
        if prev is not None and r.nyt_run != prev.nyt_run:
            ticks["NYT run"].append(r.t)
        prev = r

    # scores: Brier against the outcome (Harris lost, so 0), at each update up to the AP call
    print(f"{len(state)} state updates, {len(cm)} county captures ({cm.t.min().tz_convert(ET):%-I:%M %p} - "
          f"{cm.t.max().tz_convert(ET):%-I:%M %p} ET); AP call {call.tz_convert(ET):%-I:%M %p} ET")
    print(f"  fully counted counties (>= {FULL_AT:.0%} of expected): first 10 at "
          f"{cm.t[cm.full_counties >= 10].min().tz_convert(ET) if (cm.full_counties >= 10).any() else 'never'}")
    sb, cb = state[state.t <= call], cm[cm.t <= call]
    for frame, col, name in [(sb, "statewide_counted_share", "Statewide counted-share model"),
                             (sb, "statewide_late_lean", "Statewide late-ballot-lean model"),
                             (cb, "hierarchical", "Hierarchical Bayesian swing model"), (cb, "conformal", "Conformal regression"),
                             (sb, "nyt_p", "NYT live model")]:
        x = frame[col].dropna()
        k = np.array([kalshi.asof(t + pd.Timedelta(minutes=5)) for t in frame.t[x.index]])
        print(f"  {name:34s} updates {len(x):3d}  Brier {np.mean(x ** 2):.3f}  (Kalshi at the same times {np.mean(k ** 2):.3f})  "
              f"highest P(Harris) {x.max():.2f}")
    return state, cm, counties, kalshi, ticks, call


# =============================================================================================== 4. PLOT
COL = {"kalshi": "#16a34a", "hierarchical": "#d9480f", "conformal": "#ae3ec9", "statewide_counted_share": "#111111",
       "statewide_late_lean": "#8a8986", "nyt_p": "#e0b000", "harris": "#2a78d6", "trump": "#d64545"}
TICK_STYLE = {"county counts": ("|", "#0e7490", 11), "state count": ("|", "#0b0b0b", 9), "AP exp. vote": ("s", "#f2c200", 5),
              "NYT run": ("*", "#f2c200", 9), "AP call": ("v", "#c2255c", 7)}


def plot(state, cm, counties, kalshi, ticks, call):
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10, "axes.spines.top": False, "axes.spines.right": False})
    fig, (ax, strip) = plt.subplots(2, 1, figsize=(14, 9), sharex=True, gridspec_kw={"height_ratios": [6, 1.2], "hspace": 0.05})
    x0, x1 = pd.Timestamp("2024-11-06 00:45", tz="UTC"), pd.Timestamp("2024-11-06 09:00", tz="UTC")     # 7:45pm - 4am ET

    # background: Harris / Trump share of the votes counted so far (AP state count)
    t, t_next = state.t, state.t.shift(-1).fillna(x1)
    w = mdates.date2num(t_next) - mdates.date2num(t)
    harris_pct, trump_pct = 100 * state.harris / state.counted, 100 * state.trump / state.counted
    ax.bar(mdates.date2num(t), harris_pct, w, align="edge", color=COL["harris"], alpha=0.2, lw=0)
    ax.bar(mdates.date2num(t), trump_pct, w, bottom=harris_pct, align="edge", color=COL["trump"], alpha=0.2, lw=0)

    k = kalshi[(kalshi.index >= x0) & (kalshi.index <= x1)]
    ax.step(k.index, 100 * k, where="post", color=COL["kalshi"], lw=2.6, label="Kalshi: chance Harris wins", zorder=6)
    ax.plot(cm.t, 100 * cm.hierarchical, "-o", ms=3, lw=1.6, color=COL["hierarchical"], zorder=5,
            label="Hierarchical Bayesian swing model (county counts, PA Dept. of State)")
    cc = cm.dropna(subset=["conformal"])
    ax.plot(cc.t, 100 * cc.conformal, "-o", ms=3, lw=1.6, color=COL["conformal"], zorder=5,
            label="Conformal regression, WaPo-style (county counts; starts once 10 counties are fully in)")
    ax.plot(state.t, 100 * state.statewide_counted_share, "-", lw=1.1, color=COL["statewide_counted_share"], zorder=4,
            label="Statewide counted-share model: votes still out split like counted ones")
    ax.plot(state.t, 100 * state.statewide_late_lean, "--", lw=1.1, color=COL["statewide_late_lean"], zorder=4,
            label="Statewide late-ballot-lean model: same, + 12 pts Democratic lean (2020 pattern)")
    ax.step(state.t, 100 * state.nyt_p, where="post", lw=1.6, color=COL["nyt_p"], zorder=4, label="NYT live model, as published")
    ax.axhline(50, color="#52514e", lw=0.6, ls=":")
    ax.axvline(call, color="black", lw=0.8, ls="--")
    ax.text(call, 98, "AP calls PA for Trump ", rotation=90, ha="right", va="top", fontsize=8.5)
    ax.set_ylim(0, 100)
    ax.set_ylabel("P(Harris wins), %   |   bars: share of votes counted")
    ax.set_xlim(x0, x1)

    for row, (kind, times) in enumerate(ticks.items()):
        marker, color, size = TICK_STYLE[kind]
        strip.plot(times, [-row] * len(times), ls="", marker=marker, color=color, ms=size,
                   mec="black" if marker not in "|" else color, mew=0.7 if marker != "|" else 1.6)
    strip.set_yticks([-i for i in range(len(ticks))], list(ticks))
    strip.set_ylim(-len(ticks) + 0.4, 0.6)
    strip.tick_params(axis="y", length=0, labelsize=8)
    strip.spines["left"].set_visible(False)
    strip.xaxis.set_major_locator(mdates.HourLocator(tz=ET))
    strip.xaxis.set_major_formatter(mdates.DateFormatter("%-I %p", tz=ET))
    strip.set_xlabel("Election night, Nov 5-6 2024 (Eastern time). Strip: when each kind of new public information arrived.")

    handles = ax.get_legend_handles_labels()[0] + [Patch(color=COL["harris"], alpha=0.3, label="Harris share counted"),
                                                   Patch(color=COL["trump"], alpha=0.3, label="Trump share counted")]
    ax.legend(handles=handles, loc="center right", bbox_to_anchor=(1.0, 0.5), fontsize=8, frameon=True, framealpha=0.92)
    fig.suptitle("Pennsylvania president 2024 (Trump won by 1.7 pts): public models vs Kalshi, at each update", x=0.01, ha="left", fontsize=13)
    fig.text(0.01, 0.028, f"County models: PA Dept. of State county counts ({len(cm)} archived captures with new numbers, timed at capture), 2020 and 2016 county "
             "results as baselines, county totals scaled to AP's expected vote (the site gives no % reporting).", fontsize=7.8, color="#52514e")
    fig.text(0.01, 0.01, "Statewide models and NYT: NYT/AP state totals, timed at AP's update time. Pennsylvania counts mail ballots first, "
             "and they ran heavily for Harris.", fontsize=7.8, color="#52514e")
    fig.subplots_adjust(left=0.09, right=0.98, top=0.93, bottom=0.13)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    fig.savefig(OUT, dpi=150)
    print("saved", os.path.relpath(OUT, HERE))


if __name__ == "__main__":
    plot(*run())
