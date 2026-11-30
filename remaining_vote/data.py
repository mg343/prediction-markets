"""Pull the MS Senate 2026 data from public sources and graph it on one time axis.

x = time (ET).  y = percent, 0-100:
  - Stacked bars: at each civicAPI snapshot the full height is 100% of votes counted so far, split bottom-to-top
    into Colom (blue), Hyde-Smith (red) and Pinkins (purple). Each bar lasts until the next count update.
  - Green line: Kalshi's probability that Colom wins (SENATEMS-26-D mid price, 1-min), through the bars.
  - Diamonds: NYT's count (Colom % of all votes) at each Wayback capture, as a cross-check on the blue/red boundary.
Vote sources pulled (each value kept at the time that source recorded it; all go into data/ms_sources.csv):
      civicAPI     every snapshot civicAPI stored (time = first seen by civicAPI)      ~175 points  -> the bars
      elex-night   GitHub replay folders of a civicAPI archiver (time = folder time)   ~19 MS points -> CSV only
                   (it stores only margins, not each candidate's votes, so it can't be stacked)
      NYT          Wayback captures of NYT results JSON (time = Wayback capture time)  ~16 points  -> diamonds
Everything is public and needs no keys. Raw pulls are cached in data/raw/ so reruns are fast; use --refresh to re-pull.

Outputs:
  data/ms_sources.csv                  tidy table: source, time_utc, colom, hydesmith, pinkins, colom_2party_pct, ...
  plots/ms_data_overview.png           Nov 3 8pm ET -> Nov 17
  plots/ms_data_overview_night.png     election night only (Nov 3 8pm -> Nov 4 6pm ET)

Usage (needs pandas + matplotlib, e.g. the testbed venv):
  instinct_testbed/.venv/bin/python data.py [--refresh]
"""
import gzip
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.dates as mdates

HERE = os.path.dirname(os.path.abspath(__file__))
RAW = os.path.join(HERE, "data", "raw")
REFRESH = "--refresh" in sys.argv
UA = {"User-Agent": "remaining-vote-research"}
ET = "America/New_York"

CIVICAPI_RACE = 81004
KALSHI = ("SENATEMS-26", "SENATEMS-26-D")
ELEXNIGHT = "jayDesai101/elex-night"
NYT_URLS = [
    "https://static01.nyt.com/elections-assets/pages/data/2026-11-03/generated-res-c914906e-ms-g-s-2026-11-03.json",
    "https://static01.nyt.com/elections-assets/pages/data/2026-11-03/results-senate.json",
    "https://static01.nyt.com/elections-assets/pages/data/2026-11-03/results-mississippi.json",
]
NYT_RACE = "MS-G-S-2026-11-03"
START, END = pd.Timestamp("2026-11-03 12:00", tz="UTC"), pd.Timestamp("2026-11-17 05:00", tz="UTC")  # 7am ET Nov 3 ->
NIGHT0, NIGHT1 = pd.Timestamp("2026-11-03 23:00", tz="UTC"), pd.Timestamp("2026-11-04 23:00", tz="UTC")  # 6pm -> 6pm ET
KALSHI_CLOSE = pd.Timestamp("2026-11-11 23:04:39", tz="UTC")  # market closed; the 23:05 candle is a 0/1 book

# Notable moments (UTC), drawn as dashed lines. Which graphs show each: "n" = election night, "f" = full range.
# Poll hours: MS polls run 7am-7pm Central (NYT JSON pollClosingTimes: 2026-11-04T01:00Z). Count times are civicAPI
# first-seen; AP call from NYT JSON outcome.winner_accepted_at; final from NYT updated_at on the last capture.
EVENTS = [
    ("2026-11-03 13:00", "polls open (7am CT)", "f"),
    ("2026-11-04 01:00", "polls close (7pm CT)", "nf"),
    ("2026-11-04 02:52:02", "first count posted", "n"),
    ("2026-11-04 05:00", "midnight ET", "n"),
    ("2026-11-04 05:56:37", "Colom takes the lead (+28)", "nf"),
    ("2026-11-04 08:03:50", "last overnight update (+43)", "n"),
    ("2026-11-04 17:42:58", "count shows Colom +65", "n"),
    ("2026-11-11 22:59:11", "AP calls it for Colom; Kalshi closes 5 min later", "f"),
    ("2026-11-16 21:02:18", "final count (+8,031)", "f"),
]


