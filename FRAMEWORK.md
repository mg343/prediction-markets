# How we think: the question checklist

Every step in this repo should answer these questions in plain language, in this order. They work for any empirical study of people, markets or politics. If a step can't answer them, it isn't ready to run, or it isn't ready to write up.

## Before a test

1. **What are we trying to learn, and why does anyone care?** One sentence a non-specialist would follow.
2. **Where did this question come from?** Which earlier result, puzzle or gap led here? (The arc must be visible: "we found X, which raised Y.")
3. **What already exists?** Has someone answered it? What is the gap?
4. **What is the concrete puzzle?** One real example with real numbers, like Mississippi's 65-vote lead priced at 92%.
5. **Why can prediction markets in particular answer it?** What about their form factor (real money, contracts that resolve, timestamped prices, known links between contracts) makes this testable here and not elsewhere?
6. **What exactly will we measure, on what, against what benchmark?** Name the quantity, the unit of observation, and what a rational or "no effect" world predicts numerically.
7. **What are H0 and H1, and what would each one teach us?** Both outcomes must be interesting. If one would be uninterpretable, redesign.
8. **What could fake the result?** List the confounds and the cheapest check for each.
9. **Does the method return "no effect" on a fake world where there is none?** Simulate before running on real data.
10. **What is the decision rule?** Written down and committed before looking at results.

## After a test

11. **What did we find?** In one or two plain sentences, with the key number.
12. **How sure are we?** What is the effective sample, and where is the evidence thin?
13. **Is it real?** Did an independent, contrarian review try to break it?
14. **Sharpen or stop?** Is there one specific, cheap sharpening that could change the conclusion, as ballot type did in Pennsylvania? If so, do it once. If not, accept the result and move on. Never refine for its own sake.
15. **What does it mean for the bigger story?** How does it change the answer to the project's main question, and what new question does it raise?
16. **Can someone else follow it?** Update [STORY.md](STORY.md) so a newcomer can read the whole arc in five minutes: why, how, what we found, what it means and what comes next.

## Red flags

- Building models or adding variants without a question that needs them.
- A result whose "no" would mean nothing.
- Numbers presented without saying why the test was the logical next step.
- A finding that is not yet in STORY.md.
