# Step: Ballot-type model, PA 2024: led markets by 1.5-3 h after 9:40pm. Status: current, in report.  Index: SCRIPTS.md
"""A ballot-type-aware public model for Pennsylvania 2024, and whether it removes Kalshi's lead.

The 7-race lead-lag (leadlag_panel.py) found that the best public county model catches up to Kalshi, not the reverse.
One candidate explanation is that traders used public information the county model ignores: WHICH KIND of ballot is
still out. Pennsylvania 2024 is the cleanest test, because both pieces were public on election night:

  1. Before polls opened, the PA Dept. of State's mail-ballot file (data.pa.gov 3q5t-ddp8) gave every county's
     returned mail ballots, by registered party. Only ballots returned by Nov 4 are used here.
  2. The Dept. of State's results site, captured 50 times by the Wayback Machine, splits every county's count into
     Election Day, mail and provisional votes.

So at each capture the remaining vote in county i splits into
  remaining mail  = max(returned mail_i - mail counted_i, 0)
  remaining in-person (Election Day + provisional) = max(E_i - returned mail_i - in-person counted_i, 0),
with E_i = AP expected total x county's 2020 turnout share (as in every earlier PA model).

Shares of what remains:
  - Mail: cross-county regression of counted mail share on the party split of returned ballots, (D - R) / N, fit on
    counties with >= 25% of their mail in, shrunk toward intercept 0 / slope 1 (Bayesian, sd 0.05 / 0.15); each county's own counted mail share is partially pooled toward it
    (weight lambda = tau^2 / (tau^2 + omega^2 (1-p)/p), omega = 0.033 as in partial_pool.py).
  - In person: prior_i = (E_i * s20_i - mail_i * mailhat_i) / (E_i - mail_i), the in-person share that would leave the
    county at its 2020 share given its mail; then the same regression + pooling on counties with >= 25% in.
Uncertainty: county noise of each regression; shared coefficient error g' Cov(beta) g (HC3, as in conformal_fix.py);
statewide mail-count error (sd 4% of remaining-plus-counted mail, shifting votes between types); AP expected total
(sd 2%) on the in-person part. Nothing is tuned to Kalshi or to the result.

Then: Brier / coverage vs the pooled conformal model and Kalshi, and the lead-lag of leadlag_panel.py for PA with
each model. If the ballot-type model no longer trails Kalshi, the market's PA lead is public information read better.
Historical only. Outputs: probe2/ballot_type_pa_by_update.csv, probe2/ballot_type_pa_summary.csv,
plots/ballot_type_pa.png.   Usage: .venv/bin/python ballot_type_pa.py
"""
import contextlib
import glob
import io
import json
import os
import sys

import numpy as np
import pandas as pd
from scipy.stats import norm

HERE = os.path.dirname(os.path.abspath(__file__))
os.chdir(HERE)
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.dirname(HERE))
import pa2024_core as PA                                               # noqa: E402
import conformal_fix as CF                                             # noqa: E402
import leadlag_panel as LL                                             # noqa: E402

import matplotlib                                                      # noqa: E402
matplotlib.use("Agg")
import matplotlib.pyplot as plt                                        # noqa: E402
import matplotlib.dates as mdates                                      # noqa: E402

MAIL = "kalshi/pa2024/mail/returned_le.json"       # returned by Nov 4, by county x party (gitignored cache)
MAIL_URL = ("https://data.pa.gov/resource/3q5t-ddp8.json?$select=countyname,party,count(*)%20as%20n"
            "&$where=ballot_status=%27Vote%20Recorded%27%20AND%20ballotreturneddate%20%3C=%20%272024-11-04%27"
            "&$group=countyname,party&$limit=5000")
OMEGA = 0.033            # partial-count noise (2020), as partial_pool.py
MIN_IN = 0.25            # a county enters a regression once 25% of that ballot type is in
MAIL_SD = 0.04           # statewide error in the mail total (Election-Day returns, rejections)
AP_SD = 0.02
Z90 = norm.ppf(0.95)


# ------------------------------------------------------------------------------------------------ data
def mail_returned():
    if not os.path.exists(MAIL):
        os.makedirs(os.path.dirname(MAIL), exist_ok=True)
        open(MAIL, "wb").write(PA.fetch(MAIL_URL))
    m = pd.DataFrame(json.load(open(MAIL)))
    m["n"] = m.n.astype(int)
    m["county"] = m.countyname.str.title()
    w = m.pivot_table(index="county", columns="party", values="n", aggfunc="sum", fill_value=0)
    N = w.sum(axis=1)
    return pd.DataFrame({"N": N, "reg": (w.get("DEM", 0) - w.get("REP", 0)) / N})


