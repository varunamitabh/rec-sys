"""Score the blind ratings. Usage: python src/score.py ratings.json"""
import json, sys

import numpy as np

from recommend import DATA

MIN_TITLES = 10


def per_title(ratings, key):
    """system -> {starting title: mean rating}, ignoring 'don't know'. Only titles every system was rated on count."""
    out = {}
    for start, by_system in key.items():
        got = ratings.get(start, {})
        means = {}
        for name, by_medium in by_system.items():
            vals = [got[p] for ps in by_medium.values() for p in ps if got.get(p) is not None]
            if vals:
                means[name] = float(np.mean(vals))
        if len(means) == len(by_system):
            for name, v in means.items():
                out.setdefault(name, {})[start] = v
    return out


def compare(scores, a, b, n=5000, seed=0):
    """Mean difference a - b with a 95% interval, resampling starting titles."""
    d = np.array([scores[a][t] - scores[b][t] for t in scores[a]])
    boot = np.random.default_rng(seed).choice(d, (n, len(d))).mean(1)
    return d.mean(), *np.percentile(boot, [2.5, 97.5])


def report(ratings, key):
    s = per_title(ratings, key)
    n = len(next(iter(s.values()), {}))
    lines = [f"Starting titles usable: {n}"]
    if not n:
        return "\n".join(lines + ["Nothing to score yet."])
    lines += [f"  {k:10} {np.mean(list(v.values())):.2f} out of 2" for k, v in sorted(s.items(), key=lambda kv: -np.mean(list(kv[1].values())))]
    if n < MIN_TITLES:
        return "\n".join(lines + [f"Rate at least {MIN_TITLES} titles before reading anything into this."])
    for rival in [k for k in s if k != "profile"]:
        d, lo, hi = compare(s, "profile", rival)
        verdict = "better" if lo > 0 else "worse" if hi < 0 else "no clear difference"
        lines.append(f"  profile vs {rival:10} {d:+.2f}  (95% range {lo:+.2f} to {hi:+.2f})  {verdict}")
    return "\n".join(lines)


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    print(report(json.load(open(sys.argv[1])), json.loads((DATA / "answer_key.json").read_text())))
