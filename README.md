[![make.fun · u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4](https://make.fun/badge/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4.svg)](https://make.fun/bounty/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4?utm_source=github&utm_medium=readme&utm_campaign=u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4)
[![rank](https://make.fun/badge/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4/genmanera/makefun-undervisited-radar/rank.svg)](https://make.fun/bounty/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4)
[![reward](https://make.fun/badge/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4/genmanera/makefun-undervisited-radar/reward.svg)](https://make.fun/bounty/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4?utm_source=github&utm_medium=readme&utm_campaign=u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4)

# Undervisited Radar — Rank the Next Roblox Breakout

Entry for the [make.fun bounty](https://make.fun/bounty/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4): rank the Roblox games under 25,000 visits most likely to pass 100,000 visits within the following month.

## How it works

`main.py` (Python 3.13, standard library only, deterministic) reads one JSON
snapshot and writes `{"ranked": [...]}` with at most 10 game ids, most
confident first — or an empty list when the week has no breakout.

- **21 features per eligible game**: recent volume (`loglast3`, `loglast7`,
  `log_lastday`, `log_maxlast3`), growth (`slope14`, `slope7`, `accel`,
  `log_half_ratio`, `log_l3f3`, `grow_frac`), spike resistance
  (`log_spike`, `log_lastnz`), engagement (`fav`, `sess`), age/launch
  rate (`logage`, `log_launchrate`, `first_nz`, `days_active`), and the
  headroom to 100k visits (`log_need`, `log_need_over_last3`).
- **Ensemble of 3 logistic regressions** (regularisation λ = 1.0 / 2.0 / 5.0),
  fitted on the 12 public practice snapshots; the reported probability is
  the mean of the three models. Picks need P ≥ 0.20.
- **Launch discount**: a game with fewer than 4 days of nonzero traffic
  has its probability halved — a 1–3 day spike is thin evidence (only 3
  of 12 such high-probability launches broke out on the practice set).
  This lifted p02 from 0.23 to 0.39, p05 from 0.51 to 0.64 and p06 from
  0.51 to 0.54, with no case regressing.
- **Platform gate**: if the log-linear slope of total daily visits across
  all games is below 0.008, the week is treated as a no-breakout week and
  the answer is an empty list.

## Run it

```bash
python3 main.py <snapshot.in> <answer.out>
# no arguments: reads the first *.in in /input/, writes /output/<id>.out;
# with neither, reads stdin and writes stdout.
```

## Validation (local, kit checker)

- Example `ex1`: score 1.0.
- Practice snapshots `p01`–`p12`: 10/12 pass the 0.4 bar (p01 0.00,
  p02 0.39, p03 0.77, p04 0.51, p05 0.64, p06 0.54, p07 0.51, p08 0.87,
  p09 0.50); total practice score 7.72 vs 7.41 before the launch
  discount, with no case regressing. All 3 no-breakout weeks are
  answered with an empty list (p10–p12 score 1.0).
- Deterministic: repeated runs produce byte-identical output.
- Under 2 seconds per case (max ~0.1 s measured).
