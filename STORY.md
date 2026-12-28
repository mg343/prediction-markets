# The story so far

*A running, plain-language account of what we asked, what we found, and why each step led to the next. It gets a new entry after each result. Details live in each project's README and FINDINGS.*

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

## 4. Stepping back: why would markets be slow here?

Across all the races, one pattern kept showing up. Markets are **quick on what's on the scoreboard** (the visible count) and **slow on what isn't** (the structure behind it):
- They under-weighted which ballots were left (Pennsylvania), and how many late ballots would be added and how they'd lean (Mississippi: the market priced about a fifth of the late shift).
- **Favourites were underpriced**: they won more often than their prices said, in both 2024 and 2026.
- Markets moved only **about 40–45% of the way toward the year's national swing** before their own state's count began.

**Conclusion of remaining_vote: election-night markets are fast but *timid*.** They react quickly, but they hold prices too close to 50/50 when the information is structural.

## 5. The pivot (crowd_beliefs): is timidity a general trait of crowds?

Election night is a few hours. Is the same timidity there in the months *before* an election? Published research says political prediction markets are timid in general. Nobody has shown why. We tested explanations one at a time.

**Q1: is it partisanship (people betting with their hearts)?** We compared US general elections (Democrat vs Republican) with US primaries and foreign elections, where no two-party identity is at stake.
- First run: foreign elections looked timid too, so partisanship seemed ruled out.
- **A second review caught a measurement bug** that made even a perfectly calibrated simulated market look timid.
- **Corrected:** primaries and foreign elections are **well calibrated**. Only US general elections are timid, and their 2026 miss lined up with that year's national swing toward Democrats.

**Q2: do traders fail to see that races are linked?** No. The market for "how many House seats will Democrats win?" was about 3 times wider than it would be if races were independent. Traders knew races move together.

**Where that leaves us:** the crowd sees that races share a national swing. What it underestimates is **how big that swing will be**. That's the same thing election night showed.

## 6. Where we're going

**The thread:** prediction-market crowds are fast and sophisticated about visible, local information, and timid about big shared information (the national swing, ballot structure).

**Next question, made precise:** does national news reach every linked market at once? On 4 November 2025, Democrats won the NJ and Virginia governor races. Kalshi's House-control market jumped from 63.5¢ to 71.5¢ that night, but the 13 statewide 2026 Senate and governor markets barely moved, and about 60% of their eventual move came over the *next three days*. If that pattern holds across 20–30 dated events, the crowd prices news where attention is (the big headline market) and lets it seep slowly into the thin linked markets. That would be limited attention, shown with real money. The measure is how much of each move arrives after the news window (a fully up-to-date market says zero). The design is written and pre-registered in [`crowd_beliefs/README.md`](crowd_beliefs/README.md). Before touching real data, we tested the method on fake markets that are up to date by construction, and it caught a trap. Thin markets don't trade every hour, so the quick approach of carrying the last price forward "found" that 60% of the news arrived late in a fake market where none did. The clean approach, which uses only hours with a real trade, comes out at zero when it should and finds a real delay when one is planted. The 4 November puzzle still holds under the clean approach, so it is worth testing properly.

---

*Process notes:*
- Every question gets a written hypothesis and decision rule before any data is examined.
- Every result goes through an independent contrarian review. Two of them have caught real errors, including the Q1 measurement bug.
- Write-ups: [`remaining_vote/report/report.pdf`](remaining_vote/report/report.pdf), [`crowd_beliefs/README.md`](crowd_beliefs/README.md).
