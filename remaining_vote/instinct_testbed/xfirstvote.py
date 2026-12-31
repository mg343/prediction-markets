# Step: Round 31: where does a race's price sit just before its own first votes? Status: current. Index: SCRIPTS.md
"""Just before a state's first votes come in, has its market already moved the way the states already reporting lean?

Clock: each state's first reported votes (probe2/first_votes.csv; 2026 from civicAPI, 2024 from NYT captures).
The feed time lags the first county reports by about 5-10 minutes (Texas governor 2026: price jumps at 8:03pm, civicAPI
first votes 8:13pm), so the main cutoff is 10 minutes before the feed's first votes, but never before poll close.
Bounds: poll close itself (back=large) and the raw feed time (back=0).
For each competitive race (two candidates, Democrat 5-95% at 5:55pm ET):
  own move  = change in the Democrat's price from 5:55pm to one minute before its state's first votes. Nothing of its
              own has been counted, so this is all outside news;
  the lean  = at that same moment, the average change since 5:55pm among races whose states already had votes
              (undecided at 5:55pm, 3-97%); also how many such races there were.
One dot per race. Also reported: how much of the own move happens after poll close but before first votes (the
extra window poll close gives away).
2026 is the main result (Kalshi markets deeper, civicAPI timestamps); 2024 is secondary.
Outputs: probe2/xfirstvote_races.csv, plots/xfirstvote.png
"""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

import xreplicate as XR
from xwave import races

ET = "America/New_York"
MIN = pd.Timedelta(minutes=1)
rng = np.random.default_rng(31)


def build(year, P, F, back=10):
    R = races(P, year)
    fv = dict(zip(F.state, F.first_vote_utc))
    base = (XR.YEARS[year] + pd.Timedelta(hours=17, minutes=55)).tz_convert("UTC")
    for r in R:
        r["state"] = r["race"].split("-")[0][-2:]
        t = fv.get(r["state"], pd.NaT)
        # civicAPI's statewide time lags the first county reports by ~5-10 min (TX: price jump 8:03pm, civicAPI 8:13pm),
        # so the cutoff is `back` minutes earlier, never before the race's own poll close
        r["fv"] = t if pd.isna(t) else max(r["pc"], t - pd.Timedelta(minutes=back))
        r["p0"] = XR.at(r["pD"], base)
    rows = []
    for r in R:
        T = r["fv"]
        if pd.isna(T) or T <= base + 15 * MIN or not (0.05 <= r["p0"] <= 0.95):
            continue
        rep = [q for q in R if pd.notna(q["fv"]) and q["fv"] < T and q["race"] != r["race"] and 0.03 <= q["p0"] <= 0.97]
        # 2024 states with votes before the first capture have unknown times but certainly reported before T if T is later
        lean = [100 * (XR.at(q["pD"], T - MIN) - q["p0"]) for q in rep]
        own = 100 * (XR.at(r["pD"], T - MIN) - r["p0"])
        at_close = 100 * (XR.at(r["pD"], r["pc"] - MIN) - r["p0"])
        rows.append({"year": year, "race": r["race"], "state": r["state"],
                     "poll_close_et": r["pc"].tz_convert(ET).strftime("%H:%M"), "first_vote_et": T.tz_convert(ET).strftime("%H:%M"),
                     "wait_min": (T - base).total_seconds() / 60, "close_to_first_vote_min": (T - r["pc"]).total_seconds() / 60,
                     "p_555": r["p0"], "own_move_pp": own, "own_move_at_poll_close_pp": at_close,
                     "n_reported": len(lean), "lean_pp": np.mean(lean) if lean else np.nan})
    return pd.DataFrame(rows)


def summarise(d, label, quiet=False):
    d = d.dropna(subset=["lean_pp", "own_move_pp"])
    same = int((np.sign(d.lean_pp) == np.sign(d.own_move_pp)).sum())
    r = d.lean_pp.corr(d.own_move_pp)
    slope = np.polyfit(d.lean_pp, d.own_move_pp, 1)[0]
    null = [d.lean_pp.corr(pd.Series(rng.permutation(d.own_move_pp.values), index=d.index)) for _ in range(20000)]
    p = float(np.mean(np.abs(null) >= abs(r)))
    extra = (d.own_move_pp - d.own_move_at_poll_close_pp).abs().median()
    if not quiet: print(f"{label}: races {len(d)}; same direction {same}/{len(d)}; corr {r:+.2f} (permutation p {p:.3f}); "
          f"slope {slope:+.2f}; median |own move| {d.own_move_pp.abs().median():.1f} pts; "
          f"median extra move between poll close and first votes {extra:.1f} pts "
          f"(median gap {d.close_to_first_vote_min.median():.0f} min)")
    return {"sample": label, "races": len(d), "same_direction": same, "corr": r, "perm_p": p, "slope": slope}


def main():
    F = pd.read_csv("probe2/first_votes.csv")
    for c in ("first_vote_utc", "prev_obs_utc"):
        F[c] = pd.to_datetime(F[c], utc=True, format="mixed")
    F26 = F[F.year == 2026]
    D26 = build(2026, XR.panel26(), F26)
    F24 = F[F.year == 2024].copy()
    F24["first_vote_utc"] = F24.first_vote_utc.fillna(pd.Timestamp("2024-11-06 00:55", tz="UTC"))  # had votes by 7:55pm
    D24 = build(2024, XR.panel24(), F24)
    D = pd.concat([D26, D24], ignore_index=True)
    D.to_csv("probe2/xfirstvote_races.csv", index=False)
    print(D26.sort_values("wait_min").to_string(index=False, float_format=lambda v: f"{v:+.1f}"))
    S = [summarise(D26, "2026 (main)"), summarise(D24, "2024 (secondary)")]
    for back, lab in ((10 ** 4, "cutoff = poll close"), (0, "cutoff = raw feed time")):
        for y, P in ((2026, XR.panel26()), (2024, XR.panel24())):
            S.append(summarise(build(y, P, F26 if y == 2026 else F24, back), f"{y}, {lab}"))
    pd.DataFrame(S).to_csv("probe2/xfirstvote_summary.csv", index=False)

    d = D26.dropna(subset=["lean_pp"])
    fig, ax = plt.subplots(figsize=(6.6, 5))
    sc = ax.scatter(d.lean_pp, d.own_move_pp, c=d.wait_min / 60, cmap="viridis", s=45, zorder=3)
    for _, q in d.iterrows():
        ax.annotate(q.state + (" Sen" if q.race.startswith("SENATE") else " Gov"), (q.lean_pp, q.own_move_pp), xytext=(4, 2), textcoords="offset points", fontsize=8)
    xs = np.linspace(d.lean_pp.min(), d.lean_pp.max(), 2)
    ax.plot(xs, np.polyval(np.polyfit(d.lean_pp, d.own_move_pp, 1), xs), color="grey", lw=1)
    ax.axhline(0, color="k", lw=0.6); ax.axvline(0, color="k", lw=0.6)
    fig.colorbar(sc, ax=ax, label="hours from 5:55pm to its first votes")
    ax.set_xlabel("states already reporting: average move since 5:55pm\n(points toward Democrats, at the moment this race's first votes arrive)")
    ax.set_ylabel("this race: move since 5:55pm (points toward Democrats),\njust before its own first votes")
    s = S[0]
    ax.set_title(f"2026: just before its own votes, where does each market sit?\n"
                 f"same direction {s['same_direction']} of {s['races']}, correlation {s['corr']:+.2f}", fontsize=10)
    fig.tight_layout()
    fig.savefig("plots/xfirstvote.png", dpi=150)


if __name__ == "__main__":
    main()