# ---------------------------------------------------------------- helpers
def http(url, tries=5):
    for i in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=90) as r:
                b = r.read()
            return gzip.decompress(b) if b[:2] == b"\x1f\x8b" else b
        except urllib.error.HTTPError as e:
            if e.code in (429, 502, 503, 504) and i < tries - 1:
                time.sleep(float(e.headers.get("x-ratelimit-reset") or 2 * (i + 1)) + 0.5)
                continue
            raise
        except (urllib.error.URLError, TimeoutError):
            if i < tries - 1:
                time.sleep(2 * (i + 1)); continue
            raise


def cached(name, url):
    """Fetch url once into data/raw/<name>; return parsed JSON."""
    path = os.path.join(RAW, name)
    if REFRESH or not os.path.exists(path):
        body = http(url)                     # raises on failure, before anything touches the cache
        parsed = json.loads(body)            # only valid JSON gets cached
        os.makedirs(os.path.dirname(path), exist_ok=True)
        open(path, "wb").write(body)
        return parsed
    return json.load(open(path))


def row(source, t, c, h, p=None, **extra):
    return {"source": source, "time_utc": pd.Timestamp(t).tz_convert("UTC") if pd.Timestamp(t).tzinfo else pd.Timestamp(t, tz="UTC"),
            "colom": c, "hydesmith": h, "pinkins": p, "colom_2party_pct": 100 * c / (c + h) if c + h else None, **extra}


# ---------------------------------------------------------------- pullers
def pull_kalshi():
    base = "https://api.elections.kalshi.com/trade-api/v2"
    series, tk = KALSHI
    out, a, step = [], int(START.timestamp()), 4000 * 60
    while a < int(END.timestamp()):
        b = min(int(END.timestamp()), a + step)
        d = cached(f"kalshi/{tk}_{a}_{b}.json",
                   f"{base}/series/{series}/markets/{tk}/candlesticks?start_ts={a}&end_ts={b}&period_interval=1")
        out += d.get("candlesticks", [])
        a = b
    k = pd.DataFrame([{"time_utc": pd.to_datetime(x["end_period_ts"], unit="s", utc=True),
                       "bid": float(x["yes_bid"]["close_dollars"]), "ask": float(x["yes_ask"]["close_dollars"])}
                      for x in out]).drop_duplicates("time_utc").sort_values("time_utc")
    k = k[k.time_utc <= KALSHI_CLOSE.ceil("min") - pd.Timedelta(minutes=1)]
    k["kalshi_colom_pct"] = 50 * (k.bid + k.ask)
    print(f"kalshi: {len(k)} one-minute candles, {k.time_utc.min()} .. {k.time_utc.max()}")
    return k


def civicapi_snapshots():
    """Yield (timestamp, payload) for every stored snapshot. Falls back to the testbed's saved copy of the same
    civicAPI history if the API is unreachable (it returned Cloudflare 522/523 on 2026-11-30)."""
    base = f"https://civicapi.org/api/v2/race/{CIVICAPI_RACE}/history"
    try:
        ts = sorted(cached(f"civicapi/{CIVICAPI_RACE}_history.json", base)["timestamps"])
        for t in ts:
            yield t, cached(f"civicapi/{CIVICAPI_RACE}/{t.replace(':', '-')}.json", f"{base}/{urllib.parse.quote(t)}")
    except (urllib.error.URLError, json.JSONDecodeError) as e:
        local = os.path.join(HERE, "instinct_testbed", "probe2", "civicapi", f"snap_{CIVICAPI_RACE}")
        print(f"civicAPI unreachable ({e}); using the saved copy in {os.path.relpath(local, HERE)}/")
        for f in sorted(os.listdir(local)):
            d = json.load(open(os.path.join(local, f)))
            yield d.get("timestamp") or f[:-5], d


def pull_civicapi():
    rows = []
    for t, d in civicapi_snapshots():
        d = d.get("data", d)
        v = {c["name"]: c["votes"] for c in d["candidates"]}
        rows.append(row("civicAPI", t, v["Scott Colom"], v["Cindy Hyde-Smith"], v.get("Ty Pinkins"),
                        pct_reporting=d.get("percent_reporting")))
    print(f"civicAPI: {len(rows)} snapshots")
    return rows


