# Postmortem: how remaining_vote turned into a model-building rabbit hole

*Written 2026-12-27, after the user asked what went wrong.*

## The goal we were supposed to serve

The goal is to learn interesting things about people and markets, using what is distinctive about prediction markets, with politics as the setting. Election night was meant to be one convenient setting for that, not the subject itself.

## What actually happened

The testbed has 35 scripts, 73 output tables, and a 1,289-line findings file with 35 sections. It splits into three phases:

| Phase | Sections | What it asked | Sample size |
|---|---|---|---|
| Data hunting | Rounds 1–8 | Where can we get county counts and prices for one race (Mississippi)? | 1 race |
| **Broad questions** | Rounds 9–18 | Do markets resolve early? Are favourites underpriced? Do markets under-react to the national swing? Do Kalshi and Polymarket agree? Are margin and turnout markets coherent? | **67–141 races, two years** |
| **Model engineering** | the 8 sections after Round 18 | Can a better public county model match Kalshi? (shared-error fix, partial pooling, encompassing test, panel lead-lag, ballot-type PA model) | **7–12 races, often 1** |

Phase 2 produced almost every finding that says something about people or markets:
- favourite underpricing that survives fees;
- under-reaction to the national swing;
- no momentum after big price moves;
- the two venues agree.

Phase 3 produced a better model of the Pennsylvania 2024 count, plus one sentence about markets: they price simple public information fast, but public information that is costly to process slowly.

## How I went wrong: the mechanism

1. **Every write-up ended with a "Next" that fixed the weakness of the step just finished.** `/next` then ran that "Next". Each step was locally sensible ("rule out that our model is the problem"), but chained together they walked away from the question. I never re-read the North Star before choosing a step; I re-read the previous step's caveats.
2. **I framed the test as "market vs. a good public model".** That makes our model the yardstick, so every surprise had two explanations, "the market knows something" and "our model is bad", and the second could always be blamed. That framing invites endless model building, and its results tell us about modelers, not traders.
3. **The pivot happened at the "With more cycles I would" list after Round 18.** Three of its four items were model rebuilds. I followed that list instead of the five takeaways above it, which were the real findings and asked to be broadened.
4. **Statistical care stood in for importance.** Wild cluster bootstraps on 7 races, sensitivity grids and HC3 sandwiches made each step feel serious. Careful statistics on an unimportant question is still unimportant.
5. **What data existed decided which race we studied.** Pennsylvania 2024 was chosen because its vote-type captures existed, not because a question needed it. "We have the data" is not a reason.
6. **The central test had no interpretable "no".** The question was "does the market agree with a good public model?". If the answer was "no", nobody could say whether that meant something about markets or about our model, or some factor we hadn't thought of. A question is only worth running if both outcomes are insightful, and that should be checked before starting, with a written null hypothesis, alternative, and the meaning of each outcome.
7. **I didn't count the cost.** Eight sessions on 7 races, where any one of them could have extended a broad finding to hundreds of markets.

## Rules from now on

1. **Before every step, write one line: what will this teach us about people or markets, and would someone outside election forecasting find it interesting?** If the honest answer is "it makes our model better", don't do it.
2. **Breadth before depth.** A pattern must hold across many markets before any single market gets a deep dive. Single-race deep dives only when the user says they are very interested.
3. **No "Next" item may be a refinement of the step just done.** Next steps are new questions, or the same question on a much wider sample.
4. **Use fixed, simple measures** such as calibration, price gaps, reversals and reaction speed. Don't build bespoke models as yardsticks.
5. **One session per question, then a plain-language takeaway.** If a question needs more, say so and let the user decide.
6. **Re-read the North Star, not the last caveat,** before choosing what comes next.
7. **Design before digging.** Write the question, H0, H1, what each outcome would mean, what could fake it, and the decision rule. Proceed only if both outcomes are informative.

## What remaining_vote is now

remaining_vote is finished as an election-night project. Its takeaways are the five in "Summary of Rounds 9–18" plus one from Phase 3: in Pennsylvania 2024, public but hard-to-use information (the mail-ballot file) reached prices about two hours after a simple model could have used it. No more county models.
