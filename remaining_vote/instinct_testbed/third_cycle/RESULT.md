# Third election year (Polymarket, 2022 midterms): result

## In plain words

In 2022 the night's news again reached late-closing states only partway, but favourites did not win more often than their prices said. Take Pennsylvania's Senate race. At 5:55pm Eastern, before any polls had closed, Polymarket gave John Fetterman (D) a 40% chance. By 8pm, when Pennsylvania's own polls closed, the first returns from the 7pm states had started to show that the expected Republican wave wasn't coming, and Fetterman had risen to 49%. He won. Across the 12 competitive races that closed late, prices moved toward the Democrats in 11, but covered only about a fifth of the distance the results would justify. Favourites at poll close lost 4 of 21 races: Arizona governor (Hobbs was at 17% and won), Nevada Senate, Wisconsin governor and Kansas governor. The prices had implied 4.0 losses, which is exactly what happened. All four losing favourites were Republicans in a year that broke toward Democrats.

## Feasibility

- **2020: not feasible.** Polymarket listed only 6 state markets (presidential: AZ, FL, GA, NC, PA, TX). Kalshi did not exist for elections. PredictIt's public API serves only current markets, and I found no public price history to check beyond that.
- **2022: partly feasible.** Polymarket had 30 state markets (16 governor, 14 Senate). They ran on an automated market maker (AMM), not an order book, so the Data API `/v2/trades` returns nothing for them. The trades were instead decoded from on-chain Polygon logs (`FPMMBuy`/`FPMMSell` events from each market's maker contract), giving 4,914 trades from 7 to 10 November.
  - Georgia Senate is dropped: it went to a December runoff.
  - That leaves 29 races, so **the 30-race bar in DESIGN.md could not be met in any year on any venue.**
  - With the primary staleness rule (a trade ≤ 60 min before the checkpoint), 21 races have a price at poll close.
- Markets were thin: a median of about $2.5k traded on election day before poll close, against 10k contracts (2024) and 247k (2026) on Kalshi.
- AP call times: the NYT 2022 feed could not be fetched (the Internet Archive was offline). Poll-close times use NYT's convention, copied from its 2024 feed; state closing laws were the same in 2022. The poll-close and 8am checkpoints and the P2 window don't need call times, as in `xreplicate.py`.

## Numbers against 2024 and 2026

**P1: upsets at poll close, implied vs actual** (p = chance of this few if prices were right)

| Year (venue) | Races | Implied | Actual | p |
|---|---|---|---|---|
| 2026 (Kalshi) | 66 | 5.7 | 3 | 0.15 |
| 2024 (Kalshi) | 76 | 7.7 | 2 | 0.009 |
| **2022 (Polymarket), ≤ 60 min** | **21** | **4.0** | **4** | **0.63** |
| 2022, ≤ 6 h | 28 | 4.4 | 4 | 0.56 |
| 2022, 8am ET, ≤ 60 min | 13 | 3.6 | 4 | 0.73 |
| Pooled 3 years (descriptive) | 162 | 17.4 | 9 | 0.01 |

The pooled p still looks small, but 2022 contributes nothing to it: it adds 4.0 implied and 4 actual. The whole gap comes from 2024 and 2026.

**P2: share of the 5:55pm-to-result gap closed before own poll close** (competitive races: D 5–95% at 5:55pm, closing ≥ 2 h later)

| Year | Races | Toward / against the overperforming party | Gap closed (90% race bootstrap) |
|---|---|---|---|
| 2026 | 18 | 14 / 0 (D) | 44% (26–77%) |
| 2024 | 17 | 13 / 3 (R) | 42% (15–119%) |
| **2022, ≤ 60 min** | **12** | **11 / 1 (D)** | **22% (12–39%)** |
| 2022, ≤ 6 h | 19 | 15 / 1 (D) | 25% (15–43%) |

In 2022, Democrats won 11 of the 12 races where the 5:55pm prices expected 6.0. By each race's own poll close the prices expected 7.1. The one race that moved the wrong way was Arizona governor (Hobbs went from 20% to 17%, then won). Nevada governor moved toward the Democrat (19% to 29%) and the Republican won.

## Verdict (decision rule in DESIGN.md)

- **P1: not testable by the pre-registered rule** (21 races < 30). The direction is **contradictory**: actual (4) ≥ implied (4.0), and the same holds with the looser 6 h window (28 races). The third year shows no favourite underpricing.
- **P2: replicates, at the weak end.** There are 12 races (≥ 8). The gap closed is 22%, inside 20–80%, and the CI excludes 100%. The 6 h window gives the same result. The under-reaction is larger than in 2024/2026: about a quarter of the way instead of about 45%.

## What it means

- The two patterns come apart in 2022, and the way they come apart suggests how they are linked. If markets pass on only part of the national swing, then favourites from the swing party look underpriced and favourites from the other party look overpriced.
- In 2022 the close-race favourites were Republicans and the year broke toward Democrats, so the under-reaction produced upsets (AZ, NV, WI, KS), not fewer of them.
- So "favourites are underpriced" may not be a fixed property of election markets. It may be what under-reacting to the swing looks like in a year when the favourites happen to sit on the swing's side.
- This fits section 5 of STORY.md, where the miss was confined to general elections and ran with the swing. The half-passed national swing (P2) is the pattern that survived a third year, a different venue and a different crowd.

## Caveats

- **Thin AMM prices.** Polymarket's 2022 markets traded a few hundred to a few thousand dollars on election day. An AMM price does stand as a live quote between trades: the "last trade, any age" row gives 29 races, 4.4 implied vs 4 actual, the same answer. But each trade price includes slippage, and the 1.8% fee limits how close a favourite can be pushed to $1. That fee makes P1 *more* likely to show underpricing, and it didn't.
- **Venue and crowd.** 2022 Polymarket was closed to US users. A difference from Kalshi could come from the crowd, not the year.
- **Weak P2 race sample.** Several of the 12 races (OR, NY, WI and AZ governor, NV Senate) traded only every few minutes. One national swing again moves all races together, so "11 of 12" is closer to one observation than to twelve.
- **Timing.** Block timestamps are interpolated between anchor blocks every 500 blocks; spot checks show errors under 30 s. Poll-close times are NYT's usual main closing time, not the last one.
- **One more draw.** Three years make up two swing directions plus one year where the favourites sat against the swing. That is enough to question P1 as a general law, not enough to settle it.

## Files

`DESIGN.md` (written before the run), `feas_enum.py` and `feas_search.py` (market discovery), `rpc.py` and `pull_2022.py` (on-chain pull), `run_2022.py` (P1/P2), `results/races_2022.csv`, `results/summary_2022.csv`. Raw downloads are in `data/` (gitignored).
