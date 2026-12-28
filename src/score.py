"""Score the blind ratings by the pass rule in DESIGN §4. Usage: python src/score.py ratings.json

The ratings file is only read. The first verdict is saved in data/verdict.json and is final (D-13): later runs show it
and never replace it.
"""
import datetime, hashlib, json, os, sys, tempfile
from pathlib import Path

import numpy as np

from recommend import DATA

# The pass rule (D-08, D-09), fixed before any score was seen: changing any of this changes the rule (I3).
RIVALS = ("text", "genre", "embedding")  # profile must beat all three
METHODS = ("profile", *RIVALS, "chatbot")  # the chatbot is shown for information only
LEFT_OUT = ("tv:Game of Thrones", "game:Stardew Valley")  # some of their picks had been shown
MINIMUM = 30
RESAMPLES, SEED = 5000, 0
PERCENTILES = (2.5, 97.5)  # the two ends of the 95% interval
ROUNDING = 1e-9  # an end this close to zero is zero: a real one is thousands of times further out
AGAIN = "OK"  # an old file's 1: the new page asks again, so it is not an answer (D-14)
SHAPE = {"date": str, "ratings_sha256": str, "usable": int, "case": int, "verdict": str}  # of data/verdict.json


def interval(d):
    """(mean, low, high) for each row of d (..., titles): the 95% interval from resampling the titles."""
    d = np.asarray(d, float)
    n = d.shape[-1]
    counts = np.random.default_rng(SEED).multinomial(n, np.full(n, 1 / n), RESAMPLES)  # times each title is drawn
    means = (d.reshape(-1, n) @ counts.T / n).reshape(*d.shape[:-1], RESAMPLES)
    return d.mean(-1), *np.percentile(means, PERCENTILES, axis=-1)


def side(d):
    """For each row of d: 1 if its interval is entirely above zero, -1 if entirely below, else 0."""
    _, lo, hi = interval(d)
    return (lo > ROUNDING).astype(int) - (hi < -ROUNDING)


def judge(d):
    """Cases 2 to 4 of the pass rule, the first that applies, for 30 or more usable titles.
    d is (..., 3, titles): `profile` minus each of RIVALS on each title."""
    s = side(d)
    return np.where((s > 0).all(-1), 2, np.where((s < 0).any(-1), 3, 4))


def read_ratings(raw, known):
    """(start -> {pick: 0 to 3, None for "Don't know", or AGAIN}, the titles rated before the text model or None if
    not recorded, whether the file is in the old format). Anything else stops, naming the value."""
    data = json.loads(raw)
    if not isinstance(data, dict):
        sys.exit(f"not a ratings file: {data!r}")
    old, before = "version" not in data, None  # the version field decides the scale, never the values
    if old:
        ratings = data
    elif type(data["version"]) is int and data["version"] == 2:
        for k in data:  # a misspelt field must not pass for a missing one
            if k not in ("version", "ratings", "rated_before_text_model"):
                sys.exit(f"unknown field in the ratings file: {k!r}")
        ratings = data.get("ratings")
        if "rated_before_text_model" in data:
            before = data["rated_before_text_model"]
            if not isinstance(before, list):
                sys.exit(f"rated_before_text_model is not a list: {before!r}")
            for i in before:
                if not (isinstance(i, str) and i in known):
                    sys.exit(f"unknown title id in rated_before_text_model: {i!r}")
    else:
        sys.exit(f"unknown ratings format: version {data['version']!r}")
    if not isinstance(ratings, dict):
        sys.exit(f"ratings must be an object: {ratings!r}")
    top, out = 2 if old else 3, {}
    for start, got in ratings.items():
        if start not in known:
            sys.exit(f"unknown title id: {start!r}")
        if not isinstance(got, dict):
            sys.exit(f"{start}: not an object of ratings: {got!r}")
        out[start] = {}
        for pick, v in got.items():
            if pick not in known:
                sys.exit(f"unknown title id: {pick!r}")
            if v is not None and (type(v) is not int or not 0 <= v <= top):  # type(), because True is an int
                sys.exit(f"{start} / {pick}: {v!r} is not a rating; this file's scale is 0 to {top}, or null")
            out[start][pick] = {1: AGAIN, 2: 3}.get(v, v) if old else v
    return out, before, old


