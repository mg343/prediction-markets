# Step: README part 7: county model plus a swept late-ballot size vs Kalshi. Status: superseded by ../models.py (README part 9).  Index: SCRIPTS.md
"""The core test: if smart money trades on public information, Kalshi's price should track a public model's P(win)
at every discrete count update (allowing a small lag).

Public model ("Tier 1b") at each civicAPI count update t, using only what was public at t:
  1. Tier 1: remaining votes from % reporting (2024 baseline for unreported counties); each county's remaining votes
     lean like its counted votes.
  2. Late-ballot tail: ballots that keep arriving after a county shows 100% (absentee / affidavit / cured).
     - lean: county's current margin share + delta. delta comes from the SAME seat in 2020 (Hyde-Smith vs Espy), measured
       from NYT Wayback captures: ballots added after each county showed all precincts reporting were +0.172 bluer
       (margin share) than that county's count at that point (66 of 73 counties bluer). Public before 2026.
       Uncertainty: delta ~ N(0.172, 0.08) shared statewide, plus 0.15 county noise.
     - size: k x counted votes in each county. Not knowable from 2020 (2020 was a COVID absentee surge: 16.6%),
       so k is swept: 0% (= plain Tier 1), 1%, 2%, 3%, 5%.
Kalshi: SENATEMS-26-D mid at the update time, and 5 minutes later (lag allowance).
Also reports the k that would make the public model equal Kalshi at each update ("implied tail size").

Inputs: probe2/civicapi/series_81004.csv, probe2/baseline/pres2024_county.csv, kalshi/candles_SENATEMS-26-D_ext_1m.json
        + _night_1m.json, probe2/ms2020_post100_senate.csv (2020 prior, from probe2/wayback/ms2020 captures)
Outputs: probe2/hypothesis_test_by_update.csv, probe2/hypothesis_test_summary.csv, probe2/plots/ms_hypothesis_test.png
Usage: .venv/bin/python hypothesis_test.py"""
import json
import numpy as np
import pandas as pd
from scipy.stats import norm
from scipy.special import logit
from scipy.optimize import brentq
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.dates as mdates

ET = "America/New_York"
SIG_S, SIG_C, MIN_OBS = 0.10, 0.15, 200
P20 = pd.read_csv("probe2/ms2020_post100_senate.csv")
DELTA = float(((P20.late_m - P20.late * P20.ms_at_full).sum()) / P20.late.sum())   # +0.172
SIG_DELTA = 0.08
KS = [0.0, 0.01, 0.02, 0.03, 0.05]
T_END = pd.Timestamp("2026-11-05 05:00", tz="UTC")   # election night + Nov 4 (midnight ET Nov 5)
REALIZED_K = 27210 / 945534                            # ballots added after 3:03am ET / count at 3:03am (hindsight)

# ---- counts per civicAPI snapshot (county x candidate)
s = pd.read_csv("probe2/civicapi/series_81004.csv")
s["t"] = pd.to_datetime(s.snapshot_utc, utc=True)
cty = s[s.region != "__STATE__"]
w = cty.pivot_table(index=["t", "fips"], columns="candidate", values="votes", aggfunc="first")
pct = cty.groupby(["t", "fips"]).pct_reporting.first().unstack()
C = w["Scott Colom"].unstack(); H = w["Cindy Hyde-Smith"].unstack(); P = w["Ty Pinkins"].unstack()
C, H, P, pct = [z.loc[z.index <= T_END].sort_index() for z in (C, H, P, pct)]
fips = C.columns.to_numpy(int)
Cv, Hv, Pv, pv = (z.to_numpy(float) for z in (C, H, P, pct))
n = Cv + Hv + Pv
b = pd.read_csv("probe2/baseline/pres2024_county.csv")
b = b[b.state_name == "Mississippi"].set_index("county_fips").loc[fips]
base_tot, base_d = b.total_votes.to_numpy(float), ((b.votes_dem - b.votes_gop) / b.total_votes).to_numpy(float)

full = pv >= 100
r = np.where(full.any(1), (n * full).sum(1) / np.maximum((base_tot * full).sum(1), 1), 0.75)
E = np.where(pv >= 100, n, np.where((pv > 0) & (n > 0), n / np.maximum(pv, 1e-9) * 100, base_tot * r[:, None]))
R = np.maximum(E, n) - n
obs = n >= MIN_OBS
swing = ((Cv - Hv - n * base_d) * obs).sum(1) / np.maximum((n * obs).sum(1), 1)
d = np.where(obs, (Cv - Hv) / np.maximum(n, 1), base_d + swing[:, None])
m_now = (Cv - Hv).sum(1)