def pull_elexnight():
    tree = cached("elexnight/tree.json", f"https://api.github.com/repos/{ELEXNIGHT}/git/trees/main?recursive=1")
    paths = sorted(x["path"] for x in tree["tree"] if x["path"].startswith("web/public/replay/")
                   and x["path"].endswith("map__office-senate.json"))
    rows = []
    for p in paths:
        stamp = p.split("/")[3]                                    # e.g. 20261104T060000Z
        d = cached(f"elexnight/{stamp}.json", f"https://raw.githubusercontent.com/{ELEXNIGHT}/main/{p}")
        ms = [r for r in d if r.get("state_po") == "MS" and r.get("total_votes")]
        if not ms:
            continue
        # margin_pp is the county's Colom-minus-Hyde-Smith margin as a share of the two-party vote (checked
        # against civicAPI: Adams 2730 / 9598 = 28.44). Statewide two-party share is total-weighted, which
        # treats each county's minor-party share as equal; this is accurate to ~0.1 pt.
        tot = sum(r["total_votes"] for r in ms)
        m = sum(r["margin_pp"] * r["total_votes"] for r in ms) / tot
        rows.append({"source": "elex-night", "time_utc": pd.Timestamp(stamp, tz="UTC"), "colom": None, "hydesmith": None,
                     "pinkins": None, "colom_2party_pct": 50 + m / 2, "total_votes": tot})
    print(f"elex-night: {len(rows)} replay folders with MS data")
    return rows


def pull_nyt():
    rows = []
    for url in NYT_URLS:
        cdx = ("https://web.archive.org/cdx/search/cdx?" + urllib.parse.urlencode(
            {"url": url, "from": "20261103", "to": "20261118", "output": "json", "filter": "statuscode:200"}))
        name = url.rsplit("/", 1)[1]
        caps = cached(f"nyt/cdx_{name}", cdx)[1:]
        for cap in caps:
            ts = cap[1]
            try:
                d = cached(f"nyt/{ts}_{name}", f"https://web.archive.org/web/{ts}id_/{url}")
                race = next(r for r in d["races"] if r["nyt_id"] == NYT_RACE)
            except Exception as e:                                  # bad/missing capture: skip, keep going
                print(f"  NYT capture {ts} {name}: skipped ({type(e).__name__})")
                continue
            st = next(u for u in race["reporting_units"] if u["level"] == "state")
            v = {c["nyt_id"].split("-")[0]: c["votes"]["total"] for c in st["candidates"]}
            rows.append(row("NYT (Wayback)", pd.Timestamp(ts, tz="UTC"), v["colom"], v["hydesmith"], v.get("pinkins"),
                            pct_reporting=st.get("eevp"), provider_updated_at=race.get("updated_at"), file=name))
    rows = pd.DataFrame(rows).drop_duplicates(["time_utc", "colom", "hydesmith"]).to_dict("records")
    print(f"NYT (Wayback): {len(rows)} captures")
    return rows


# ---------------------------------------------------------------- graph
# Stacked bars: at each civicAPI snapshot the full height is 100% of votes counted so far, split bottom-to-top into
# Colom, Hyde-Smith and Pinkins (independent). Each bar runs until the next snapshot, so a bar edge = a count update.
# Kalshi's P(Colom wins) is drawn on the same 0-100 scale as a green line through the bars.
COLOM, HYDE, PINK, KAL = "#2a78d6", "#d64545", "#8e5cc7", "#16a34a"
INK, INK2, SURF = "#0b0b0b", "#52514e", "#fcfcfb"