def counts_by_type():
    rows = []
    for f in sorted(glob.glob("kalshi/pa2024/pados/*.json")):
        d = json.load(open(f))
        d = json.loads(d) if isinstance(d, str) else d
        try:
            st = d["Election"]["Statewide"][0]
        except (KeyError, IndexError, TypeError):
            continue
        if not any("HARRIS" in c["CandidateName"] for cs in st.values() for c in cs):
            continue
        ts = pd.Timestamp(os.path.basename(f)[:14], tz="UTC")
        for county, cands in st.items():
            r = {"t": ts, "county": county.title()}
            for c in cands:
                who = "h" if "HARRIS" in c["CandidateName"] else "t" if "TRUMP" in c["CandidateName"] else "o"
                r[f"ip_{who}"] = r.get(f"ip_{who}", 0) + int(c["ElectionDayVotes"]) + int(c["ProvisionalVotes"])
                r[f"ml_{who}"] = r.get(f"ml_{who}", 0) + int(c["MailInVotes"])
            rows.append(r)
    return pd.DataFrame(rows).drop_duplicates(["t", "county"])


# ------------------------------------------------------------------------------------------------ model
PRIOR_B = np.array([0.0, 1.0])                 # regression prior: share = prior (intercept 0, slope 1)
PRIOR_SD = np.array([0.05, 0.15])
TAU_FLOOR = 0.03


def bayes_wls(y, x, w):
    """Weighted regression of share on its prior, shrunk toward intercept 0 / slope 1 (Gaussian prior), so a handful of
    small early counties can't produce a wild extrapolation. Weights = votes in, rescaled to sum to the county count.
    Coefficient covariance: sandwich around the posterior precision (HC3 residuals)."""
    X = np.column_stack([np.ones(len(x)), x])
    w = w / w.sum() * len(w)
    b0, *_ = np.linalg.lstsq(X * np.sqrt(w)[:, None], y * np.sqrt(w), rcond=None)
    tau2 = max(np.sum(w * (y - X @ b0) ** 2) / max(len(y) - 2, 1), TAU_FLOOR ** 2)
    P0 = np.diag(1 / PRIOR_SD ** 2)
    A = (X * w[:, None]).T @ X / tau2 + P0
    Ai = np.linalg.inv(A)
    beta = Ai @ ((X * w[:, None]).T @ y / tau2 + P0 @ PRIOR_B)
    e = y - X @ beta
    h = np.einsum("ij,jk,ik->i", X * w[:, None], Ai, X) / tau2
    u = (X * (w * e / (1 - np.clip(h, 0, 0.9)))[:, None]) / tau2
    cov = Ai @ (u.T @ u + P0) @ Ai
    return beta, cov, tau2


def project_type(counted_share, n_counted, expected, remaining, prior):
    """One ballot type: regression of counted share on the prior (counties >= MIN_IN in), pooling, variance pieces."""
    p = np.where(expected > 0, np.minimum(n_counted / np.maximum(expected, 1), 1.0), 0)
    fit_on = (p >= MIN_IN) & (n_counted > 0)
    if fit_on.sum() >= 3:
        beta, cov, tau2 = bayes_wls(counted_share[fit_on], prior[fit_on], n_counted[fit_on])
    else:                                                   # nothing to learn from yet: the prior, with its spread
        beta, cov, tau2 = PRIOR_B, np.diag(PRIOR_SD ** 2), 0.08 ** 2
    reg = beta[0] + beta[1] * prior
    lam = np.where(p > 0, tau2 / (tau2 + OMEGA ** 2 * (1 - p) / np.maximum(p, 1e-6)), 0.0)
    share = np.where(n_counted > 0, reg + lam * (counted_share - reg), reg)
    margin = np.sum(remaining * share)
    var_county = np.sum(remaining ** 2 * tau2 * (1 - lam))
    g = np.array([np.sum(remaining * (1 - lam)), np.sum(remaining * (1 - lam) * prior)])
    var_shared = g @ cov @ g
    return share, margin, var_county + var_shared