def judged(by_medium, got):
    """One method's ratings for one starting title, without "Don't know"."""
    return [got[p] for ps in by_medium.values() for p in ps if got[p] is not None]


def by_state(key, ratings):
    """The starting titles of each state, in id order so that no result depends on the order in a file; the number of
    ratings whose pick is not on the page; and the number of old "OK" answers on picks that are, those the verdict
    still needs ("asked") apart from those on left-out titles ("spare")."""
    state = {s: [] for s in ("usable", "half", "unusable", "unstarted", "left")}
    on_page, oks = {}, {"asked": 0, "spare": 0}
    for start in sorted(key):
        by = key[start]
        if set(by) != set(METHODS):  # I5: a method that is missing must not quietly drop out of the test
            sys.exit(f"data/answer_key.json: {start} has picks by {sorted(by)}, not by all of {', '.join(METHODS)}")
        on_page[start] = {p for by_medium in by.values() for ps in by_medium.values() for p in ps}
        got = ratings.get(start, {})
        answered = {p for p in on_page[start] if got.get(p, AGAIN) != AGAIN}
        oks["spare" if start in LEFT_OUT else "asked"] += sum(got.get(p) == AGAIN for p in on_page[start])
        if start in LEFT_OUT:
            kind = "left"
        elif answered != on_page[start]:
            kind = "half" if answered else "unstarted"
        else:
            kind = "usable" if all(judged(by[m], got) for m in METHODS) else "unusable"
        state[kind].append(start)
    ignored = sum(p not in on_page.get(start, ()) for start, got in ratings.items() for p in got)
    return state, ignored, oks


def the_verdict(d):
    """(case, the line that says it) for d (3, titles), as in judge()."""
    case, sides = int(judge(d)), side(d)
    beaten = [r for r, s in zip(RIVALS, sides, strict=True) if s > 0]
    if case == 2:
        return case, (f"Theme matching works: profile beats {', '.join(RIVALS)}, each with its 95% interval entirely "
                      "above zero. Go on to Phase 1.")
    if case == 3:
        worse = ", ".join(r for r, s in zip(RIVALS, sides, strict=True) if s < 0)
        return case, (f"Theme matching does not work as built: profile is worse than {worse}, with the 95% interval "
                      "entirely below zero. Stop and find out why; don't build an app on it.")
    return case, (f"Inconclusive. profile beat: {', '.join(beaten) or 'none of them'}. It did not beat: "
                  f"{', '.join(r for r in RIVALS if r not in beaten)}.")


def row(name, d, form):
    mean, lo, hi = interval(d)
    return f"  {name:10} {mean:{form}}  ({lo:{form}} to {hi:{form}})"


def where(d):
    return {1: "above zero", -1: "below zero", 0: "not clear of zero"}[int(side(d))]


def numbers(key, ratings, before, state, scores, tag):
    """Everything about quality. Only for 30 or more usable titles."""
    usable, finished = state["usable"], state["usable"] + state["unusable"]
    n = len(usable)
    out = ["", f"Mean rating, 0 to 3, on {n} titles (95% interval){tag}:"]
    out += [row(m, scores[m], ".2f") + ("  information only" if m == "chatbot" else "") for m in METHODS]
    out += ["", f"profile minus each rival, on {n} titles (95% interval){tag}:"]
    for m in METHODS[1:]:
        d = scores["profile"] - scores[m]
        out.append(f"{row(m, d, '+.2f')}  {where(d)}" + ("  information only, no pass mark" if m == "chatbot" else ""))
    out += ["", f"\"Don't know\", share of the picks on the {len(finished)} finished titles{tag}:"]
    for m in METHODS:
        answers = [ratings[t][p] for t in finished for ps in key[t][m].values() for p in ps]
        out.append(f"  {m:10} {answers.count(None) / len(answers):3.0%}"
                   + ("  information only" if m == "chatbot" else ""))
    lead = f"profile minus embedding without the titles rated before the text model was added{tag}: "
    if before is None:
        return out + ["", lead + "none recorded in this file."]
    later = np.array([t not in before for t in usable])
    if later.sum() < MINIMUM:
        return out + ["", lead + f"{later.sum()} usable titles left, under {MINIMUM}, so no number."]
    d = (scores["profile"] - scores["embedding"])[later]
    mean, lo, hi = interval(d)
    return out + ["", lead + f"{mean:+.2f}  ({lo:+.2f} to {hi:+.2f})  {where(d)}, on {later.sum()} titles."]


