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
- Practice snapshots `p01`–`p12`: 9/12 pass the 0.4 bar, and all 3
  no-breakout weeks are answered with an empty list (leave-one-case-out CV).
- Deterministic: repeated runs produce byte-identical output.
- Under 2 seconds per case.
