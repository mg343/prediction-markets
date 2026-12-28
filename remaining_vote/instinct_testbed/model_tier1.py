# Step: Round 7: first public county model vs Kalshi (late ballots explain the gap). Status: superseded by ../models.py.  Index: SCRIPTS.md
"""Tier 1 (first-principles, county-by-county) remaining-vote model for MS Senate 2026, run on every row of
probe2/ms_grid_10min.csv up to the Kalshi close, and compared with the Kalshi price.

Rule (per county c, at grid time t; uses only the row's count + a pre-election 2024 baseline):
  expected total E_c   = counted / (pct/100) if 0 < pct < 100;  counted if pct == 100;
                         2024 total x r if nothing reported, r = tonight's turnout ratio in counties at 100%
  remaining      R_c   = E_c - counted
  remaining lean d_c   = (Colom - Hyde-Smith) / counted if counted >= 200, else 2024 (Dem - Rep) share + tonight's swing
  projected margin M   = current margin + sum_c R_c d_c
  sd                   = sqrt( (sigma_s * sum R)^2 + sigma_c^2 * sum R^2 )   shared statewide + county-level lean error
  P(Colom)             = Phi(M / sd)
Modes:
  rt             real-time, as above (sigma_s = 0.10; envelope 0.05 .. 0.20; sigma_c = 0.15)
  oracle_turnout R_c = final_c - counted_c (final = last civicAPI snapshot, equal to the NYT final), same lean rule.
                 Not available in real time; isolates "how many ballots remain" from "how they lean".
  implied_shift  extra Colom-minus-Hyde-Smith share on ALL remaining ballots (oracle turnout) that would make the
                 oracle_turnout model equal Kalshi's mid: Kalshi's implied blue shift of the late vote.
Inputs: probe2/ms_grid_10min.csv, probe2/civicapi/series_81004.csv (final snapshot, oracle mode only),
        probe2/baseline/pres2024_county.csv (public: github.com/tonmcg/US_County_Level_Election_Results_08-24;
        fetch with fetch_baseline.sh)
Outputs: probe2/model_tier1_vs_kalshi.csv, probe2/plots/ms_tier1_vs_kalshi.png
Usage: .venv/bin/python model_tier1.py"""
import re
import numpy as np
import pandas as pd
from scipy.stats import norm
from scipy.special import logit
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
from matplotlib.lines import Line2D

ET = "America/New_York"
SIG_C, SIGMAS = 0.15, {"lo": 0.05, "mid": 0.10, "hi": 0.20}
MIN_OBS = 200
KALSHI_CLOSE = pd.Timestamp("2026-11-11 23:04:39", tz="UTC")
FINAL_MARGIN = 8031

g = pd.read_csv("probe2/ms_grid_10min.csv", parse_dates=["t_utc"])
g = g[g.count_snapshot_utc.notna() & (g.t_utc <= KALSHI_CLOSE)].reset_index(drop=True)
keys = sorted({m.group(1) for c in g.columns if (m := re.match(r"(c\d+_[A-Za-z]+)_pct$", c))})
fips = np.array([int(k.split("_")[0][1:]) for k in keys])
Cv = g[[f"{k}_colom" for k in keys]].to_numpy(float)
Hv = g[[f"{k}_hydesmith" for k in keys]].to_numpy(float)
Pv = g[[f"{k}_pinkins" for k in keys]].to_numpy(float)
pct = g[[f"{k}_pct" for k in keys]].to_numpy(float)
n = Cv + Hv + Pv

b = pd.read_csv("probe2/baseline/pres2024_county.csv")
b = b[b.state_name == "Mississippi"].set_index("county_fips").loc[fips]
base_tot = b.total_votes.to_numpy(float)
base_d = ((b.votes_dem - b.votes_gop) / b.total_votes).to_numpy(float)

s = pd.read_csv("probe2/civicapi/series_81004.csv")
last = s[(s.region != "__STATE__") & (s.snapshot_utc == s.snapshot_utc.max())]
final_n = last.groupby("fips").votes.sum().reindex(fips).to_numpy(float)
assert np.isfinite(final_n).all()

# ---- real-time expected totals
full = pct >= 100
r = np.where(full.any(1), (n * full).sum(1) / np.maximum((base_tot * full).sum(1), 1), np.nan)
r = np.where(np.isfinite(r), r, 0.75)  # before any county is complete: placeholder midterm ratio
E = np.where(pct >= 100, n, np.where((pct > 0) & (n > 0), n / np.maximum(pct, 1e-9) * 100, base_tot * r[:, None]))
E = np.maximum(E, n)
R_rt = E - n
R_or = np.maximum(final_n - n, 0)