def graph(k, v, x0, x1, path, title, tick, fmt, which, label_at):
    import matplotlib.patheffects as pe
    from matplotlib.patches import Patch
    from matplotlib.lines import Line2D
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10, "axes.edgecolor": INK2, "axes.labelcolor": INK2,
                         "xtick.color": INK2, "ytick.color": INK2, "axes.spines.top": False, "axes.spines.right": False})
    fig, ax = plt.subplots(figsize=(13, 7))
    fig.patch.set_facecolor(SURF); ax.set_facecolor(SURF)

    c = v[v.source == "civicAPI"].sort_values("time_utc")
    c = c[c.time_utc <= x1]
    start = c.time_utc.clip(lower=x0)
    end = c.time_utc.shift(-1).fillna(x1).clip(upper=x1)
    keep = end > x0
    c, start, end = c[keep], start[keep], end[keep]
    tot = c.colom + c.hydesmith + c.pinkins.fillna(0)
    pc, ph, pp = 100 * c.colom / tot, 100 * c.hydesmith / tot, 100 * c.pinkins.fillna(0) / tot
    x, w = mdates.date2num(start), mdates.date2num(end) - mdates.date2num(start)
    edge = dict(align="edge", edgecolor=SURF, linewidth=0.08)
    ax.bar(x, pc, w, color=COLOM, **edge)
    ax.bar(x, ph, w, bottom=pc, color=HYDE, **edge)
    ax.bar(x, pp, w, bottom=pc + ph, color=PINK, **edge)

    first = c.time_utc.min()
    if first > x0 and (first - x0) > 0.06 * (x1 - x0):      # label only where the gap is wide enough to read
        a = max(x0, pd.Timestamp(EVENTS[1][0], tz="UTC"))     # between polls close and the first count
        ax.text(a + (first - a) / 2, 62, "no count\npublished yet", ha="center", va="center", fontsize=8.5, color=INK2)

    # dots: each source's Colom % of all votes counted, at the time that source recorded it (sits on the blue/red edge)
    inwin = (v.time_utc >= x0) & (v.time_utc <= x1)
    civ = v[(v.source == "civicAPI") & inwin]
    ax.scatter(civ.time_utc, 100 * civ.colom / (civ.colom + civ.hydesmith + civ.pinkins), s=9, color=INK, lw=0, zorder=4)
    # elex-night stores only the two-party share; convert with the Pinkins share in civicAPI's latest snapshot
    ex = v[(v.source == "elex-night") & inwin].sort_values("time_utc")
    allc = v[v.source == "civicAPI"].sort_values("time_utc")
    pshare = (allc.pinkins / (allc.colom + allc.hydesmith + allc.pinkins)).rename("pshare")
    ex = pd.merge_asof(ex, pd.concat([allc.time_utc, pshare], axis=1), on="time_utc", direction="backward")
    ax.scatter(ex.time_utc, ex.colom_2party_pct * (1 - ex.pshare), marker="s", s=24, color=SURF, edgecolor=INK, lw=0.9, zorder=4)
    n = v[(v.source == "NYT (Wayback)") & inwin]
    ax.scatter(n.time_utc, 100 * n.colom / (n.colom + n.hydesmith + n.pinkins), marker="D", s=30, color=SURF,
               edgecolor=INK, lw=1, zorder=4)

    for t, label, where in EVENTS:
        t = pd.Timestamp(t, tz="UTC")
        if which not in where or not (x0 <= t <= x1):
            continue
        ax.axvline(t, color=INK, lw=0.9, ls=(0, (4, 3)), zorder=6)
        ax.text(t, 99, label + " ", rotation=90, ha="right", va="top", fontsize=8, color=INK, zorder=7,
                bbox=dict(boxstyle="square,pad=0.15", fc=SURF, ec="none", alpha=0.85))

    # what it converged on: Colom's share of the final count (last civicAPI snapshot, equal to NYT's final)
    fin = allc.iloc[-1]
    ftot = fin.colom + fin.hydesmith + fin.pinkins
    fpct = 100 * fin.colom / ftot
    ax.axhline(fpct, color=SURF, lw=1.2, ls=(0, (1, 2)), zorder=3)
    ax.text(x0 + label_at * (x1 - x0), fpct - 1.2, f"final count: Colom {fpct:.1f}% of all votes, won by "
            f"{int(fin.colom - fin.hydesmith):,}", ha="left", va="top", fontsize=8.5, color=SURF, zorder=7)
    kk = k[(k.time_utc >= x0) & (k.time_utc <= x1)]
    ax.step(kk.time_utc, kk.kalshi_colom_pct, where="post", color=KAL, lw=2, zorder=5,
            path_effects=[pe.Stroke(linewidth=4, foreground=SURF), pe.Normal()])

    if len(kk) and kk.time_utc.iloc[-1] >= KALSHI_CLOSE - pd.Timedelta(minutes=5):   # market close is in view
        last = kk.iloc[-1]
        ax.annotate(f"Kalshi's last price: {last.kalshi_colom_pct:.2f}%\n(settled YES = 100%)", (last.time_utc, last.kalshi_colom_pct),
                    xytext=(8, -26), textcoords="offset points", fontsize=8.5, color=INK, zorder=7,
                    bbox=dict(boxstyle="square,pad=0.2", fc=SURF, ec="none", alpha=0.9),
                    arrowprops=dict(arrowstyle="-", color=INK, lw=0.8))
    ax.set_ylim(0, 100); ax.set_yticks(range(0, 101, 25)); ax.set_ylabel("percent")
    ax.set_xlim(x0, x1)
    ax.xaxis.set_major_locator(tick)
    ax.xaxis.set_major_formatter(mdates.DateFormatter(fmt, tz=ET))
    ax.set_xlabel("time (ET)")
    ax.set_title(title, loc="left", fontsize=12.5, pad=10, color=INK)
    ax.legend(handles=[Patch(color=COLOM, label="Colom (D): % of votes counted"),
                       Patch(color=HYDE, label="Hyde-Smith (R): % of votes counted"),
                       Patch(color=PINK, label="Pinkins (I): % of votes counted"),
                       Line2D([], [], color=KAL, lw=2, label="Kalshi: chance Colom wins"),
                       Line2D([], [], ls="", marker="o", ms=4, color=INK, label="civicAPI count (Colom %)"),
                       Line2D([], [], ls="", marker="s", ms=6, mfc=SURF, mec=INK, label="elex-night count (Colom %)"),
                       Line2D([], [], ls="", marker="D", ms=6, mfc=SURF, mec=INK, label="NYT count (Colom %), Wayback")],
              loc="upper center", bbox_to_anchor=(0.5, -0.13), ncol=4, fontsize=8.5, frameon=False)
    fig.text(0.01, 0.005, "Bars: civicAPI race 81004 snapshots; each bar lasts until the next count update. "
             "Line: Kalshi SENATEMS-26-D mid, 1-min, until the market closed Nov 11. "
             "Dots: each source's count at the time it recorded it. Dashed lines: notable moments.",
             fontsize=7.5, color=INK2)
    fig.tight_layout(rect=(0, 0.02, 1, 1))
    os.makedirs(os.path.dirname(path), exist_ok=True)
    fig.savefig(path, dpi=150, facecolor=SURF)
    plt.close(fig)
    print("saved", os.path.relpath(path, HERE))