def run_capture(g, mail, s20, T20, ap):
    c = g.set_index("county").reindex(T20.index).fillna(0)
    E = (T20 * ap / T20.sum()).to_numpy()
    Nm = mail.N.reindex(T20.index).fillna(0).to_numpy()
    reg = mail.reg.reindex(T20.index).fillna(0).to_numpy()
    s20v = s20.reindex(T20.index).to_numpy()
    ml_n = (c.ml_h + c.ml_t + c.ml_o).to_numpy(float)
    ip_n = (c.ip_h + c.ip_t + c.ip_o).to_numpy(float)
    ml_s = np.where(ml_n > 0, (c.ml_h - c.ml_t).to_numpy() / np.maximum(ml_n, 1), 0)
    ip_s = np.where(ip_n > 0, (c.ip_h - c.ip_t).to_numpy() / np.maximum(ip_n, 1), 0)
    Eip = np.maximum(E - Nm, 1)
    R_ml = np.maximum(Nm - ml_n, 0)
    R_ml = np.where(ml_n >= 0.98 * Nm, 0, R_ml)
    R_ip = np.where(ip_n >= 0.98 * Eip, 0, np.maximum(Eip - ip_n, 0))

    sh_ml, m_ml, v_ml = project_type(ml_s, ml_n, Nm, R_ml, reg)
    ip_prior = np.clip((E * s20v - Nm * sh_ml) / Eip, -1, 1)
    sh_ip, m_ip, v_ip = project_type(ip_s, ip_n, Eip, R_ip, ip_prior)

    counted = float((c.ml_h + c.ip_h - c.ml_t - c.ip_t).sum())
    M = counted + m_ml + m_ip
    v_mailtot = (MAIL_SD * np.sum(Nm * (sh_ml - sh_ip))) ** 2       # mail total off: votes move between types
    v_ap = (AP_SD * np.sum(R_ip * sh_ip)) ** 2
    S = np.sqrt(v_ml + v_ip + v_mailtot + v_ap)
    return {"M_bt": M, "S_bt": S, "rem_mail": R_ml.sum(), "rem_ip": R_ip.sum(), "mail_share_rem": m_ml / max(R_ml.sum(), 1),
            "ip_share_rem": m_ip / max(R_ip.sum(), 1), "counted": counted}


# ------------------------------------------------------------------------------------------------ main
def main():
    with contextlib.redirect_stdout(io.StringIO()):
        state, call = PA.get_state_counts()
        s20, T20, _ = PA.get_baselines()
        kal = 1 - PA.get_kalshi()
    mail = mail_returned()
    ct = counts_by_type()
    names = sorted(set(ct.county) & set(T20.index))
    T20, s20 = T20.loc[names].astype(float), s20.loc[names]

    pool = pd.read_csv("probe2/partial_pool_by_update.csv", parse_dates=["t"])
    pool = pool[pool.race == "PA-P-2024"][["t", "M_pool", "S_pool"]]

    rows = []
    for t, g in ct.groupby("t"):
        ap = float(state.expected[state.t <= t].iloc[-1]) if (state.t <= t).any() else float(state.expected.iloc[0])
        r = run_capture(g, mail, s20, T20, ap)
        r.update({"t": t, "kalshi": LL.at(kal, None, t + LL.LAG)})
        rows.append(r)
    D = pd.DataFrame(rows).sort_values("t")
    D = D[D.counted != 0].reset_index(drop=True)                       # first capture: nothing counted yet
    D = pd.merge_asof(D, pool.sort_values("t"), on="t", direction="backward", tolerance=pd.Timedelta(minutes=1))
    D["final"] = CF.PA_FINAL
    for v in ("bt", "pool"):
        D[f"P_{v}"] = norm.cdf(D[f"M_{v}"] / D[f"S_{v}"])
        D[f"z_{v}"] = (D.final - D[f"M_{v}"]) / D[f"S_{v}"]
    D.to_csv("probe2/ballot_type_pa_by_update.csv", index=False)

    pd.set_option("display.width", 220)
    show = D.assign(ET=D.t.dt.tz_convert(PA.ET).dt.strftime("%H:%M"))
    print(show[["ET", "counted", "rem_mail", "mail_share_rem", "rem_ip", "ip_share_rem", "M_bt", "S_bt", "P_bt",
                "M_pool", "P_pool", "kalshi"]].to_string(index=False, float_format=lambda x: f"{x:,.3f}" if abs(x) < 10 else f"{x:,.0f}"))

    # scores on the updates where all three exist (pooled model's update set, before the AP call)
    both = D.dropna(subset=["M_pool", "kalshi"])
    both = both[both.t <= call]
    won = float(CF.PA_FINAL > 0)
    S = {"updates": len(both)}
    for v, P in (("bt", both.P_bt), ("pool", both.P_pool), ("kalshi", both.kalshi)):
        S[f"brier_{v}"] = float(np.mean((P - won) ** 2))
        S[f"logloss_{v}"] = float(-np.mean(np.log(np.clip(np.where(won, P, 1 - P), 1e-6, 1))))
    for v in ("bt", "pool"):
        S[f"cover90_{v}"] = float(np.mean(np.abs(both[f"z_{v}"]) < Z90))
        S[f"mae_{v}"] = float(np.mean(np.abs(both.final - both[f"M_{v}"])))
    allb = D[(D.t <= call)]
    S["cover90_bt_all_captures"] = float(np.mean(np.abs(allb.z_bt) < Z90))
    S["mae_bt_all_captures"] = float(np.mean(np.abs(allb.final - allb.M_bt)))
    S["n_bt_all_captures"] = len(allb)

    # lead-lag in PA with each model (leadlag_panel.py's two directions, 30 and 60 min)
    for h in (15, 30, 60):
        hz = pd.Timedelta(minutes=h)
        for v in ("bt", "pool"):
            dv = D.dropna(subset=[f"M_{v}"]).reset_index(drop=True)
            dv = dv[dv.t <= call].reset_index(drop=True)
            LM = LL.logit(dv[f"P_{v}"].to_numpy())
            LK0 = np.array([LL.logit(LL.at(kal, None, t + LL.LAG)) for t in dv.t])
            LK1 = np.array([LL.logit(LL.at(kal, None, t + LL.LAG + hz)) for t in dv.t])
            LM1 = np.array([LM[dv.t.searchsorted(t + hz)] if (dv.t >= t + hz).any() else np.nan
                            for t in dv.t])
            ok = ~np.isnan(LM1)
            gap = LM - LK0
            bK = np.polyfit(gap, LK1 - LK0, 1)[0]
            bM = np.polyfit(-gap[ok], (LM1 - LM)[ok], 1)[0]
            S[f"h{h}_{v}_kalshi_follows"] = float(bK)
            S[f"h{h}_{v}_model_follows"] = float(bM)
            S[f"h{h}_{v}_median_abs_gap"] = float(np.median(np.abs(gap)))
    pd.Series(S).to_csv("probe2/ballot_type_pa_summary.csv", header=["value"])
    print("\n" + pd.Series(S).round(4).to_string())
    plot(D, kal, call)