# ---- remaining lean: county share so far, else 2024 + tonight's swing
obs = n >= MIN_OBS
d_obs = np.where(n > 0, (Cv - Hv) / np.maximum(n, 1), 0)
swing = ((Cv - Hv - n * base_d) * obs).sum(1) / np.maximum((n * obs).sum(1), 1)
d = np.where(obs, d_obs, base_d + swing[:, None])
m_now = (Cv - Hv).sum(1)

def project(R, sig_s):
    M = m_now + (R * d).sum(1)
    sd = np.sqrt((sig_s * R.sum(1)) ** 2 + SIG_C ** 2 * (R ** 2).sum(1))
    P = np.where(sd > 0, norm.cdf(M / np.where(sd > 0, sd, 1)), np.where(M > 0, 1.0, np.where(M < 0, 0.0, 0.5)))
    return M, sd, P

out = pd.DataFrame({"t_utc": g.t_utc, "t_et": g.t_et, "count_snapshot_utc": g.count_snapshot_utc,
                    "margin_now": m_now, "state_pct_reporting": g.state_pct_reporting,
                    "kalshi_mid": g.kalshi_mid, "turnout_ratio_vs_2024": r.round(3)})
for name, R in [("rt", R_rt), ("oracle_turnout", R_or)]:
    out[f"{name}_remaining"] = R.sum(1).round(0)
    for lab, sg in SIGMAS.items():
        M, sd, P = project(R, sg)
        if lab == "mid":
            out[f"{name}_proj_margin"], out[f"{name}_sd"] = M.round(0), sd.round(0)
        out[f"{name}_p_colom_{lab}"] = P.round(4)

# Kalshi-implied extra shift on remaining ballots (oracle turnout, sigma_s mid): solve Phi((M + x*sumR)/sd) = kalshi
M, sd, _ = project(R_or, SIGMAS["mid"])
kp = out.kalshi_mid.clip(0.005, 0.995).to_numpy()
out["oracle_implied_extra_shift"] = np.where(R_or.sum(1) > 500, (norm.ppf(kp) * sd - M) / R_or.sum(1), np.nan).round(3)
out["oracle_baseline_lean_remaining"] = np.where(R_or.sum(1) > 0, (R_or * d).sum(1) / np.maximum(R_or.sum(1), 1), np.nan).round(3)
out.to_csv("probe2/model_tier1_vs_kalshi.csv", index=False)

# ---- summary by window
lg = lambda p: logit(np.clip(p, 0.01, 0.99))
W = {"election night 9:50pm-3:00am ET": ("2026-11-04 02:50", "2026-11-04 08:00"),
     "127-min gap + morning to +65 (3am-1pm ET)": ("2026-11-04 08:00", "2026-11-04 18:00"),
     "Nov 4 1pm ET -> close": ("2026-11-04 18:00", "2026-11-11 23:05")}
rows = []
for w, (a, z) in W.items():
    x = out[(out.t_utc >= pd.Timestamp(a, tz="UTC")) & (out.t_utc < pd.Timestamp(z, tz="UTC"))].dropna(subset=["kalshi_mid"])
    for m in ["rt", "oracle_turnout"]:
        gap = lg(x.kalshi_mid) - lg(x[f"{m}_p_colom_mid"])
        dk, dm = lg(x.kalshi_mid).diff(), lg(x[f"{m}_p_colom_mid"]).diff()
        rows.append({"window": w, "model": m, "rows": len(x), "mean_kalshi": x.kalshi_mid.mean().round(3),
                     "mean_model_p": x[f"{m}_p_colom_mid"].mean().round(3), "mean_logit_gap": gap.mean().round(2),
                     "share_kalshi_above_model_hi_envelope": (x.kalshi_mid > x[[f"{m}_p_colom_lo", f"{m}_p_colom_hi"]].max(axis=1)).mean().round(2),
                     "corr_logit_changes": dk.corr(dm).round(2)})
S = pd.DataFrame(rows)
pd.set_option("display.width", 250)
print(S.to_string(index=False))
S.to_csv("probe2/model_tier1_summary.csv", index=False)

checkpoints = ["2026-11-04 03:30", "2026-11-04 04:00", "2026-11-04 04:50", "2026-11-04 05:30", "2026-11-04 06:00",
               "2026-11-04 08:10", "2026-11-04 17:50", "2026-11-05 12:00", "2026-11-08 00:00", "2026-11-11 22:50"]
