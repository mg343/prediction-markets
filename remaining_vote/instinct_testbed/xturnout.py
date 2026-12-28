# Step: Round 18: turnout markets vs AP expected vote. Status: current.  Index: SCRIPTS.md
"""Does the market know the denominator? Polymarket turnout markets vs AP's expected vote (2026, historical)

The whole remaining-vote question rests on one number: how many votes will there be in total. AP publishes an
expected total during the count; NYT's live model publishes its own turnout range. Polymarket ran election-night
turnout markets ("{state}-senate-election-turnout": buckets of total Senate votes; trading closed at midnight ET).

  H1 anchoring: at 10:50pm ET (NYT capture 03:50 UTC, inside the market's trading window) the market's implied
     median total sits close to AP's expected vote, and its error against the final count is no smaller than AP's
     (the market adds nothing beyond the published estimate) and correlated with it.
  H2 calibration: the final total falls in the market's implied distribution like a uniform draw (randomised PIT),
     at 8am ET election day and at 10:50pm ET.
  H3 Mississippi: the market's implied total vs AP (964,292 at 10:50pm ET) and the final; if the market expected fewer
     votes than AP, it believed less vote was outstanding, which would push against a Colom comeback.

Truth: NYT's latest local capture (total_votes, Nov 15). States with two Senate races (FL, OH) are skipped.
Inputs: ../data/raw/nyt/2026*results-senate.json (read only), Polymarket gamma + CLOB prices-history (cached in
kalshi/xturnout/, gitignored). Outputs: probe2/xturnout_races.csv, probe2/xturnout_summary.csv, probe2/plots/xturnout.png
Usage: .venv/bin/python xturnout.py
"""
import glob
import json
import os
import re

import numpy as np
import pandas as pd

import xreplicate as XR
import xvenue as V

CACHE = "kalshi/xturnout"
ET = "America/New_York"
rng = np.random.default_rng(31)
T_NYT = "20261104035005"                                                     # 10:50pm ET, Nov 3


def nyt(stamp):
    d = json.load(open(f"../data/raw/nyt/{stamp}_results-senate.json"))
    out, cnt = {}, {}
    for r in d["races"]:
        st = r["nyt_id"].split("-")[0]
        cnt[st] = cnt.get(st, 0) + 1
        u = r.get("top_reporting_unit") or {}
        q = ((u.get("nyt_model_estimates") or {}).get("extra_columns") or {}).get("turnout_quantile")
        out[st] = {"ap_expected": u.get("total_expected_vote"), "counted": u.get("total_votes"), "eevp": u.get("eevp"),
                   "nyt_turnout_q": q}
    return {k: v for k, v in out.items() if cnt[k] == 1}


def parse(q):
    nums = [float(x.replace(",", "")) for x in re.findall(r"\d{1,3}(?:,\d{3})+", q)]
    if "less than" in q and len(nums) == 1:
        return -np.inf, nums[0]
    if "between" in q and len(nums) == 2:
        return nums[0], nums[1]
    if "or more" in q and len(nums) == 1:
        return nums[0], np.inf
    return None


def at(s, t, fresh=pd.Timedelta(hours=4)):
    x = s[s.index <= t]
    return float(x.iloc[-1]) if len(x) and t - x.index[-1] <= fresh else np.nan


def dist(B, p):
    """Bucket probabilities -> (edges, cdf) with open tails closed at one neighbouring bucket width."""
    B = B.assign(p=p).sort_values("lo").reset_index(drop=True)
    lo, hi = B.lo.to_numpy().copy(), B.hi.to_numpy().copy()
    if np.isinf(lo[0]):
        lo[0] = hi[0] - (hi[1] - lo[1])
    if np.isinf(hi[-1]):
        hi[-1] = lo[-1] + (hi[-2] - lo[-2])
    q = B.p.to_numpy() / B.p.sum()
    return lo, hi, q, B


def quantile(lo, hi, q, a):
    c = np.concatenate([[0], np.cumsum(q)])
    i = min(np.searchsorted(c, a, side="right") - 1, len(q) - 1)
    return lo[i] + (a - c[i]) / max(q[i], 1e-12) * (hi[i] - lo[i])


