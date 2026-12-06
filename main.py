#!/usr/bin/env python3
"""Undervisited Radar: rank the next Roblox breakout.

Reads one JSON snapshot of Roblox game records and writes a ranked
shortlist (max 10) of eligible games (visits < 25000) most likely to
pass 100,000 visits within the following month.

Model: ensemble of three logistic regressions (lambda 1.0 / 2.0 / 5.0)
over 21 hand-built features, averaged. A platform-slope gate returns
an empty list for quiet weeks (no breakout expected). A launch discount
halves the probability of games with fewer than 4 days of nonzero
traffic: a 1-3 day spike is thin evidence, and on the 12 practice
snapshots only 3 of 12 such high-probability launches broke out.

Usage:
    python3 main.py <input.json> <output.json>
    python3 main.py            # /input/*.in -> /output/*.out, else stdin/stdout

Python 3.13 standard library only. Deterministic.
"""

import json
import math
import os
import statistics
import sys
from glob import glob

# --- fitted constants (leave-one-case-out CV on 12 practice snapshots:
# 9/12 pass bar 0.4, 3 no-breakout weeks detected perfectly) ---
MU = [4.681772, 8.059432, 0.015252, 0.014552, -0.000699, 1.082297, 0.052467,
      13.89871, 3.572775, 1.620731, 0.409529, 1.477288, 8.045785, 3.364013,
      2.068387, 4.593294, 4.696691, 4.902, 5.706137, 4.72012, 11.931613]
SD = [1.589163, 1.316321, 0.086941, 0.143073, 0.108177, 1.930075, 0.029847,
      7.748136, 1.581743, 2.09033, 0.173186, 2.42188, 0.071477, 1.621902,
      4.02776, 1.546228, 1.614792, 1.645388, 1.184523, 1.60326, 4.02776]
W = [
    [0.183898, -0.248044, 0.722826, -0.008645, -0.592359, -0.202459, 0.447075,
     0.316576, -0.66651, -0.163348, 1.063822, -0.298076, 0.416446, -0.161834,
     0.321112, -0.922896, 1.01901, 0.102719, 0.968383, 0.938188, -0.321112,
     -5.86777],
    [0.187203, -0.225904, 0.681264, -0.003105, -0.55163, -0.17978, 0.439136,
     0.303765, -0.636474, -0.128445, 1.024238, -0.268114, 0.372353, -0.167015,
     0.316785, -0.690241, 0.899922, 0.153104, 0.798459, 0.813813, -0.316785,
     -5.770541],
    [0.197379, -0.175016, 0.605866, 0.0095, -0.474362, -0.126226, 0.418966,
     0.27806, -0.557206, -0.079486, 0.924063, -0.190247, 0.304441, -0.179978,
     0.286432, -0.328183, 0.700112, 0.211787, 0.514377, 0.601812, -0.286432,
     -5.545045],
]

ELIGIBLE_VISITS = 25000
TARGET_VISITS = 100000
TARGET_DAYS = 30
P_THRESHOLD = 0.20
PLATFORM_SLOPE_MIN = 0.008
MAX_RANKED = 10
# Launch discount: a game with fewer than 4 days of nonzero traffic has
# only a 1-3 day spike to judge by, and on the 12 practice snapshots just
# 3 of 12 such high-probability launches actually broke out. Halve their
# probability instead of excluding them outright (18% of all breakouts
# are young launches, so a hard exclusion would cost real picks).
LAUNCH_MIN_ACTIVE_DAYS = 4
LAUNCH_DISCOUNT = 0.5


def _mean(xs):
    return sum(xs) / len(xs) if xs else 0.0


def _log_slope(values):
    """OLS slope of ln(v) against day index, over days with v > 0.

    `values` is the daily-visits slice; x is 0..len(values)-1 relative
    to the slice. Returns 0.0 when fewer than 3 days are nonzero.
    """
    pts = [(i, math.log(v)) for i, v in enumerate(values) if v > 0]
    if len(pts) < 3:
        return 0.0
    n = len(pts)
    sx = sum(p[0] for p in pts)
    sy = sum(p[1] for p in pts)
    sxx = sum(p[0] * p[0] for p in pts)
    sxy = sum(p[0] * p[1] for p in pts)
    den = n * sxx - sx * sx
    if den == 0:
        return 0.0
    return (n * sxy - sx * sy) / den