cp = out.set_index("t_utc").loc[[pd.Timestamp(c, tz="UTC") for c in checkpoints]].reset_index()
print(cp[["t_et", "margin_now", "state_pct_reporting", "kalshi_mid", "rt_remaining", "rt_proj_margin", "rt_p_colom_mid",
          "oracle_turnout_remaining", "oracle_turnout_proj_margin", "oracle_turnout_p_colom_mid",
          "oracle_baseline_lean_remaining", "oracle_implied_extra_shift"]].to_string(index=False))

# ---- plot (election night through Nov 5 noon ET, where the action is)
BLUE, ORANGE, AQUA, INK, INK2, GRID, SURF = "#2a78d6", "#eb6834", "#1baf7a", "#0b0b0b", "#52514e", "#e4e3df", "#fcfcfb"
X0, X1 = pd.Timestamp("2026-11-04 02:40", tz="UTC"), pd.Timestamp("2026-11-05 17:00", tz="UTC")
A = pd.read_csv("probe2/nyt_ap_anchors.csv", parse_dates=["anchor_captured_at"])
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10, "axes.edgecolor": INK2, "axes.labelcolor": INK2,
                     "xtick.color": INK2, "ytick.color": INK2, "axes.spines.top": False, "axes.spines.right": False})
fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(12, 8.4), sharex=True, gridspec_kw={"height_ratios": [3, 2.4]})
fig.patch.set_facecolor(SURF)
o = out[(out.t_utc >= X0) & (out.t_utc <= X1)]
for ax in (ax1, ax2):
    ax.set_facecolor(SURF); ax.grid(axis="y", color=GRID, lw=0.8)
ax1.step(o.t_utc, o.kalshi_mid * 100, where="post", color=BLUE, lw=2, label="Kalshi mid")
for m, col, lab in [("rt", ORANGE, "Tier 1 real-time"), ("oracle_turnout", AQUA, "Tier 1 + true remaining-ballot counts (oracle)")]:
    ax1.fill_between(o.t_utc, o[f"{m}_p_colom_lo"] * 100, o[f"{m}_p_colom_hi"] * 100, step="post", color=col, alpha=0.15, lw=0)
    ax1.step(o.t_utc, o[f"{m}_p_colom_mid"] * 100, where="post", color=col, lw=1.8, label=lab)
nm = A[(A.anchor_captured_at >= X0) & (A.anchor_captured_at <= X1)]
ax1.plot(nm.anchor_captured_at, nm.anchor_nyt_model_colom_win_prob * 100, "x", ms=8, mew=1.8, color=INK, label="NYT live model (at Wayback capture)")
ax1.set_ylim(0, 100); ax1.set_yticks([0, 25, 50, 75, 100]); ax1.set_ylabel("P(Colom wins), %")
ax1.set_title("Mississippi Senate: Tier 1 county model vs Kalshi (bands: shared-error sd 5–20 pts; times ET)",
              loc="left", fontsize=12, color=INK, pad=10)
ax1.legend(loc="lower right", fontsize=8.5, frameon=False)

ax2.step(o.t_utc, o.margin_now / 1000, where="post", color=INK2, lw=1.4, label="current count margin")
ax2.step(o.t_utc, o.rt_proj_margin / 1000, where="post", color=ORANGE, lw=1.8, label="Tier 1 real-time projected final")
ax2.step(o.t_utc, o.oracle_turnout_proj_margin / 1000, where="post", color=AQUA, lw=1.8, label="Tier 1 oracle-turnout projected final")
ax2.axhline(FINAL_MARGIN / 1000, color=BLUE, lw=1, ls="--")
ax2.text(X1, FINAL_MARGIN / 1000 + 0.6, "actual final +8,031 ", ha="right", fontsize=8.5, color=INK2)
ax2.axhline(0, color=INK2, lw=0.8)
ax2.set_ylim(-33, 14); ax2.set_ylabel("Colom margin\n(thousands of votes)")
ax2.legend(loc="lower right", fontsize=8.5, frameon=False)
ax2.xaxis.set_major_locator(mdates.HourLocator(byhour=range(0, 24, 3), tz=ET))
ax2.xaxis.set_major_formatter(mdates.DateFormatter("%-I %p\n%b %-d", tz=ET))
ax2.set_xlim(X0, X1)
fig.text(0.01, 0.005, "Count: civicAPI county snapshots (first-seen). Baseline: 2024 county presidential results. "
         "Oracle mode uses final county totals and is not available in real time.", fontsize=8, color=INK2)
fig.tight_layout(rect=(0, 0.02, 1, 1))
fig.savefig("probe2/plots/ms_tier1_vs_kalshi.png", dpi=150, facecolor=SURF)
print("saved probe2/plots/ms_tier1_vs_kalshi.png")