def read_verdict(path):
    """The first verdict, or None if there is none. Anything else found there stops the run."""
    try:
        raw = path.read_bytes()
    except OSError as e:  # there, but shut or a link to nothing: taken for missing, the first verdict would go unsaid
        if isinstance(e, FileNotFoundError) and not path.is_symlink():
            return None
        sys.exit(f"{path} cannot be read ({e.strerror}), so nothing is scored. It stands for the first verdict and is "
                 "never replaced.")
    try:
        v = json.loads(raw)
    except ValueError:
        v = None
    if not (isinstance(v, dict) and {k: type(x) for k, x in v.items()} == SHAPE and v["case"] in (2, 3, 4)):
        sys.exit(f"{path} is damaged or half-written, so nothing is scored. It stands for the first verdict and is "
                 "never replaced: look at it, and at its history in git.")
    return v


def create(path, record):
    """Save the verdict only if there is none; False if there is one. It appears whole or not at all, because it is
    written elsewhere first and then linked into place, and a link never replaces a file."""
    fd, tmp = tempfile.mkstemp(dir=path.parent, suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(record, f, indent=1)
            f.flush()
            os.fsync(f.fileno())
        os.link(tmp, path)
        return True
    except FileExistsError:
        return False
    finally:
        os.unlink(tmp)


def main(args, data=DATA):
    """What to print for one ratings file, with the answer key, catalogue and verdict in `data`."""
    if len(args) != 1:
        sys.exit(__doc__)
    raw = Path(args[0]).read_bytes()
    known = {r["id"] for r in json.loads((data / "catalogue.json").read_text())}
    ratings, before, old = read_ratings(raw, known)
    key = json.loads((data / "answer_key.json").read_text())
    path = data / "verdict.json"
    first = read_verdict(path)  # a damaged file stops the run here, before any number
    state, ignored, oks = by_state(key, ratings)
    n, saved = len(state["usable"]), False
    if n >= MINIMUM:
        scores = {m: np.array([np.mean(judged(key[t][m], ratings[t])) for t in state["usable"]]) for m in METHODS}
        if first is None:
            case, line = the_verdict(np.array([scores["profile"] - scores[r] for r in RIVALS]))
            record = {"date": datetime.date.today().isoformat(), "ratings_sha256": hashlib.sha256(raw).hexdigest(),
                      "usable": n, "case": case, "verdict": line}
            saved = create(path, record)
            first = record if saved else read_verdict(path)  # another run may have saved one just now

    out = []
    if first:
        head = "VERDICT, saved and final" if saved else "FIRST VERDICT, final"
        out += [f"{head} ({first['date']}, {first['usable']} usable starting titles):", f"  {first['verdict']}"]
        if not saved:
            out.append("Everything below is from this run and is not the verdict.")
    if n < MINIMUM:
        out.append(f"No scores: under {MINIMUM} usable starting titles.")
    left = f": {', '.join(state['left'])}" if state["left"] else ""
    out += [f"Usable starting titles: {n} ({MINIMUM} needed for a verdict)",
            f"Half-done (not every pick answered): {len(state['half'])}",
            f"Unusable (every pick answered, but a method has only \"Don't know\"): {len(state['unusable'])}",
            f"Not started: {len(state['unstarted'])}",
            f"Left out (D-09): {len(state['left'])}{left}",
            f"Ratings ignored, their pick is no longer on the page: {ignored}"]
    if old:
        out += [f"\"OK\" answers in this old-format file, not counted (asked again): {oks['asked']}",
                f"\"OK\" answers on left-out titles, not counted and not needed for the verdict: {oks['spare']}"]
    if n >= MINIMUM:
        out += numbers(key, ratings, before, state, scores, "" if saved else ", NOT THE VERDICT")
    return "\n".join(out)


if __name__ == "__main__":
    print(main(sys.argv[1:]))