def main():
    os.makedirs(RAW, exist_ok=True)
    k = pull_kalshi()
    votes = pd.DataFrame(pull_civicapi() + pull_elexnight() + pull_nyt())
    votes["time_utc"] = pd.to_datetime(votes.time_utc, utc=True)
    votes = votes.sort_values(["time_utc", "source"]).reset_index(drop=True)
    votes["time_et"] = votes.time_utc.dt.tz_convert(ET).dt.strftime("%Y-%m-%d %H:%M:%S")
    # attach the Kalshi price at (or just before) each vote timestamp, for side-by-side reading
    votes = pd.merge_asof(votes, k[["time_utc", "kalshi_colom_pct"]], on="time_utc", direction="backward")
    votes.loc[votes.time_utc > k.time_utc.max(), "kalshi_colom_pct"] = None   # market closed
    votes.to_csv(os.path.join(HERE, "data", "ms_sources.csv"), index=False)
    print("saved data/ms_sources.csv:", votes.groupby("source").size().to_dict())

    graph(k, votes, START, END, os.path.join(HERE, "plots", "ms_data_overview.png"),
          "Mississippi Senate 2026: votes counted vs Kalshi odds",
          mdates.DayLocator(tz=ET), "%b %-d", "f", 0.14)
    graph(k, votes, NIGHT0, NIGHT1,
          os.path.join(HERE, "plots", "ms_data_overview_night.png"),
          "Mississippi Senate 2026, election night: votes counted vs Kalshi odds",
          mdates.HourLocator(byhour=range(0, 24, 2), tz=ET), "%-I %p\n%b %-d", "n", 0.47)


if __name__ == "__main__":
    main()