def plot(D, kal, call):
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10, "axes.spines.top": False, "axes.spines.right": False})
    fig, (a, b) = plt.subplots(2, 1, figsize=(12.5, 8.6), sharex=True, gridspec_kw={"hspace": 0.12, "height_ratios": [1.15, 1]})
    k = kal[(kal.index >= D.t.min() - pd.Timedelta(minutes=20)) & (kal.index <= call)]
    a.plot(k.index, 100 * k, color="#16a34a", lw=1.6, label="Kalshi")
    a.plot(D.t, 100 * D.P_bt, color="#1864ab", marker="o", ms=3.5, lw=1.4, label="Ballot-type model (public mail file + vote-type counts)")
    p = D.dropna(subset=["P_pool"])
    a.plot(p.t, 100 * p.P_pool, color="#ae3ec9", marker="s", ms=3.5, lw=1.2, ls="--", label="Conformal + shared error + pooling")
    a.set_ylabel("P(Harris wins PA), %")
    a.set_ylim(-2, 102)
    a.legend(fontsize=8.5, frameon=False, loc="upper right")
    a.set_title("Pennsylvania 2024: does knowing which ballots are left close the gap to Kalshi?", loc="left", fontsize=12)

    b.fill_between(D.t, (D.M_bt - Z90 * D.S_bt) / 1e3, (D.M_bt + Z90 * D.S_bt) / 1e3, color="#1864ab", alpha=0.15, lw=0)
    b.plot(D.t, D.M_bt / 1e3, color="#1864ab", marker="o", ms=3.5, lw=1.4, label="Ballot-type model, 90% range")
    b.plot(p.t, p.M_pool / 1e3, color="#ae3ec9", marker="s", ms=3.5, lw=1.2, ls="--", label="Conformal + pooling")
    b.plot(D.t, D.counted / 1e3, color="#868e96", lw=1, label="Counted margin")
    b.axhline(CF.PA_FINAL / 1e3, color="black", lw=1.1, ls=":")
    b.text(D.t.iloc[-1], CF.PA_FINAL / 1e3 + 8, "final: Trump +120k", ha="right", fontsize=8.5)
    b.axhline(0, color="#52514e", lw=0.6)
    b.set_ylabel("projected Harris − Trump margin (thousands)")
    b.set_ylim(-420, 420)
    b.legend(fontsize=8.5, frameon=False, loc="upper right")
    b.xaxis.set_major_locator(mdates.HourLocator(tz=PA.ET))
    b.xaxis.set_major_formatter(mdates.DateFormatter("%-I %p", tz=PA.ET))
    fig.text(0.01, 0.01, "Mail expected per county = ballots returned by Nov 4 (data.pa.gov 3q5t-ddp8). Counts: PA Dept. of State results site "
             "(50 Wayback captures), split into Election Day, mail and provisional. Kalshi read 5 min after each capture.", fontsize=7.8, color="#52514e")
    fig.subplots_adjust(left=0.08, right=0.98, top=0.95, bottom=0.08)
    fig.savefig("plots/ballot_type_pa.png", dpi=150)
    print("saved plots/ballot_type_pa.png")


if __name__ == "__main__":
    main()
