# Contrarian review of crowd_beliefs (2026-12-27), and what changed

At the user's request, an independent reviewer challenged the project from first principles, searched the literature and audited the code. I checked its key claims before acting on them. This file records what it found, what I verified, and what changed as a result.

## What already exists (claims checked)

| Question as first posed | Existing work | Status |
|---|---|---|
| Q1: long-shot bias on Kalshi; does it grow with horizon? | **Le (2026)**, *Decomposing Crowd Wisdom*, arXiv:2602.19520: 300k+ Kalshi and Polymarket contracts. Political markets are the most persistently *underconfident* domain (prices too close to 50%), on both venues. **Bürgi, Deng & Whelan (2025/26)**, *Makers and Takers*, CEPR DP20631: long-shot bias on Kalshi; takers lose about 32%, makers about 10%. **Page & Clemen (2013)**, *Economic Journal*: on Intrade the bias grows with time to expiry. | **Answered.** Verified that both papers exist and report this. |
| Q2: partisan gaps between Kalshi and Polymarket | Rothschild & Pennock (2014): gaps between exchanges are bounded by frictions. Forsythe et al. (1992): traders show wishful thinking, but the marginal price-setters don't. Our own remaining_vote work found the two venues agree closely. | Mostly answered; the likely result is "no gap". |
| Q3: are large trades informative? | Gómez-Cram, Guo, Kung & Jensen (2026): Polymarket wallets; about 3% of accounts are persistently skilled. Kalshi trades are anonymous, so trade size is a weak stand-in for identity. | **Answered, and better,** with wallet IDs. |
| Q4: reaction to scheduled news | Tsang & Yang (2026), arXiv:2603.03152: Polymarket 2024; the debate move partly reversed, the assassination-attempt move was permanent. | Direct precedent exists. |

## Design flaws the reviewer found (accepted)

1. **The horizon test can't separate people from plumbing.**
   - Kalshi has paid interest on cash *and open positions* since 10 Oct 2025 (4.05% APY at launch). Verified on Kalshi's help pages. Most of our markets close in 2026, so the cost of locking up money is about zero for them.
   - Even without interest, locking up money costs about rate × time, roughly 1¢ on a 95¢ contract over three months. That can't produce b ≈ 1.3 at one day.
   - A flat slope across horizons is also predicted by maker/taker behaviour, the fee schedule, and traders simply disagreeing with each other. So "flat means psychology" was never a valid inference.
2. **One draw of the world.** About 80% of the markets close in 2026, and many are vote-margin ladders from a single midterm. One national surprise produces b > 1 across thousands of contracts. Clustering by event doesn't fix that.
3. **Most of the universe is ladders and buckets** (approval-rating ranges, "at least X" margins, post counts), not belief markets. Rescaling to 100% is invalid for cumulative "at least X" ladders.
4. **Horizon was measured from close time, which can depend on the outcome.** Markets that close early when YES happens give a look-ahead.

## Code issues

| Issue | Verdict |
|---|---|
| Cents/dollars parsing could read a 1¢ quote as $1 | **Not present in our data.** All ~440,000 cached prices are dollar strings; none exceeds $1. |
| When the bid is 0, falling back to a possibly stale last trade (usually a taker paying the ask) inflates long-shot prices | Accepted: fix. |
| Mirror pairs (D and R contracts on the same race) entered twice | Accepted: keep one per pair. |
| `event_kind` computed after the volume filter | Accepted: compute it from the unfiltered event. |
| Different market sets at each horizon | Accepted: use a balanced panel for comparisons across horizons. |
| Lifetime-volume filter depends on how surprising the outcome was | Accepted: filter on volume before the price date where possible. |
| Report returns after fees | Accepted. |

## What changed

The fundamental question stays the same: *what do prices measure, honest beliefs or beliefs bent by people and plumbing?* The sub-questions change. The literature establishes the fact that political markets are timid, but not why. So the new first question asks whether **partisan identity** is the cause. That is a question about people, it is testable with these data, and both of its answers are informative. See the README.
- Q3 and Q4 are dropped (answered).
- Q2 (venue gaps) is folded into the partisan question.
- Two candidates from the review stay on the list:
  - **Coherence on Kalshi** (prices that break the rules of probability): documented on Polymarket by Saguillo et al. (2025), not on Kalshi.
  - **YES-label framing:** a Stanford Law analysis (2026) reports Kalshi traders overbetting YES; whether that is framing or the long-shot effect is unsettled.

## Sources

- Le (2026): https://arxiv.org/abs/2602.19520
- Bürgi, Deng & Whelan: https://www.ucd.ie/economics/t4media/WP2025_19.pdf and https://cepr.org/voxeu/columns/economics-kalshi-prediction-market
- Page & Clemen (2013): https://people.duke.edu/~clemen/bio/Published%20Papers/45.PredictionMarkets-Page&Clemen-EJ-2013.pdf
- Snowberg & Wolfers (2010): https://www.nber.org/papers/w15923
- Kalshi interest on positions: https://help.kalshi.com/faq/interest-apy-on-kalshi and https://kalshi.com/blog/article/interest-cash-open-positions
- Saguillo et al. (2025), Polymarket arbitrage: https://arxiv.org/abs/2508.03474
- Stanford Law (2026), adverse selection on Kalshi: https://law.stanford.edu/2026/04/21/adverse-selection-in-prediction-markets-evidence-from-kalshi/
- Tsang & Yang (2026): https://arxiv.org/abs/2603.03152