def main():
    os.makedirs(CACHE, exist_ok=True)
    V.CACHE = CACHE
    final_stamp = sorted(glob.glob("../data/raw/nyt/2026*results-senate.json"))[-1].split("/")[-1][:14]
    N0, NF = nyt(T_NYT), nyt(final_stamp)
    day = XR.YEARS[2026]
    eight = (day + pd.Timedelta(hours=8)).tz_convert("UTC")
    t1050 = pd.Timestamp(T_NYT, tz="UTC")
    rows = []
    for st, name in V.STATES.items():
        if st not in N0 or st not in NF or not NF[st]["counted"]:
            continue
        ev = V.poly_event(f"{name}-senate-election-turnout") or V.poly_event(f"{name}-senate-election-turnout-first-round")
        if not ev:
            continue
        B = []
        for m in ev[0]["markets"]:
            pr = parse(m["question"])
            toks = json.loads(m.get("clobTokenIds") or "[]")
            if pr and toks:
                B.append({"lo": pr[0], "hi": pr[1], "tok": toks[0]})
        B = pd.DataFrame(B)
        if len(B) < 4:
            continue
        H = {i: V.poly_history(b.tok, eight - pd.Timedelta(hours=6), pd.Timestamp("2026-11-04 05:00", tz="UTC")) for i, b in B.iterrows()}
        H = {i: (pd.Series([x["p"] for x in h], index=pd.to_datetime([x["t"] for x in h], unit="s", utc=True)).sort_index()
                 if h else pd.Series(dtype=float)) for i, h in H.items()}
        final = float(NF[st]["counted"])
        rec = {"state": st, "buckets": len(B), "final_total": final, "ap_expected_1050pm": N0[st]["ap_expected"],
               "counted_1050pm": N0[st]["counted"], "eevp_1050pm": N0[st]["eevp"]}
        q_nyt = N0[st]["nyt_turnout_q"]
        rec["nyt_model_median_1050pm"] = q_nyt[2] if q_nyt else np.nan
        rec["nyt_model_q025"], rec["nyt_model_q975"] = (q_nyt[0], q_nyt[4]) if q_nyt else (np.nan, np.nan)
        for lab, t in [("8am", eight), ("1050pm", t1050)]:
            p = np.array([at(H[i], t) for i in B.index])
            if np.isnan(p).any() or p.sum() <= 0:
                continue
            lo, hi, q, Bs = dist(B, p)
            k = int(np.searchsorted(hi, final, side="right")) if final < hi[-1] else len(q) - 1
            k = min(max(k, 0), len(q) - 1)
            cdf_lo = q[:k].sum()
            pit = cdf_lo + q[k] * np.clip((final - lo[k]) / (hi[k] - lo[k]), 0, 1)       # linear within bucket
            rec.update({f"overround_{lab}": p.sum(), f"mkt_median_{lab}": quantile(lo, hi, q, 0.5),
                        f"mkt_q10_{lab}": quantile(lo, hi, q, 0.1), f"mkt_q90_{lab}": quantile(lo, hi, q, 0.9), f"pit_{lab}": pit})
        rows.append(rec)
    T = pd.DataFrame(rows)
    for c in ["mkt_median_8am", "mkt_median_1050pm", "ap_expected_1050pm", "nyt_model_median_1050pm"]:
        T[f"err_{c}"] = 100 * (T[c] / T.final_total - 1)
    T.to_csv("probe2/xturnout_races.csv", index=False)
    pd.set_option("display.width", 230)
    show = ["state", "final_total", "eevp_1050pm", "ap_expected_1050pm", "nyt_model_median_1050pm", "mkt_median_8am", "mkt_median_1050pm",
            "err_mkt_median_8am", "err_mkt_median_1050pm", "err_ap_expected_1050pm", "err_nyt_model_median_1050pm", "pit_8am", "pit_1050pm",
            "overround_1050pm"]
    print(T[[c for c in show if c in T]].round(2).sort_values("state").to_string(index=False))

    from scipy.stats import binomtest, spearmanr, wilcoxon
    c = T.dropna(subset=["err_mkt_median_1050pm", "err_ap_expected_1050pm"])
    S = []
    for lab, col in [("market, 8am ET", "err_mkt_median_8am"), ("market, 10:50pm ET", "err_mkt_median_1050pm"),
                     ("AP expected vote, 10:50pm ET", "err_ap_expected_1050pm"), ("NYT model median, 10:50pm ET", "err_nyt_model_median_1050pm")]:
        x = T[col].dropna()
        S.append({"estimate": lab, "races": len(x), "median_abs_err_pct": x.abs().median(), "mean_err_pct": x.mean(),
                  "share_too_low": float((x < 0).mean())})
    Sm = pd.DataFrame(S)
    w = wilcoxon(c.err_mkt_median_1050pm.abs(), c.err_ap_expected_1050pm.abs())
    rho = spearmanr(c.err_mkt_median_1050pm, c.err_ap_expected_1050pm)
    gap = 100 * (c.mkt_median_1050pm / c.ap_expected_1050pm - 1)
    print("\nH1 accuracy against the final count (% error; negative = too few votes expected):")
    print(Sm.round(2).to_string(index=False))
    print(f"  market vs AP at 10:50pm ET ({len(c)} races): median |market - AP| {gap.abs().median():.1f}%; market below AP in {(gap < 0).sum()}; "
          f"|error| market vs AP Wilcoxon p={w.pvalue:.3f}; Spearman(market error, AP error) {rho.statistic:+.2f} (p={rho.pvalue:.3f})")
    pit_rows = []
    for lab in ("8am", "1050pm"):
        v = T[f"pit_{lab}"].dropna().to_numpy()
        k50, k80 = int((np.abs(v - .5) < .25).sum()), int((np.abs(v - .5) < .4).sum())
        pit_rows.append({"checkpoint": lab, "races": len(v), "mean_pit": v.mean(), "central50": k50 / len(v), "p50": binomtest(k50, len(v), .5).pvalue,
                         "central80": k80 / len(v), "p80": binomtest(k80, len(v), .8).pvalue, "below_10pct": int((v < .1).sum()), "above_90pct": int((v > .9).sum())})
    P = pd.DataFrame(pit_rows)
    print("\nH2 calibration of the market's turnout distribution (uniform: central50 0.5, central80 0.8, mean 0.5):")
    print(P.round(3).to_string(index=False))
    Sm["_"] = ""
    pd.concat([Sm.drop(columns="_"), P], axis=0, ignore_index=True).to_csv("probe2/xturnout_summary.csv", index=False)
    ms = T[T.state == "MS"]
    if len(ms):
        m = ms.iloc[0]
        print(f"\nH3 Mississippi: final {m.final_total:,.0f}; AP expected at 10:50pm {m.ap_expected_1050pm:,.0f}; NYT model median "
              f"{m.nyt_model_median_1050pm:,.0f}; market median 8am {m.get('mkt_median_8am', np.nan):,.0f}, 10:50pm {m.get('mkt_median_1050pm', np.nan):,.0f} "
              f"(80% {m.get('mkt_q10_1050pm', np.nan):,.0f}..{m.get('mkt_q90_1050pm', np.nan):,.0f}); counted at 10:50pm {m.counted_1050pm:,.0f}")
        rem_ap = m.ap_expected_1050pm - m.counted_1050pm
        rem_mk = m.get("mkt_median_1050pm", np.nan) - m.counted_1050pm
        print(f"  remaining vote implied at 10:50pm: AP {rem_ap:,.0f}, market {rem_mk:,.0f}, actual {m.final_total - m.counted_1050pm:,.0f}")
    plot(T, Sm, P)


