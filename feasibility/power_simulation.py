"""How often would the pass rule find that `profile` beats all three simple rivals? Behind the 30-title minimum (D-08).

Usage: python feasibility/power_simulation.py     (offline, 4 processes)

The test for each set of made-up ratings is score.judge(), the scorer's own (cases 2 to 4 of DESIGN §4). The minimum of
30 titles is not applied, so that smaller numbers can be compared.

The ratings are made up. One number comes from real answers: the 40% "Don't know", from the 108 of the first 273
(RESULTS R6). That is a count of one kind of answer, not a score: no score has been computed, and no real rating chose
any other number. It assumes:
- A rating is a normal number, rounded and clipped to 0, 1, 2 or 3. It is made of the title's difficulty (the same for
  all methods), a part for the method on that title, and noise on each pick.
- The guesses made for the old 0 to 2 scale were: 0.7 noise per rating, 0.3 method by title, 0.35 title difficulty, a
  rival's level 0.7. Difficulty and level are scaled by 1.5 for 0 to 3. The two noise guesses are tried both scaled by
  1.5 and unscaled.
- The three rivals are equally good. An "advantage" is how much higher `profile`'s rating is than a rival's on
  average, after rounding and clipping.
- Every method has six picks on every title. There are two sets of tables: all six rated, and each pick "Don't know"
  with a 40% chance, independently of its quality, method and medium.
- As in score.py, a method's score on a title is the mean of its known picks. Every simulated title is usable: where a
  method would have no known pick, its six are drawn again. The chatbot is left out: it has no part in the rule, and,
  being independent, neither does needing one of its picks to be known.
- Picks of different methods are independent. Real methods share some.

Not modelled: books and games have far higher shares of "Don't know" than films (R6: books 60%, games 57%, TV 25%,
films 13%), the share may differ between methods, and "Don't know" may be related to quality.
"""
import math, sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
import score  # noqa: E402

TITLES = (15, 25, 30, 35, 48)
GAPS = (0, 0.3, 0.45, 0.6, 0.75)
NOISE = {"scaled by 1.5": (1.05, 0.45), "unscaled": (0.7, 0.3)}  # per rating, method by title
TITLE_SD, RIVAL_LEVEL = 0.525, 1.05
PICKS = 6  # per method and title
UNKNOWN = (0, 0.4)  # the chance that a pick is "Don't know": none, and about the share so far (R6)
TRIALS, BATCH = 4000, 500  # made-up tests per cell, and how many are held in memory at once
SEED = 0


def expected_rating(level, sd):
    """The average of a normal(level, sd) rounded and clipped to 0 to 3: the chances of reaching 1, 2 and 3, added."""
    return sum(0.5 * math.erfc((k - 0.5 - level) / (sd * math.sqrt(2))) for k in (1, 2, 3))


def level_for(advantage, sd):
    """The level whose average rating is `advantage` above a rival's."""
    target = expected_rating(RIVAL_LEVEL, sd) + advantage
    lo, hi = RIVAL_LEVEL, RIVAL_LEVEL + 10
    for _ in range(60):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if expected_rating(mid, sd) < target else (lo, mid)
    return lo


def known_picks(rng, shape, unknown):
    """Which picks are not "Don't know", each with the chance `unknown`. The last axis is one method's picks on one
    title. Where none would be known they are drawn again, because such a title isn't usable. With `unknown` 0 no
    random number is drawn, so the figures without "Don't know" don't depend on this."""
    known = np.ones(shape, bool)
    none = np.full(shape[:-1], bool(unknown))
    while none.any():
        known[none] = rng.random((none.sum(), shape[-1])) >= unknown
        none = ~known.any(-1)
    return known


def title_scores(ratings, known):
    """As score.py does it: the mean of the known picks, all three media together."""
    return (ratings * known).sum(-1) / known.sum(-1)


def differences(rng, trials, titles, advantage, noise, method_sd, unknown):
    """(trials, 3, titles): `profile` minus each rival on each title, from made-up ratings."""
    level = level_for(advantage, math.sqrt(TITLE_SD ** 2 + method_sd ** 2 + noise ** 2))
    levels = np.array([level] + [RIVAL_LEVEL] * 3)[:, None, None]
    x = (levels + rng.normal(0, TITLE_SD, (trials, 1, titles, 1)) + rng.normal(0, method_sd, (trials, 4, titles, 1))
         + rng.normal(0, noise, (trials, 4, titles, PICKS)))
    ratings = np.clip(np.round(x), 0, 3)
    per_title = title_scores(ratings, known_picks(rng, ratings.shape, unknown))
    return per_title[:, :1] - per_title[:, 1:]


def rate(titles, advantage, noise_name, unknown, trials=TRIALS):
    """The share of made-up tests with this many titles in which the rule says theme matching works."""
    noise, method_sd = NOISE[noise_name]
    rng = np.random.default_rng([SEED, list(NOISE).index(noise_name), round(advantage * 100), titles])
    passed = 0
    for done in range(0, trials, BATCH):
        d = differences(rng, min(BATCH, trials - done), titles, advantage, noise, method_sd, unknown)
        passed += int((score.judge(d) == 2).sum())
    return passed / trials


def table(trials=TRIALS, run=map):
    cells = [(n, g, name, unknown, trials) for unknown in UNKNOWN for name in NOISE for n in TITLES for g in GAPS]
    got = dict(zip(cells, run(rate, *zip(*cells, strict=True)), strict=True))
    out = []
    for unknown, name in ((u, n) for u in UNKNOWN for n in NOISE):
        noise, method_sd = NOISE[name]
        rival = expected_rating(RIVAL_LEVEL, math.sqrt(TITLE_SD ** 2 + method_sd ** 2 + noise ** 2))
        out += ["", f"Noise {name}: {noise} per rating, {method_sd} method by title; a rival averages {rival:.2f}. "
                    f"{unknown:.0%} \"Don't know\". {trials} made-up tests per cell, seed {SEED}.", "",
                "| Usable titles | " + " | ".join(f"{g} better" if g else "No advantage" for g in GAPS) + " |",
                "|---" * (len(GAPS) + 1) + "|"]
        out += [f"| {n} | " + " | ".join(f"{got[n, g, name, unknown, trials]:.1%}" for g in GAPS) + " |"
                for n in TITLES]
    return "\n".join(out)


if __name__ == "__main__":
    with ProcessPoolExecutor(4) as pool:
        print(table(run=pool.map))