def p_colom(k):
    T = k * n
    M = m_now + (R * d).sum(1) + (T * (d + DELTA)).sum(1)
    var = (SIG_S * R.sum(1)) ** 2 + SIG_C ** 2 * (R ** 2).sum(1) + (SIG_DELTA * T.sum(1)) ** 2 + SIG_C ** 2 * (T ** 2).sum(1)
    sd = np.sqrt(var)
    return np.where(sd > 0, norm.cdf(M / np.where(sd > 0, sd, 1)), (M > 0).astype(float)), M


# ---- Kalshi at each update
kc = json.load(open("kalshi/candles_SENATEMS-26-D_ext_1m.json")) + json.load(open("kalshi/candles_SENATEMS-26-D_night_1m.json"))
k = pd.DataFrame([{"t": pd.to_datetime(x["end_period_ts"], unit="s", utc=True),
                   "mid": (float(x["yes_bid"]["close_dollars"]) + float(x["yes_ask"]["close_dollars"])) / 2} for x in kc])
k = k.drop_duplicates("t").set_index("t").sort_index().mid
t = C.index
out = pd.DataFrame({"t_utc": t, "t_et": t.tz_convert(ET).strftime("%m-%d %H:%M"), "margin_now": m_now,
                    "state_pct": s[s.region == "__STATE__"].groupby("t").pct_reporting.first().reindex(t).to_numpy(),
                    "kalshi": k.asof(t).to_numpy(), "kalshi_plus5": k.asof(t + pd.Timedelta(minutes=5)).to_numpy()})
for kk in KS:
    out[f"p_k{int(kk * 100)}"], out[f"proj_margin_k{int(kk * 100)}"] = p_colom(kk)
    out[f"proj_margin_k{int(kk * 100)}"] = out[f"proj_margin_k{int(kk * 100)}"].round(0)


def implied_k(i):  # tail size that makes the public model equal Kalshi at update i
    target = float(np.clip(out.kalshi.iloc[i], 0.01, 0.99))
    f = lambda kk: float(p_colom_row(i, kk)) - target
    lo, hi = 0.0, 0.30
    if f(lo) * f(hi) > 0:
        return np.nan
    return brentq(f, lo, hi)


def p_colom_row(i, kk):
    T = kk * n[i]
    M = m_now[i] + (R[i] * d[i]).sum() + (T * (d[i] + DELTA)).sum()
    sd = np.sqrt((SIG_S * R[i].sum()) ** 2 + SIG_C ** 2 * (R[i] ** 2).sum() + (SIG_DELTA * T.sum()) ** 2 + SIG_C ** 2 * (T ** 2).sum())
    return norm.cdf(M / sd) if sd > 0 else float(M > 0)


out["implied_k"] = [implied_k(i) for i in range(len(out))]
out.to_csv("probe2/hypothesis_test_by_update.csv", index=False)

# ---- summary: does Kalshi track the public model 1:1?
lg = lambda p: logit(np.clip(p, 0.01, 0.99))
W = {"before Colom leads (9:52pm-12:55am)": (None, "2026-11-04 05:56"),
     "Colom +28 to +65 (12:56am-12:42pm)": ("2026-11-04 05:56", "2026-11-04 17:42"),
     "after +65 (12:42pm Nov 4 - midnight)": ("2026-11-04 17:42", None)}
rows = []
for wname, (a, z) in W.items():
    x = out[((out.t_utc >= pd.Timestamp(a, tz="UTC")) if a else True) & ((out.t_utc < pd.Timestamp(z, tz="UTC")) if z else True)]
    for kk in KS:
        mp = x[f"p_k{int(kk * 100)}"]
        gap = lg(x.kalshi_plus5) - lg(mp)
        rows.append({"window": wname, "updates": len(x), "tail_k": f"{kk:.0%}", "kalshi_mean": round(x.kalshi.mean(), 3),
                     "model_mean": round(mp.mean(), 3), "mean_logit_gap(kalshi+5min - model)": round(gap.mean(), 2),
                     "share_|p_gap|<10pts": round((abs(x.kalshi_plus5 - mp) < 0.10).mean(), 2)})
