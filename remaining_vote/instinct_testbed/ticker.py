# Step: Ticker strip: plotting helper imported by the models-vs-Kalshi plots. Status: tool.  Index: SCRIPTS.md
"""Information-update ticker strip for the models-vs-Kalshi plots.

A thin strip under each probability panel marks every timestamp at which new public information entered the models
(or was published alongside them), one row per source:
  count  county count snapshot: civicAPI first-seen time of a snapshot in which some county's votes changed
  late   late / mail / provisional batch: a count snapshot where at least half of the new votes came from counties that
         already showed 100% of precincts (the "late tail" the models treat separately), or any snapshot in the
         expected-vote era (civicAPI reports AP's expected-vote share; all precincts are in)
  ap     AP expected total vote changes (NYT results JSON capture time; the change itself happened at or before it)
  nyt    NYT live model run published (model run time; shown for information, not a model input)
  call   AP race call (NYT outcome.winner_accepted_at)
Kalshi stays the continuous line in the panel above.
"""
import numpy as np
import pandas as pd
import matplotlib.dates as mdates
from matplotlib.lines import Line2D
from mpl_toolkits.axes_grid1 import make_axes_locatable

INK, INK2, NYTC, LATE, CALL = "#0b0b0b", "#52514e", "#f2c200", "#0e7490", "#c2255c"
ROWS = ["count", "late", "ap", "nyt", "call"]
STYLE = {
    "count": dict(marker="|", ms=9, mew=0.9, color=INK, label="county count snapshot (civicAPI)"),
    "late": dict(marker="|", ms=11, mew=2.2, color=LATE, label="late / mail / provisional batch (counties already at 100% precincts)"),
    "ap": dict(marker="s", ms=5.5, mew=0.6, color=NYTC, mec=INK, label="AP expected total vote changes (NYT capture)"),
    "nyt": dict(marker="*", ms=10, mew=0.6, color=NYTC, mec=INK, label="NYT live model run published"),
    "call": dict(marker="v", ms=7, mew=0.6, color=CALL, mec=INK, label="AP race call"),
}
SHORT = {"count": "counts", "late": "late/mail", "ap": "AP exp.", "nyt": "NYT run", "call": "AP call"}


def count_events(cc):
    """cc: one row per (t, fips) with columns t, fips, pct (0-100), n (votes). Returns [(t, 'count'|'late')]."""
    piv_n = cc.pivot_table(index="t", columns="fips", values="n", aggfunc="last").sort_index().ffill().fillna(0)
    piv_p = cc.pivot_table(index="t", columns="fips", values="pct", aggfunc="last").sort_index().ffill().fillna(0)
    ev = []
    prev_n, prev_p = None, None
    for t in piv_n.index:
        n, p = piv_n.loc[t].to_numpy(float), piv_p.loc[t].to_numpy(float)
        if prev_n is not None:
            dn = np.maximum(n - prev_n, 0)
            if dn.sum() > 0 or not np.array_equal(p, prev_p):
                ev_era = (p < 100).all() and p.max() <= 99 and p.min() > 50 and n.sum() > 0
                late = ev_era or (dn.sum() > 0 and dn[prev_p >= 100].sum() >= 0.5 * dn.sum())
                ev.append((t, "late" if late else "count"))
        elif n.sum() > 0:
            ev.append((t, "count"))
        prev_n, prev_p = n, p
    return ev


def strip(ax, events, x0, x1, tick=None, fmt=None, size="13%", label_rows=True, fontsize=7, rows=None, scale=1.0):
    """Add the ticker strip under `ax` (sharing x). Moves the x tick labels to the strip. Returns the strip axes."""
    div = make_axes_locatable(ax)
    s = div.append_axes("bottom", size=size, pad=0.06, sharex=ax)
    if rows is None:
        rows = [r for r in ROWS if any(k == r and x0 <= t <= x1 for t, k in events)] or ["count"]
    y = {r: len(rows) - 1 - i for i, r in enumerate(rows)}
    for r in rows:
        ts = [t for t, k in events if k == r and x0 <= t <= x1]
        if ts:
            st = STYLE[r]
            s.plot(ts, [y[r]] * len(ts), ls="", marker=st["marker"], ms=st["ms"] * scale, mew=st["mew"] * scale, color=st["color"],
                   mec=st.get("mec", st["color"]), zorder=3, clip_on=False)
        s.axhline(y[r], color="#e4e3df", lw=0.6, zorder=1)
    s.set_ylim(-0.7, len(rows) - 0.3)
    s.set_yticks([y[r] for r in rows], [SHORT[r] for r in rows] if label_rows else [""] * len(rows), fontsize=fontsize)
    s.tick_params(axis="y", length=0, pad=2)
    for sp in ("top", "right", "left"):
        s.spines[sp].set_visible(False)
    s.set_facecolor(ax.get_facecolor())
    ax.tick_params(labelbottom=False)
    s.set_xlim(x0, x1)
    if tick is not None:
        s.xaxis.set_major_locator(tick)
    if fmt is not None:
        s.xaxis.set_major_formatter(fmt)
    return s


def rows_in(events, x0, x1):
    """Sources with at least one event in [x0, x1], in ROWS order (use the same rows for side-by-side panels)."""
    return [r for r in ROWS if any(k == r and x0 <= t <= x1 for t, k in events)] or ["count"]


def legend_handles(kinds=ROWS, labels=None):
    labels = labels or {}
    return [Line2D([], [], ls="", marker=STYLE[k]["marker"], ms=STYLE[k]["ms"] * 0.9, mew=STYLE[k]["mew"], color=STYLE[k]["color"],
                   mec=STYLE[k].get("mec", STYLE[k]["color"]), label="ticker: " + labels.get(k, STYLE[k]["label"])) for k in kinds]


def drop_bottom_ticks(ax):
    """Remove the old in-panel update ticks (vlines = LineCollections) drawn by models.panel."""
    from matplotlib.collections import LineCollection
    for c in list(ax.collections):
        if isinstance(c, LineCollection):
            c.remove()