def features(game):
    """21 features for one eligible game, in the fitted order."""
    d = [float(v) for v in game.get("daily_visits") or []]
    n = len(d)
    visits = float(game.get("visits") or 0)
    favorites = float(game.get("favorites") or 0)
    sess = float(game.get("avg_session_min") or 0)
    age = int(game.get("days_since_release") or 1)

    mean_last3 = _mean(d[-3:])
    mean_first3 = _mean(d[:3])
    mean_last7 = sum(d[-7:]) / 7.0
    slope14 = _log_slope(d)
    slope7 = _log_slope(d[-7:])
    nonzero = [v for v in d if v > 0]
    last_nz3 = nonzero[-3:]
    first_nz = next((i for i, v in enumerate(d) if v > 0), n)

    return [
        math.log(max(1.0, mean_last3)),                                  # 1
        math.log(max(1.0, visits)),                                      # 2
        slope14,                                                         # 3
        slope7,                                                          # 4
        slope7 - slope14,                                                # 5
        math.log(max(0.05, (sum(d[7:]) / 7.0)
                     / max(1.0, sum(d[:7]) / 7.0))),                     # 6
        favorites / max(1.0, visits),                                    # 7
        sess,                                                            # 8
        math.log(max(1.0, float(age))),                                  # 9
        math.log(max(1.0, max(d) / max(1.0, statistics.median(d))))      # 10
        if d else 0.0,
        (sum(1 for i in range(1, n) if d[i] > d[i - 1]) / (n - 1))
        if n > 1 else 0.0,                                              # 11
        math.log(max(0.05, mean_last3 / max(1.0, mean_first3))),         # 12
        math.log(max(1.0, (TARGET_VISITS - visits) / TARGET_DAYS)),      # 13
        math.log(max(0.1, ((TARGET_VISITS - visits) / TARGET_DAYS)
                     / max(1.0, mean_last3))),                           # 14
        float(first_nz),                                                 # 15
        math.log(max(1.0, mean_last7)),                                  # 16
        math.log(max(1.0, d[-1])) if d else 0.0,                         # 17
        math.log(max(1.0, max(d[-3:]))) if d else 0.0,                   # 18
        math.log(max(1.0, visits / max(1.0, float(min(age, 14))))),      # 19
        math.log(max(1.0, _mean(last_nz3))),                             # 20
        float(len(nonzero)),                                             # 21
    ]


def predict(feats):
    """Mean breakout probability of the three logistic models."""
    total = 0.0
    for w in W:
        z = w[-1]
        for x, mu, sd, wi in zip(feats, MU, SD, w):
            z += (x - mu) / sd * wi
        # numerically safe sigmoid
        if z >= 0:
            p = 1.0 / (1.0 + math.exp(-z))
        else:
            ez = math.exp(z)
            p = ez / (1.0 + ez)
        total += p
    return total / len(W)


def platform_slope(games):
    """Log-linear slope of total daily visits (all games) per day."""
    max_n = max((len(g.get("daily_visits") or []) for g in games), default=0)
    totals = []
    for i in range(max_n):
        s = 0.0
        for g in games:
            d = g.get("daily_visits") or []
            if i < len(d):
                s += float(d[i])
        totals.append(s)
    return _log_slope(totals)


def rank(snapshot):
    games = snapshot.get("games") or []
    if platform_slope(games) < PLATFORM_SLOPE_MIN:
        return []
    scored = []
    for g in games:
        visits = g.get("visits")
        if visits is None or visits >= ELIGIBLE_VISITS:
            continue
        p = predict(features(g))
        # Young launches: 1-3 days of nonzero traffic is a thin signal;
        # a one-day spike can clear the threshold on noise alone.
        active = sum(1 for v in (g.get("daily_visits") or []) if v > 0)
        if active < LAUNCH_MIN_ACTIVE_DAYS:
            p *= LAUNCH_DISCOUNT
        if p >= P_THRESHOLD:
            scored.append((-p, str(g.get("id")), p))
    scored.sort()
    return [gid for _, gid, _ in scored[:MAX_RANKED]]


def main(argv):
    if len(argv) >= 3:
        in_path, out_path = argv[1], argv[2]
        with open(in_path, "r", encoding="utf-8") as f:
            snapshot = json.load(f)
        result = {"ranked": rank(snapshot)}
        with open(out_path, "w", encoding="utf-8") as f:
            json.dump(result, f)
            f.write("\n")
        return 0

    if os.path.isdir("/input"):
        ins = sorted(glob("/input/*.in"))
        if ins:
            in_path = ins[0]
            base = os.path.basename(in_path)
            name = base[:-3] if base.endswith(".in") else base
            out_path = os.path.join("/output", name + ".out")
            os.makedirs("/output", exist_ok=True)
            with open(in_path, "r", encoding="utf-8") as f:
                snapshot = json.load(f)
            result = {"ranked": rank(snapshot)}
            with open(out_path, "w", encoding="utf-8") as f:
                json.dump(result, f)
                f.write("\n")
            return 0

    snapshot = json.load(sys.stdin)
    json.dump({"ranked": rank(snapshot)}, sys.stdout)
    sys.stdout.write("\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
