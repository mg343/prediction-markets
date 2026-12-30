# Step: synthesis, replaces the "share absorbed" reading of passthrough_pooled.py. Status: current. Index: SCRIPTS.md
"""How much do late-closing markets move on election night before their own count starts?

Same 74 races as passthrough_pooled.py: competitive (Democrat 5-95% at 6pm ET) Senate, governor and presidential races
that were still open at 6pm ET, in 2022 (Polymarket), 2024 and 2026 (Kalshi). For each race we take the price move from
6pm ET to the race's own poll close, in percentage points of the Democrat's price. During that window the race has no
votes of its own counted, so any move comes from other news, mainly earlier states' results.

Reported, overall and by year:
  - median and mean absolute move (how big the reaction is, whatever its direction);
  - median and mean signed move toward the year's direction (positive = toward the party that did better than the
    6pm prices expected that year). The direction is set from final results, so it uses hindsight; it says which way
    the prices moved, not how far they should have moved;
  - races with a clear move (more than 2 points) in the year's direction and against it.
This is descriptive only. It does not say what an efficient market should have done: early states reveal the national
lean, not each late race's own count, so the right size of move is unknown here. The earlier "share absorbed" (0.32) in
passthrough_pooled.py divided by the move to the final 0/1 result, which is not a valid benchmark (see FINDINGS.md,
correction of 29 December 2026).
Output: probe2/swing_reaction.csv
"""
import re

import numpy as np
import pandas as pd

R = pd.read_csv("probe2/xreplicate_races.csv")
R = R[R.pD_6pm.between(0.05, 0.95) & R.pD_own_close.notna() & R.winner_party.isin(["D", "R"]) & (R.hours_before_own_close > 0)]
rows = [(int(r.year), r.pD_6pm, r.pD_own_close, 1.0 if r.winner_party == "D" else 0.0) for r in R.itertuples()]
S = pd.read_csv("third_cycle/results/summary_2022.csv")
s = S[(S.test == "P2") & S.staleness.str.contains("60")].races_list.iloc[0]
rows += [(2022, float(a), float(b), float(w)) for a, b, w in re.findall(r"([\d.]+)->([\d.]+) \(D won (\d)\)", s)]
D = pd.DataFrame(rows, columns=["year", "p6", "pc", "won"])

D["move_pp"] = 100 * (D.pc - D.p6)
D["direction"] = D.year.map(D.groupby("year").apply(lambda g: np.sign((g.won - g.p6).sum())))
D["signed_pp"] = D.direction * D.move_pp

out = []
for label, d in [("2022", D[D.year == 2022]), ("2024", D[D.year == 2024]), ("2026", D[D.year == 2026]), ("pooled", D)]:
    out.append({"sample": label, "races": len(d),
                "median_abs_move_pp": d.move_pp.abs().median(), "mean_abs_move_pp": d.move_pp.abs().mean(),
                "median_signed_move_pp": d.signed_pp.median(), "mean_signed_move_pp": d.signed_pp.mean(),
                "clear_moves": int((d.move_pp.abs() > 2).sum()),
                "moved_right": int((d.signed_pp > 2).sum()), "moved_wrong": int((d.signed_pp < -2).sum())})
T = pd.DataFrame(out)
T.to_csv("probe2/swing_reaction.csv", index=False)
print(T.to_string(index=False, float_format=lambda v: f"{v:.1f}"))