def plot(T, Sm, P):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    INK, INK2, GRID, SURF, POLY, AP, NYTc, GREY, ORNG = "#0b0b0b", "#52514e", "#e4e3df", "#fcfcfb", "#6d28d9", "#16a34a", "#2a78d6", "#b9b8b3", "#d9480f"
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9.5, "axes.edgecolor": INK2, "axes.labelcolor": INK2,
                         "xtick.color": INK2, "ytick.color": INK2, "axes.spines.top": False, "axes.spines.right": False})
    fig, ax = plt.subplots(1, 3, figsize=(18, 6.6))
    fig.patch.set_facecolor(SURF)
    for a in ax:
        a.set_facecolor(SURF); a.grid(color=GRID, lw=0.8)
    # 1. errors by state, three estimates
    a = ax[0]
    Ts = T.dropna(subset=["err_mkt_median_1050pm"]).sort_values("err_ap_expected_1050pm").reset_index(drop=True)
    y = np.arange(len(Ts))
    a.scatter(Ts.err_mkt_median_8am, y, s=16, color=GREY, label="market, 8am ET", zorder=2)
    a.scatter(Ts.err_mkt_median_1050pm, y, s=22, color=POLY, label="market, 10:50pm ET", zorder=3)
    a.scatter(Ts.err_ap_expected_1050pm, y, s=22, marker="D", color=AP, label="AP expected vote, 10:50pm", zorder=3)
    a.scatter(Ts.err_nyt_model_median_1050pm, y, s=22, marker="^", color=NYTc, label="NYT model median, 10:50pm", zorder=3)
    a.axvline(0, color=INK, lw=0.8)
    a.set_yticks(y, Ts.state, fontsize=7.5)
    for i, s in enumerate(Ts.state):
        if s == "MS":
            a.get_yticklabels()[i].set_color(ORNG)
    a.set_xlabel("error vs the final count (%): negative = expected too few votes")
    a.set_xlim(-25, 25)
    a.set_title("1. Expected total Senate votes by state: market vs AP vs NYT", loc="left", fontsize=10)
    a.legend(fontsize=7.5, frameon=False, loc="lower right")
    # 2. accuracy summary
    a = ax[1]
    a.bar(range(len(Sm)), Sm.median_abs_err_pct, 0.55, color=[GREY, POLY, AP, NYTc])
    for i, r in Sm.iterrows():
        a.text(i, r.median_abs_err_pct + 0.1, f"{r.median_abs_err_pct:.1f}%\nmean {r.mean_err_pct:+.1f}%\n{r.races} races", ha="center", fontsize=8, color=INK2)
    a.set_xticks(range(len(Sm)), [e.replace(", ", "\n") for e in Sm.estimate], fontsize=8)
    a.set_ylabel("median |error| vs final count (%)")
    a.set_ylim(0, Sm.median_abs_err_pct.max() * 1.5)
    a.set_title("2. Who knew the denominator best?", loc="left", fontsize=10)
    # 3. PIT
    a = ax[2]
    bins = np.linspace(0, 1, 6)
    for lab, c, off in [("8am", GREY, -0.025), ("1050pm", POLY, 0.025)]:
        v = T[f"pit_{lab}"].dropna()
        h, _ = np.histogram(v, bins)
        a.bar(bins[:-1] + 0.1 + off, h / len(v) * 5, 0.05, color=c, label=f"{'8am ET' if lab == '8am' else '10:50pm ET'} ({len(v)} races)")
    a.axhline(1, color=INK2, ls="--", lw=0.8)
    a.set_xlabel("where the final total fell in the market's distribution (PIT)")
    a.set_ylabel("density (flat at 1 = calibrated)")
    a.set_title("3. Is the market's turnout distribution calibrated?", loc="left", fontsize=10)
    a.legend(fontsize=8, frameon=False)
    fig.suptitle("Does the market know the denominator? Polymarket 2026 Senate turnout markets vs AP's expected vote (historical)",
                 x=0.01, ha="left", fontsize=13)
    fig.subplots_adjust(left=0.05, right=0.99, top=0.86, bottom=0.14, wspace=0.25)
    fig.savefig("probe2/plots/xturnout.png", dpi=150, facecolor=SURF)
    print("saved probe2/plots/xturnout.png")


if __name__ == "__main__":
    main()
