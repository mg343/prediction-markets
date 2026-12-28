# The story so far

*A running, plain-language account of what we asked, what we found, and why each step led to the next. It gets a new entry after each result. Details live in each project's README and FINDINGS.*

**The question running through everything:** when people bet real money on elections, does the price use all the public information available, and if not, what kind of information does it miss?

---

## 1. The puzzle that started it (remaining_vote)

Mississippi Senate 2026, the day after the election, as counting dragged on. Around midday, with 95.6% of votes counted, Colom led by **65 votes out of 925,000**, and about 40,000 votes were still uncounted. The news called it too close to call. The prediction market Kalshi had Colom at about **90%**. Colom won.

How could anyone be 90% sure about a 65-vote lead? Our guess: the uncounted votes aren't random. They come from known places and known kinds of ballots (mail, early, same-day), and a sharp trader can work out which way they'll break.

**Question:** is the market's confidence just fast arithmetic on public information, or does it know something the public count doesn't?

## 2. First test: the market against a public model

We built a model from public information only (each county's past voting and its count so far) and compared it with the market minute by minute across 7 close races.

**Result: the market was ahead.** When the two disagreed, the model caught up to the market as more votes came in: 40% of the gap closed within 15 minutes, 86% within two hours. The market almost never moved toward the model.

So the market wasn't copying public models. It was reading the count better than our model did, or it had information we didn't.

## 3. Sharpening: what was our model missing?

Our model ignored one public fact: **which kind of ballot is still uncounted.** Pennsylvania 2024 is the clearest case. Mail ballots, which leaned heavily to Harris, were counted first; Election Day votes, which leaned to Trump, came later. Halfway through the night, "50% counted" meant "mostly mail counted", so the count looked far better for Harris than the final result would.

We rebuilt the model using the state's public file of returned mail ballots.

**The sharpening reversed the result.** The ballot-aware model put Harris below a 5% chance at **10:12pm**. Polymarket got there around **midnight**, the NYT live model around **1am** and Kalshi at **1:20am**. With the right public information, a simple model led the markets by 1.5–3 hours.

*Honest caveats:* one race; the model was built after we knew the result; and early in the night (before 9:40pm) it was badly wrong while the market was right. Traders may reasonably have distrusted it. So this shows what public information *could* have done. It doesn't prove the market failed.

## 4. Widening out: what else do these markets get wrong?

Close races with minute-by-minute county data are rare, so these comparisons cover only a handful of races. To see what holds generally, we also took every Senate, governor and presidential-state market on Kalshi in 2024 and 2026, 143 races, and asked simple questions of all of them. Two patterns came back in both years, even though 2024 swung toward Republicans and 2026 toward Democrats:
- **Favourites won more often than their prices said.** At poll close, prices implied that favourites would lose 13 times in 141 races. They lost 5 times. Fees and the cost of tying up money explain the gap above 95¢, but not between 50¢ and 95¢.
- **News from other states got only halfway through.** Polls close in waves, so by the time a 9pm state starts counting, the early states have already shown which way the year is going. In 2026 every competitive late-closing market moved toward the Democrat before its own count, as it should, but only about 45% of the way the results would justify (42% in 2024, toward Republicans). Mississippi barely moved: Colom went from 14% to 16%.

**A third year, to see which pattern is real.** Two years can coincide, so we checked 2022 on a different venue (Polymarket) with a different crowd. Kalshi had no election markets then.
- **The halfway pattern held, more weakly.** At 5:55pm Eastern, Polymarket gave Fetterman a 40% chance in Pennsylvania's Senate race. By 8pm, when Pennsylvania's own polls closed, early returns elsewhere had shown that the expected Republican wave wasn't coming, and he was at 49%. He won. Across 12 competitive late-closing races, 11 moved the right way, but they covered only about a fifth of the distance the results justified.
- **The favourites pattern did not.** Favourites lost 4 races, exactly as many as prices implied. All four were Republicans in a year that broke toward Democrats.
- **A possible explanation, not yet tested.** Underpriced favourites may not be a fixed habit of these markets. It may be what under-reacting to the year's swing looks like when the favourites happen to sit on the winning side of it. When they sit on the losing side, as in 2022, the same under-reaction shows up as upsets instead.

So the pattern that survived a new year, venue and crowd is the half-learned national swing. 2022's markets were thin, though, so this is one more draw, not a proof.

**What election night showed, in plain terms:** markets beat the official call by hours, but they were slow to use information that isn't on the scoreboard, and they underpriced favourites. Two cautions:
- *Beating the call* means ahead of the AP call (a median of about 2 hours in liquid 2026 markets) and ahead of a county-level model. It does not mean ahead of the best public information: in Pennsylvania, a model that knew which ballots were left was faster.
- *Slow* and *underpriced* cover three observations that are not the same thing (and the 2022 check above suggests the third may be a side effect of the second): slow use of information that takes work to process (ballot type in Pennsylvania, late ballots in Mississippi); a national swing only half passed on to later states; and underpriced favourites. Each rests on two cases: two races, or two election years. The first two races were also studied after the result was known.

*For someone reading the price on election night:* a 70–90% favourite is a little safer than it looks, and a late-closing state's price has probably not caught up with what the early states are showing.

## 5. The pivot (crowd_beliefs): do political prices understate favourites all the time?

Election night lasts a few hours. Most people meet prediction markets months earlier, in headlines like "Democrats 63% to win the House" (Kalshi's price at noon on 4 November 2025). Published research says political markets' prices sit too close to 50/50, so favourites are understated. If that is true all the time, every such headline is off. Nobody has shown why it happens, so we tested explanations one at a time.

**Q1: is it partisanship (people betting with their hearts)?** We compared US general elections (Democrat vs Republican) with US primaries and foreign elections, where no two-party identity is at stake.
- First run: foreign elections looked off too, so partisanship seemed ruled out.
- **A second review caught a measurement bug** that made even a perfectly accurate simulated market look off.
- **Corrected:** primaries and foreign elections are **well calibrated**: their prices matched how often contracts actually won. Only US general elections are off. A week before the 2026 election, Democratic favourites won 12 points more often than their prices said, while Republican favourites fell 6 points short.

So the answer to the pivot question is **no: political prices are not too close to 50/50 in general.** The miss is confined to the one group whose races all ride the same national swing, and in 2026 it ran one way, toward the swing party. That looks less like prices squeezed toward 50¢ and more like **one national swing the market didn't fully price, spread across hundreds of races**, the same thing election night showed in miniature. Partisanship can't be told apart from the shared swing here, because only general elections have both. With about two election years, a crowd mistake also can't be told apart from an unlucky year.

**Q2: did traders treat each race as if it stood alone?** If they had, the swing would surprise them race by race. On 27 October 2026 Kalshi's House seat market gave Democrats a 91% chance of a majority (218+) and 12% of 254 or more. Treating the 334 district markets as independent gives a seat count with a spread of about 4 seats; the seat market's spread was about 14. **Traders knew races move together.** Democrats won 258, beyond about the 90th percentile of the market's own range. That is a 1-in-10 outcome: consistent with a crowd that underestimated the swing, and also with a sensible crowd having a bad year. One outcome can't tell them apart.

**Where that leaves us:** every test that scores prices against outcomes hits the same wall. There have been only about two national election draws, so wins and losses alone can't tell whether the crowd under-prices national swings or was unlucky. What we can do instead is watch how prices move when national news arrives, on dated days, many times. Election night already showed one case: news from early states got about halfway into later markets.

## 6. Testing the months before an election, and why it couldn't be answered

**Why:** election night showed, in three separate years, that late markets absorb only part of the swing that earlier states reveal. The natural next question is whether the same thing happens in the months before. When national news arrives, does it reach all the linked markets at once?

**How:** take each dated election night between 2025 and 2026 (special House elections, the 2025 governor races, Wisconsin's Supreme Court races). See how much the big House- and Senate-control markets jump that night, then whether the 68 statewide Senate and governor markets keep drifting the same way over the next week. We tested the method on fake markets first; it caught a trap, which we fixed.

**What happened:** the big markets mostly didn't move. On most of these nights the result came in about where the markets expected (Kalshi's own special-election markets had them priced close), so there was no news to pass on. Only one night was real news: 4 November 2025, when Democrats won New Jersey and Virginia and House control jumped from 63.5¢ to 71.5¢. One night can't establish a pattern. The test is inconclusive by the rule we set in advance.

**What it means for the big question:** off-cycle elections in 2025–26 were not surprises, so they can't tell us how prices absorb surprises. The one finding that has held up across three years and two venues is still the election-night one: when early states reveal the national swing, markets for later states move the right way, but only part of the way.

## 7. Putting the two solid results together: one habit or two?

**Why:** two results are statistically solid. On election night, late states absorb only about a third of the national swing that early states reveal. That holds in each of 2022, 2024 and 2026 (pooled share 0.32, interval 0.21–0.50; full absorption rejected at p < 0.05 every year). Before election day, only US general elections are mispriced. If both are the same habit, the pre-election mispricing should be nothing but one national swing the market missed.

**How:** fit general-election prices against outcomes, allowing each election year its own swing. If prices were right apart from that swing, the remaining measure b would come out at 1. We checked on fake data built exactly that way, and it came out at 1.02.

**What we found: two habits, not one.** Even after allowing for the swing, b is about 2 (interval 1.55–3.22). A week before the 2026 election, Democratic favourites priced around 87% won 99%. But Republican favourites priced around 86% also won 80%, far more than a Democratic wave big enough to explain the first number would allow. So on top of the missed swing, safe seats on *both* sides were safer than their prices said.

**What it means:** in general elections, prices do two things wrong:
1. They miss part of the shared national swing, the same thing election night shows.
2. They also price favourites too close to 50/50.

Primaries and foreign races do neither. Why general elections alone? We can't yet separate partisanship from the shared swing, because both exist only there.

## 8. The answer

**The question:** when people bet real money on elections, does the price use all the public information available, and if not, what kind of information does it miss?

**The answer: it uses visible, local information fast. It under-uses information that is shared across many races.**

| What we found | How sure | Where |
|---|---|---|
| Markets read the count faster than a public county model. The model caught up to the market (39% of the gap in 15 minutes, 86% in 2 hours), not the reverse. | p ≈ 0.02, 7 races | §2 |
| Markets knew nothing extra about the final margin. Their edge was knowing who wins sooner, not secret numbers. | not significant (p = 0.14) | §2 |
| On election night, late states moved toward the swing shown by earlier states, but only about a third of the way. | 48 races right vs 8 wrong; full absorption rejected in each of 2022, 2024, 2026 (p < 0.05) | §4 |
| Before election day, only US general elections were mispriced. Primaries and foreign races were accurate. | difference +0.82 (interval +0.55 to +1.18) | §5 |
| That general-election mispricing is two things: the missed national swing, plus favourites of both parties priced too close to 50/50. | interval 1.55–3.22, clear of 1 | §7 |

**In plain terms:**
- **Where they're good:** the Mississippi market's 90% on a 65-vote lead wasn't inside knowledge. It was traders reading public numbers faster than the trackers did.
- **Where they fall short:** the same crowds are slow with the one piece of information every race shares, how the country as a whole is voting. Before the election they treat that shared risk as bigger and vaguer than it turns out to be, so safe seats look less safe. When the swing shows up in early results, they move only part of the way.
- **What's left open:** why only races that share a national swing get squeezed toward 50/50. Partisanship and the shared swing can't be pulled apart with two election years, because both exist only in general elections.
- **What couldn't be answered:** whether national news seeps slowly into state markets in the months before an election (§6). The 2025–26 off-cycle elections held almost no surprises.

**For someone reading a price:**
- On election night, a market moving early on a close race is usually reading public numbers well; it isn't a leak.
- In a general election, a safe-looking seat is probably safer than its price, and a late-closing state probably hasn't caught up with what the early states already showed.
---

*Process notes:*
- Every question gets a written hypothesis and decision rule before any data is examined.
- Every result goes through an independent contrarian review. Two of them have caught real errors, including the Q1 measurement bug.
- Write-ups: [`remaining_vote/report/report.pdf`](remaining_vote/report/report.pdf), [`crowd_beliefs/README.md`](crowd_beliefs/README.md).
