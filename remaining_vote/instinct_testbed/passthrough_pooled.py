# Step: synthesis, the formal test of the project's strongest finding. Status: current. Index: SCRIPTS.md
"""Do late-closing markets absorb the full national swing that earlier states reveal on election night?

Pools 2022 (Polymarket), 2024 and 2026 (Kalshi). Each competitive race (Democrat 5-95% at 6pm ET) contributes its move
from 6pm to its own poll close and the move that the result justified. "Share absorbed" = total move toward the year's
overperforming party / total move the results justified. 95% intervals and p-values come from 5,000 race bootstraps within year.
H0a (rational, full absorption): share >= 1.   H0b (no learning across states): share <= 0.
Note: this uses all competitive races open before their own close, a slightly broader set than Round 12's table, so the
per-year shares differ a little from the 0.42/0.44 reported there.
"""
import re

import numpy as np
import pandas as pd
from scipy.stats import binomtest

R = pd.read_csv("probe2/xreplicate_races.csv")
R = R[R.pD_6pm.between(0.05, 0.95) & R.pD_own_close.notna() & R.winner_party.isin(["D", "R"]) & (R.hours_before_own_close > 0)]
rows = [(int(r.year), r.pD_6pm, r.pD_own_close, 1.0 if r.winner_party == "D" else 0.0) for r in R.itertuples()]
S = pd.read_csv("third_cycle/results/summary_2022.csv")
s = S[(S.test == "P2") & S.staleness.str.contains("60")].races_list.iloc[0]
rows += [(2022, float(a), float(b), float(w)) for a, b, w in re.findall(r"([\d.]+)->([\d.]+) \(D won (\d)\)", s)]
D = pd.DataFrame(rows, columns=["year", "p6", "pc", "won"])


def share(d):
    num = den = 0.0
    for _, g in d.groupby("year"):
        sg = np.sign((g.won - g.p6).sum())
        num += sg * (g.pc - g.p6).sum()
        den += sg * (g.won - g.p6).sum()
    return num / den


rng = np.random.default_rng(0)
out = []
for label, d in [("2022", D[D.year == 2022]), ("2024", D[D.year == 2024]), ("2026", D[D.year == 2026]), ("pooled", D)]:
    bs = np.array([share(pd.concat([g.sample(len(g), replace=True, random_state=int(rng.integers(1e9)))
                                    for _, g in d.groupby("year")])) for _ in range(5000)])
    right = wrong = 0
    for _, g in d.groupby("year"):
        m = np.sign((g.won - g.p6).sum()) * (g.pc - g.p6)
        right += int((m > 0.02).sum())
        wrong += int((m < -0.02).sum())
    out.append({"sample": label, "races": len(d), "share_absorbed": share(d), "lo95": np.percentile(bs, 2.5),
                "hi95": np.percentile(bs, 97.5), "p_full_absorption": np.mean(bs >= 1), "p_no_absorption": np.mean(bs <= 0),
                "moved_right": right, "moved_wrong": wrong, "sign_test_p": binomtest(right, right + wrong, 0.5).pvalue})
T = pd.DataFrame(out)
T.to_csv("probe2/passthrough_pooled.csv", index=False)
print(T.to_string(index=False, float_format=lambda v: f"{v:.4g}"))