S = pd.DataFrame(rows)
S.to_csv("probe2/hypothesis_test_summary.csv", index=False)
pd.set_option("display.width", 250)
print(f"2020 prior: post-100% ballots were {DELTA:+.3f} bluer in margin share (same seat, 66/73 counties). Realized 2026 tail size: {REALIZED_K:.1%} of the count.")
print(S.to_string(index=False))
key = out[out.t_et.isin(["11-03 23:00", "11-03 23:52", "11-04 00:56", "11-04 03:03", "11-04 12:42"]) |
          (out.t_utc.isin(out.t_utc[[0, 40, 79, 80, 81, 82]]))]
print(key[["t_et", "margin_now", "state_pct", "kalshi", "p_k0", "p_k1", "p_k2", "p_k3", "p_k5", "implied_k"]].round(3).to_string(index=False))

# ---- plot: time series at each update + 1:1 scatter
BLUE, INK, INK2, GRID, SURF = "#2a78d6", "#0b0b0b", "#52514e", "#e4e3df", "#fcfcfb"
SHADES = {0.0: "#f4b8a3", 0.01: "#ee8f6e", 0.02: "#eb6834", 0.03: "#c14d22", 0.05: "#8a3312"}
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10, "axes.edgecolor": INK2, "axes.labelcolor": INK2,
                     "xtick.color": INK2, "ytick.color": INK2, "axes.spines.top": False, "axes.spines.right": False})
fig = plt.figure(figsize=(14, 6.4)); fig.patch.set_facecolor(SURF)
ax = fig.add_axes([0.05, 0.13, 0.58, 0.78]); az = fig.add_axes([0.70, 0.13, 0.28, 0.78])
for a_ in (ax, az):
    a_.set_facecolor(SURF); a_.grid(color=GRID, lw=0.8)
kk_ = k.loc[out.t_utc.min() - pd.Timedelta(minutes=10):T_END]
ax.step(kk_.index, kk_ * 100, where="post", color=BLUE, lw=1.6, label="Kalshi")
for kk in KS:
    lab = "public model, no late tail (Tier 1)" if kk == 0 else f"public model + late tail {kk:.0%} of count"
    ax.step(list(out.t_utc) + [T_END], list(out[f"p_k{int(kk * 100)}"] * 100) + [out[f"p_k{int(kk * 100)}"].iloc[-1] * 100],
            where="post", lw=1.1, color=SHADES[kk], label=lab)
    ax.plot(out.t_utc, out[f"p_k{int(kk * 100)}"] * 100, "o", ms=2.4, color=SHADES[kk])
    az.scatter(out[f"p_k{int(kk * 100)}"] * 100, out.kalshi_plus5 * 100, s=10, color=SHADES[kk])
ax.set_ylim(0, 100); ax.set_ylabel("P(Colom wins), %"); ax.set_xlim(out.t_utc.min() - pd.Timedelta(minutes=10), T_END)
ax.xaxis.set_major_locator(mdates.HourLocator(byhour=range(0, 24, 3), tz=ET))
ax.xaxis.set_major_formatter(mdates.DateFormatter("%-I %p\n%b %-d", tz=ET))
ax.set_title("At each count update: Kalshi vs a public model (2020 late-ballot lean, tail size swept)", loc="left", fontsize=11.5)
ax.legend(loc="lower right", fontsize=8, frameon=False)
az.plot([0, 100], [0, 100], color=INK, lw=1, ls="--")
az.text(62, 55, "1:1 = hypothesis", rotation=45, fontsize=8.5, color=INK2)
az.set_xlim(0, 100); az.set_ylim(0, 100); az.set_xlabel("public model P(Colom), %"); az.set_ylabel("Kalshi 5 min later, %")
az.set_title("one dot per count update", loc="left", fontsize=10)
fig.text(0.01, 0.01, f"Count updates: civicAPI (first-seen). Late-ballot lean {DELTA:+.3f} from MS Senate 2020 (NYT via Wayback). "
         f"Actual 2026 tail: {REALIZED_K:.1%} of the count, {7988 / 27210:+.2f} margin share.", fontsize=8, color=INK2)
fig.savefig("probe2/plots/ms_hypothesis_test.png", dpi=150, facecolor=SURF)
print("saved probe2/plots/ms_hypothesis_test.png")
