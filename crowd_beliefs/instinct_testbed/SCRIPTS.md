# Scripts index (crowd_beliefs testbed)

Run from this folder with `../../remaining_vote/instinct_testbed/.venv/bin/python <script>`. Raw caches go in `data/` (gitignored).

| Script | Question / step | Writes | Status |
|---|---|---|---|
| `fetch_markets.py` | All questions: lists every settled Kalshi Politics/Elections market | `data/markets.pkl` | data, current |
| `calibration.py` | Original Q1: calibration of all political markets by horizon | `data/candles/`, `results/calibration.png`, `results/calibration_by_bin.csv`, `results/slopes.csv` | **abandoned** (question already answered, see `REVIEW.md`); `partisan.py` imports its fetching and fitting functions, so keep it |
| `robustness.py` | Original Q1: the pre-registered decision rules and checks | `results/robustness.csv`, `results/decision.csv` | **abandoned**, results not reported |
| `run_chain.sh` | Original Q1: runs `robustness.py` after `calibration.py` finishes | `robustness.log` | **abandoned** |
| `partisan.py` | Q1 (redesigned and corrected): is partisanship what makes political crowds timid? | `results/partisan.png` (README figure), `results/partisan_*.csv` | **current** (anchor corrected 2026-12-27) |

| `q2_ladder.py` | Q2: do traders price House races as independent? Compares the national seat ladder's spread with the spread implied by independent district markets | printed (SD 14.2 vs 4.3, R ≈ 11) | **current** |
| `diffusion_sim.py` | Q3 step 0: simulated null; checks that the news-diffusion measurement returns zero on an up-to-date synthetic market and recovers a known delay | `results/diffusion_sim.csv` | **current** |

Question 3 is designed in `../README.md`; only its simulated-null check has run so far.
