# Third election year: design (written before looking at prices against outcomes)

## Question

Two election-night patterns rest on two years of Kalshi data (2024, 2026). Are they regularities, or two draws that happened to line up?

- **P1. Favourites underpriced at poll close.** Pooled over 141 races, prices implied 13.4 upsets and 5 happened (p = 0.004).
- **P2. Late states only half-learn the national swing.** Competitive races that closed at 8pm ET or later moved only 42% (2024) and 44% (2026) of the way from their 6pm price toward the year's result before their own count began.

A third year on a different venue is an independent draw. Kalshi had no state election markets before October 2024, so the candidate is **Polymarket 2020** (president by state, Senate, governor) or **Polymarket 2022** (Senate, governor). PredictIt is checked as a fallback, but it has no public price history.

## Hypotheses

**P1.** H0: at poll close, the number of favourite losses equals the sum of (1 − favourite price), so prices are calibrated. H1: fewer upsets than implied (one-sided).
- *If H1 holds:* three years, two venues and both partisan directions show the same thing. That makes it a property of election-night markets, not a Kalshi quirk or a lucky year.
- *If H0 holds:* the 2024/2026 result is year-specific, or specific to Kalshi. Either answer is useful. It would mean "a 70–90% favourite is safer than it looks" is not something a reader can rely on.

**P2.** H0: before their own poll close, competitive late-closing markets fully absorb the swing the early states show (gap closed ≈ 100%), or they don't move with it at all (≈ 0%). H1: they move the right way but only part of the way, roughly 25–75%.
- *If H1 holds:* partial cross-state learning repeats in a third year, with the year's own swing direction.
- *If the share is near 100%:* 2024/2026 under-reaction is not general. Maybe Polymarket's 2020 crowd priced correlation better.
- *If it is near 0% or negative:* in that year the early states gave no usable signal, or the market ignored it. 2020 is the obvious case, because early-counted mail ballots made early returns misleading (see confounds).

## Measures (copied from Rounds 10–12, `xreplicate.py`)

- **Price.** The last *printed trade* price of the eventual winner's contract at or before time t, taken from the Polymarket trades API. (Kalshi used the bid/ask mid. Polymarket's trade history has no historical book.)
- **Staleness rule.** A price counts only if the last trade is ≤ 60 minutes old at the checkpoint (same freshness window as Round 13). If there is no fresh trade, the race is dropped from that checkpoint. As a robustness check, I also report a looser ≤ 6 h window.
- **Poll close.** The state's last poll-closing time, from the NYT results JSON (Wayback) for that year.
- **Call.** AP's call (NYT `winner_accepted_at`). A race is "uncalled" at t if t < call.
- **P1 statistic.** At poll close, among uncalled races with a fresh price: implied upsets = Σ(1 − max(p, 1 − p)), actual = number of races with p < 0.5. p-value = P(upsets ≤ actual) under independent Bernoulli(1 − fav) draws, i.e. the Poisson-binomial, by 100,000 simulations. Same at 8am ET and +1 h as secondary checkpoints.
- **P2 statistic.** Two-way races, poll close ≥ 2 h after 5:55pm ET, Democratic price at 5:55pm in [0.05, 0.95]. Gap closed = (Σ pD at own close − Σ pD at 5:55pm) / (Σ D wins − Σ pD at 5:55pm), with a 90% race bootstrap (4,000 draws). Both prices must pass the staleness rule. Also counted: races that moved ≥ 2 points toward or against the overperforming party.

## Confounds

- **Thin markets and stale prices.** Polymarket's 2020 state markets may have traded rarely, so a "price at poll close" can be hours old. The staleness rule handles this, at the cost of sample size. Last-trade prices bounce between bid and ask, which adds noise but no bias toward 50¢.
- **Venue.** Polymarket in 2020/2022 charged no trading fee, settled in USDC, and was closed to US users from 2022, so it had a different crowd. A difference from Kalshi may therefore be about the venue, not the year.
- **Settlement delay.** In 2020, presidential markets settled weeks later, and the "stolen election" trading kept Trump contracts bid after the call. That ties up capital, which pushes favourites below 1 (it inflates P1). I measure only up to the AP call.
- **2020 blue shift.** Mail ballots were counted early in some states and late in others, so early returns did not show a clean national swing. P2 could fail in 2020 for reasons that have nothing to do with market timidity. 2022 has a milder version of this.
- **One year = one draw.** Races within a year share the swing. The race-level p-value treats them as independent and overstates the evidence. The real unit is the year.

## Decision rule

- **P1 replicates** if, at poll close with fresh prices: n ≥ 30 races, actual < implied, and the race-level p ≤ 0.10. It is **contradicted** if actual ≥ implied. Anything else is **inconclusive**: the direction matches but the p-value is too weak.
- **P2 replicates** if n ≥ 8 competitive late races and the gap closed is in 20–80% with the bootstrap CI excluding 100%. It is **contradicted** if the CI includes 100% and excludes ≤ 20%, or if the point estimate is ≤ 0. It is **inconclusive** otherwise, including n < 8.
- **Feasibility.** If neither year gives ≥ 30 races with a fresh price at poll close, stop and report why.
