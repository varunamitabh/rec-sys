"""The scorer (PLAN 1.2): the pass rule of DESIGN §4. Made-up titles; real method names and sizes; offline.

Every run gets its own data folder under tmp_path, so nothing here can write to the real data/."""
import datetime, hashlib, json, shutil, subprocess, sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
import score  # noqa: E402

METHODS = ("profile", "text", "genre", "embedding", "chatbot")
LEFT_OUT = ("game:Stardew Valley", "tv:Game of Thrones")  # D-09
GONE = ["book:Vanished 1", "book:Vanished 2"]  # in the catalogue, on no page
WORKS = ("Theme matching works: profile beats text, genre, embedding, each with its 95% interval entirely above zero. "
         "Go on to Phase 1.")


def titles(n, first=0):
    return [f"movie:Start {i:02d}" for i in range(first, first + n)]


def picks(start, method):
    """Two made-up picks in each of the three other media, as on the page."""
    return {m: [f"{m}:{start} {method} {j}" for j in (1, 2)] for m in ("tv", "book", "game")}


def make_key(starts):
    return {s: {m: picks(s, m) for m in METHODS} for s in starts}


def six(key, start, method):
    return [p for ps in key[start][method].values() for p in ps]


def rate(key, **values):
    """start -> {pick: rating}. A method's value is one rating for all six picks, a list of six, or a function of
    the start that gives either."""
    out = {}
    for start in key:
        for method, v in values.items():
            v = v(start) if callable(v) else v
            out.setdefault(start, {}).update(zip(six(key, start, method), v if isinstance(v, list) else [v] * 6,
                                                 strict=True))
    return out


def everyone(key, profile=2, text=1, genre=1, embedding=1, chatbot=3):
    return rate(key, profile=profile, text=text, genre=genre, embedding=embedding, chatbot=chatbot)


def new(ratings, **more):
    return {"version": 2, "ratings": ratings, **more}


def folder(path, key):
    """A data folder as the scorer reads it."""
    path.mkdir(exist_ok=True)
    ids = list(key) + [p for s in key for m in key[s] for ps in key[s][m].values() for p in ps] + GONE
    (path / "catalogue.json").write_text(json.dumps([{"id": i} for i in dict.fromkeys(ids)]))
    (path / "answer_key.json").write_text(json.dumps(key))
    return path


def run(data, saved):
    f = data.parent / f"ratings-{data.name}.json"
    f.write_text(saved if isinstance(saved, str) else json.dumps(saved))
    return score.main([str(f)], data=data)


def fresh(tmp_path, key, saved, name="data"):
    data = folder(tmp_path / name, key)
    return data, run(data, saved)


def files(data):
    return sorted(p.name for p in data.iterdir())


INPUTS = ["answer_key.json", "catalogue.json"]


def verdict(data):
    return json.loads((data / "verdict.json").read_text())


# ---- the rule itself is frozen (I3) ----
def test_the_pass_rule_is_the_one_in_the_design():
    assert score.RIVALS == ("text", "genre", "embedding")
    assert score.METHODS == METHODS
    assert sorted(score.LEFT_OUT) == list(LEFT_OUT)
    assert (score.MINIMUM, score.RESAMPLES, score.SEED) == (30, 5000, 0)
    assert score.PERCENTILES == (2.5, 97.5)  # the 95% interval


def test_the_scorer_and_the_page_builder_name_the_same_methods(tmp_path, monkeypatch):
    import recommend
    monkeypatch.setattr(recommend, "chatbot_picks", lambda cat: {})
    assert sorted(recommend.systems(None)) == sorted(score.METHODS)


# ---- the interval and the cases ----
def test_the_interval_resamples_titles_and_takes_the_middle_95_percent():
    """28 differences of 1 and two of 0. In a resample of 30 titles the number of zeros is binomial(30, 1/15):
    P(none) = .126, P(4 or fewer) = .956, P(5 or fewer) = .988. So 2.5% of resamples have no zero (mean 1) and the
    97.5th percentile has five (mean 25/30). A 90% or 98% interval would give four or six."""
    d = np.array([0, 0] + [1] * 28)
    assert score.interval(d) == pytest.approx((28 / 30, 25 / 30, 1.0))
    assert score.interval(-d) == pytest.approx((-28 / 30, -1.0, -25 / 30))


class Counted:
    """In place of numpy's generator. Its multinomial() answers, for two titles, a made-up "times each title is drawn"
    in which resample i takes the second title i times: not a real draw, but every mean is then known."""

    def multinomial(self, n, pvals, size):
        assert (n, len(pvals), size) == (2, 2, 5000)
        return np.stack([np.zeros(size), np.arange(size)], axis=1)


def test_the_ends_of_the_interval_are_the_2_5th_and_97_5th_percentiles(monkeypatch):
    """Differences of 0 and 2, so resample i has the mean (0 * 0 + 2 * i) / 2 = i: the means are 0 to 4999, and their
    p-th percentile is 4999 * p / 100. A move of either end, however small, changes it: at 2% or 3% the low end would
    be 99.98 or 149.97, and at 97% or 98% the high one 4849.03 or 4899.02. The second half: interval() takes its
    percentiles from the constant that is pinned above."""
    monkeypatch.setattr(score.np.random, "default_rng", lambda seed: Counted())
    assert score.interval([0, 2]) == pytest.approx((1, 124.975, 4874.025))
    monkeypatch.setattr(score, "PERCENTILES", (10, 90))
    assert score.interval([0, 2]) == pytest.approx((1, 499.9, 4499.1))


def test_the_interval_of_a_batch_is_that_of_each_row():
    d = np.random.default_rng(1).integers(-18, 19, (2, 3, 35)) / 6
    mean, lo, hi = score.interval(d)
    for i in range(2):
        for j in range(3):
            assert (mean[i, j], lo[i, j], hi[i, j]) == pytest.approx(score.interval(d[i, j]))


def test_the_same_titles_always_give_the_same_interval():
    d = np.random.default_rng(2).integers(-18, 19, 40) / 6
    assert score.interval(d) == score.interval(d)


ONE_UP = np.array([1.0] + [0.0] * 29)


@pytest.mark.parametrize("d, want", [
    (np.ones(30), 1),
    (-np.ones(30), -1),
    (np.zeros(30), 0),
    (ONE_UP, 0),                          # the interval starts exactly at zero: (29/30)^30 = 36% of resamples are 0
    (-ONE_UP, 0),                         # and here it ends there
    (np.full(30, 1e-16), 0),              # above zero only by rounding error
    (np.full(30, -1e-16), 0),
    (np.full(48, 1 / 3000), 1),           # smaller than any real mean of ratings, and still not rounding error
    (np.full(48, -1 / 3000), -1),
    (np.array([1.0, -1.0] * 15), 0),      # wide on both sides
])
def test_which_side_of_zero_an_interval_is(d, want):
    assert score.side(d) == want


def test_the_two_ends_of_a_touching_interval():
    assert score.interval(ONE_UP)[1] == 0 and score.interval(ONE_UP)[2] > 0
    assert score.interval(-ONE_UP)[2] == 0 and score.interval(-ONE_UP)[1] < 0


UP, FLAT, DOWN = np.ones(30), np.zeros(30), -np.ones(30)


@pytest.mark.parametrize("rows, want", [
    ((UP, UP, UP), 2),
    ((FLAT, UP, UP), 4), ((UP, FLAT, UP), 4), ((UP, UP, FLAT), 4),
    ((DOWN, UP, UP), 3), ((UP, DOWN, UP), 3), ((UP, UP, DOWN), 3),
    ((FLAT, FLAT, DOWN), 3),
    ((DOWN, DOWN, DOWN), 3),
    ((FLAT, FLAT, FLAT), 4),
])
def test_the_first_case_that_applies_decides(rows, want):
    assert score.judge(np.array(rows)) == want


def test_many_tests_are_judged_at_once():
    batch = np.array([[UP, UP, UP], [UP, DOWN, UP], [UP, FLAT, UP]])
    assert score.judge(batch).tolist() == [2, 3, 4]


# ---- the whole output ----
def test_under_30_usable_titles_only_counts_are_printed(tmp_path):
    """29 usable, one half-done, one with only "Don't know" for one method, two not started, the two of D-09 fully
    rated (with them it would be 31), two ratings of picks that left the page, and two old "OK" answers, one of them
    on such a pick. The whole output is compared: no score, mean, difference, share or method name can slip in
    (I1, I9)."""
    key = make_key(titles(33) + list(LEFT_OUT))
    old = rate({s: key[s] for s in titles(31) + list(LEFT_OUT)}, profile=2, text=0, genre=0, embedding=0, chatbot=2)
    old["movie:Start 29"][six(key, "movie:Start 29", "text")[0]] = 1            # an "OK": asked again, so half-done
    old["movie:Start 30"].update(dict.fromkeys(six(key, "movie:Start 30", "genre")))  # unusable
    old["movie:Start 00"][GONE[0]] = 2
    old["movie:Start 00"][GONE[1]] = 1
    data, out = fresh(tmp_path, key, old)
    assert out == """No scores: under 30 usable starting titles.
Usable starting titles: 29 (30 needed for a verdict)
Half-done (not every pick answered): 1
Unusable (every pick answered, but a method has only "Don't know"): 1
Not started: 2
Left out (D-09): 2: game:Stardew Valley, tv:Game of Thrones
Ratings ignored, their pick is no longer on the page: 2
"OK" answers in this old-format file, not counted (asked again): 1
"OK" answers on left-out titles, not counted and not needed for the verdict: 0"""
    assert files(data) == INPUTS


def test_nothing_rated_at_all(tmp_path):
    data, out = fresh(tmp_path, make_key(titles(50)), {})
    assert "Usable starting titles: 0 (30 needed" in out and "Not started: 50" in out
    assert "Left out (D-09): 0\n" in out and files(data) == INPUTS


FIRST = """VERDICT, saved and final ({today}, 30 usable starting titles):
  {works}
Usable starting titles: 30 (30 needed for a verdict)
Half-done (not every pick answered): 0
Unusable (every pick answered, but a method has only "Don't know"): 0
Not started: 0
Left out (D-09): 0
Ratings ignored, their pick is no longer on the page: 0

Mean rating, 0 to 3, on 30 titles (95% interval):
  profile    2.00  (2.00 to 2.00)
  text       1.00  (1.00 to 1.00)
  genre      1.00  (1.00 to 1.00)
  embedding  1.00  (1.00 to 1.00)
  chatbot    3.00  (3.00 to 3.00)  information only

profile minus each rival, on 30 titles (95% interval):
  text       +1.00  (+1.00 to +1.00)  above zero
  genre      +1.00  (+1.00 to +1.00)  above zero
  embedding  +1.00  (+1.00 to +1.00)  above zero
  chatbot    -1.00  (-1.00 to -1.00)  below zero  information only, no pass mark

"Don't know", share of the picks on the 30 finished titles:
  profile     0%
  text        0%
  genre       0%
  embedding   0%
  chatbot     0%  information only

profile minus embedding without the titles rated before the text model was added: none recorded in this file."""


def test_at_30_usable_titles_the_verdict_is_given_and_saved(tmp_path):
    """A new-format file whose ratings are 1, 2 and 3: a 1 is "Similar" and a 2 "Good" here, not the old values. The
    chatbot is better than `profile`, which changes nothing."""
    saved = json.dumps(new(everyone(make_key(titles(30)))))
    before = datetime.date.today().isoformat()
    data, out = fresh(tmp_path, make_key(titles(30)), saved)
    today = verdict(data)["date"]
    assert today in (before, datetime.date.today().isoformat())
    assert out == FIRST.format(today=today, works=WORKS)
    assert verdict(data) == {"date": today, "ratings_sha256": hashlib.sha256(saved.encode()).hexdigest(),
                             "usable": 30, "case": 2, "verdict": WORKS}
    assert files(data) == INPUTS + ["verdict.json"]


def beat(rivals):
    return f"Inconclusive. profile beat: {rivals}. It did not beat: "


def worse(rivals):
    return (f"Theme matching does not work as built: profile is worse than {rivals}, with the 95% interval entirely "
            "below zero. Stop and find out why; don't build an app on it.")


@pytest.mark.parametrize("values, case, line", [
    (dict(), 2, WORKS),
    (dict(chatbot=0), 2, WORKS),
    (dict(text=2), 4, beat("genre, embedding") + "text."),
    (dict(genre=2), 4, beat("text, embedding") + "genre."),
    (dict(embedding=2), 4, beat("text, genre") + "embedding."),
    (dict(text=2, genre=2, embedding=2, chatbot=0), 4, beat("none of them") + "text, genre, embedding."),
    (dict(text=3), 3, worse("text")),
    (dict(genre=3), 3, worse("genre")),
    (dict(embedding=3), 3, worse("embedding")),
    (dict(text=2, embedding=3), 3, worse("embedding")),
    (dict(text=3, genre=3, embedding=3), 3, worse("text, genre, embedding")),
])
def test_each_of_the_cases(tmp_path, values, case, line):
    key = make_key(titles(30))
    data, out = fresh(tmp_path, key, new(everyone(key, **values)))
    assert (verdict(data)["case"], verdict(data)["verdict"]) == (case, line)
    assert out.splitlines()[1] == f"  {line}"
    later = run(data, new(everyone(key))).splitlines()  # every case is read back, not taken for damaged
    assert later[0].startswith("FIRST VERDICT, final (") and later[1] == f"  {line}"


@pytest.mark.parametrize("odd, side", [(1, "not clear of zero"), (3, "not clear of zero")])
def test_an_interval_that_only_touches_zero_is_no_pass_and_no_failure(tmp_path, odd, side):
    """`text` ties with `profile` on 29 titles and differs on one, so its interval starts, or ends, exactly at zero."""
    key = make_key(titles(30))
    ratings = everyone(key, text=lambda s: odd if s == "movie:Start 07" else 2)
    data, out = fresh(tmp_path, key, new(ratings))
    assert verdict(data)["case"] == 4
    assert f"  text       {(2 - odd) / 30:+.2f}  (" in out
    assert [x for x in out.splitlines() if x.startswith("  text       " + "+-"[odd > 2])][0].endswith(f")  {side}")


# ---- what counts ----
def test_an_old_file_keeps_great_bad_and_dont_know(tmp_path):
    """2 becomes 3, 0 stays 0, null stays "Don't know" and is an answer."""
    key = make_key(titles(30))
    old = rate(key, profile=[2, 2, 2, 2, 2, None], text=0, genre=[2, 2, 2, 0, 0, 0], embedding=0, chatbot=0)
    data, out = fresh(tmp_path, key, old)
    assert "  profile    3.00  (3.00 to 3.00)\n" in out and "  genre      1.50  (1.50 to 1.50)\n" in out
    assert "  text       0.00  (0.00 to 0.00)\n" in out and "  text       +3.00  (+3.00 to +3.00)" in out
    assert '"OK" answers in this old-format file, not counted (asked again): 0\n' in out
    assert verdict(data)["usable"] == 30 and verdict(data)["case"] == 2


def test_an_old_ok_on_a_title_makes_it_unfinished(tmp_path):
    key = make_key(titles(30))
    old = rate(key, profile=2, text=0, genre=0, embedding=0, chatbot=0)
    old["movie:Start 03"][six(key, "movie:Start 03", "chatbot")[5]] = 1
    data, out = fresh(tmp_path, key, old)
    assert "Usable starting titles: 29 (" in out and "Half-done (not every pick answered): 1\n" in out
    assert "not counted (asked again): 1" in out and files(data) == INPUTS


def test_every_ok_is_counted_once_as_asked_again_left_out_or_ignored(tmp_path):
    """Asked again: two on a half-done title (one of them on a pick `profile` and `chatbot` share, shown once) and one
    on a title with no other answer. Left out: two, on a title of D-09. Ignored: four on picks that are not on the
    page, under a counted title, a title of D-09 and a title that is not a starting one."""
    key = make_key(titles(2) + [LEFT_OUT[1]])
    key["movie:Start 00"]["chatbot"] = key["movie:Start 00"]["profile"]
    mine = lambda start, method: six(key, start, method)
    old = {
        "movie:Start 00": {mine("movie:Start 00", "profile")[0]: 1, mine("movie:Start 00", "genre")[1]: 1,
                           mine("movie:Start 00", "text")[0]: 2, GONE[0]: 1},
        "movie:Start 01": {mine("movie:Start 01", "embedding")[5]: 1, GONE[1]: 1},
        LEFT_OUT[1]: {mine(LEFT_OUT[1], "text")[0]: 1, mine(LEFT_OUT[1], "genre")[0]: 1,
                      mine(LEFT_OUT[1], "genre")[1]: 0, GONE[1]: 1},
        GONE[0]: {mine("movie:Start 00", "text")[1]: 1},
    }
    _, out = fresh(tmp_path, key, old)
    assert out.endswith("""
Ratings ignored, their pick is no longer on the page: 4
"OK" answers in this old-format file, not counted (asked again): 3
"OK" answers on left-out titles, not counted and not needed for the verdict: 2""")


def test_a_title_whose_only_answers_are_ok_is_not_started(tmp_path):
    key = make_key(titles(2))
    _, out = fresh(tmp_path, key, rate({"movie:Start 00": key["movie:Start 00"]}, profile=1, text=1))
    assert "Half-done (not every pick answered): 0\n" in out and "Not started: 2\n" in out


@pytest.mark.parametrize("method", METHODS)
def test_one_unanswered_pick_makes_a_title_half_done(tmp_path, method):
    key = make_key(titles(30))
    ratings = everyone(key)
    del ratings["movie:Start 11"][six(key, "movie:Start 11", method)[4]]
    data, out = fresh(tmp_path, key, new(ratings))
    assert "Usable starting titles: 29 (" in out and "Half-done (not every pick answered): 1\n" in out
    assert files(data) == INPUTS


@pytest.mark.parametrize("method", METHODS)
def test_every_method_needs_a_known_pick_and_one_is_enough(tmp_path, method):
    key = make_key(titles(31))
    ratings = everyone(key)
    ratings["movie:Start 05"].update(dict.fromkeys(six(key, "movie:Start 05", method)))
    ratings["movie:Start 06"].update(dict.fromkeys(six(key, "movie:Start 06", method)[:5]))
    data, out = fresh(tmp_path, key, new(ratings))
    assert "Usable starting titles: 30 (" in out
    assert 'Unusable (every pick answered, but a method has only "Don\'t know"): 1\n' in out
    assert verdict(data)["usable"] == 30


def test_a_pick_two_methods_share_is_rated_once_and_counts_for_both(tmp_path):
    """`chatbot` picks the same six as `profile`: the page shows them once, and both get their ratings."""
    key = make_key(titles(30))
    for s in key:
        key[s]["chatbot"] = key[s]["profile"]
    _, out = fresh(tmp_path, key, new(rate(key, profile=2, text=1, genre=1, embedding=1)))
    assert "Usable starting titles: 30 (" in out and "  chatbot    2.00  (2.00 to 2.00)" in out


def test_a_titles_score_is_the_mean_of_its_known_picks_and_titles_count_equally(tmp_path):
    """Half the titles: one pick known, rated 3. The other half: six, rated 0. Per title 3 and 0, so 1.50 over the
    titles; pooling the picks would give 0.43, and counting "Don't know" as 0 would give 0.25."""
    key = make_key(titles(30))
    ratings = everyone(key, profile=lambda s: [3] + [None] * 5 if s < "movie:Start 15" else 0)
    _, out = fresh(tmp_path, key, new(ratings))
    assert "  profile    1.50  (" in out and "  text       +0.50  (" in out


def test_dont_know_is_left_out_of_the_means_and_its_share_is_shown_for_each_method(tmp_path):
    """30 usable titles and two where `text` has only "Don't know". `profile`: one of six picks unknown on each usable
    title, so 30 of 192 picks on the 32 finished titles (16%); the five known are 3, 3, 3, 1, 1 = 2.20. `text`: 12 of
    192 (6%). A title not finished, and one left out, don't count towards a share."""
    key = make_key(titles(33) + [LEFT_OUT[1]])
    usable, unusable = titles(30), titles(2, 30)
    ratings = everyone(key, profile=lambda s: [3, 3, 3, None, 1, 1] if s in usable else 2,
                       text=lambda s: None if s in unusable else 1)
    del ratings["movie:Start 32"][six(key, "movie:Start 32", "genre")[0]]
    ratings["movie:Start 32"].update(dict.fromkeys(six(key, "movie:Start 32", "profile")))
    ratings[LEFT_OUT[1]] = dict.fromkeys(ratings[LEFT_OUT[1]])
    _, out = fresh(tmp_path, key, new(ratings))
    assert """
"Don't know", share of the picks on the 32 finished titles:
  profile    16%
  text        6%
  genre       0%
  embedding   0%
  chatbot     0%  information only
""" in out
    assert "  profile    2.20  (2.20 to 2.20)\n" in out
    assert "Mean rating, 0 to 3, on 30 titles (" in out and "profile minus each rival, on 30 titles (" in out


def test_ratings_of_picks_that_left_the_page_are_ignored_and_counted(tmp_path):
    key = make_key(titles(30))
    ratings = everyone(key)
    ratings["movie:Start 00"].update({GONE[0]: 0, GONE[1]: None})
    ratings[GONE[0]] = {GONE[1]: 3}  # under a title that is not a starting title
    data, out = fresh(tmp_path, key, new(ratings))
    assert "Ratings ignored, their pick is no longer on the page: 3\n" in out
    assert "  profile    2.00  (2.00 to 2.00)\n" in out and verdict(data)["usable"] == 30


def test_titles_of_d09_are_named_and_never_counted(tmp_path):
    """Rated so that with them `profile` would lose."""
    key = make_key(titles(30) + list(LEFT_OUT))
    ratings = everyone(key, profile=lambda s: 0 if s in LEFT_OUT else 2, text=lambda s: 3 if s in LEFT_OUT else 1)
    data, out = fresh(tmp_path, key, new(ratings))
    assert "Left out (D-09): 2: game:Stardew Valley, tv:Game of Thrones\n" in out
    assert "  profile    2.00  (2.00 to 2.00)\n" in out and "  text       1.00  (1.00 to 1.00)\n" in out
    assert verdict(data)["usable"] == 30


@pytest.mark.parametrize("picks_rated, value", [(0, None), (17, 2)], ids=["not started", "half-done"])
def test_a_title_of_d09_is_left_out_however_far_it_was_rated(tmp_path, picks_rated, value):
    key = make_key(titles(30) + [LEFT_OUT[1]])
    ratings = everyone(key)
    ratings[LEFT_OUT[1]] = dict.fromkeys(list(ratings[LEFT_OUT[1]])[:picks_rated], value)
    _, out = fresh(tmp_path, key, new(ratings))
    assert "Half-done (not every pick answered): 0\n" in out and "Not started: 0\n" in out
    assert "Left out (D-09): 1: tv:Game of Thrones\n" in out


def test_each_row_gives_its_mean_and_then_the_low_and_the_high_end(tmp_path):
    """`profile` is 3 on 28 titles and 2 on two, each rival 2: the differences of the interval test above."""
    key = make_key(titles(30))
    ratings = everyone(key, profile=lambda s: 2 if s < "movie:Start 02" else 3, text=2, genre=2, embedding=2)
    _, out = fresh(tmp_path, key, new(ratings))
    assert "  profile    2.93  (2.83 to 3.00)\n" in out
    assert "  text       +0.93  (+0.83 to +1.00)  above zero\n" in out


def test_the_order_in_the_files_changes_nothing(tmp_path, monkeypatch):
    """The exact numbers behind the output are compared too, since two decimals could hide a change."""
    seen = []
    real = score.interval

    def spy(d):
        got = real(d)
        seen.append(np.array(got).tolist())
        return got

    def reverse(x):
        return {k: reverse(v) for k, v in list(x.items())[::-1]} if isinstance(x, dict) else x

    monkeypatch.setattr(score, "interval", spy)
    key = make_key(titles(40))
    rng = np.random.default_rng(3)
    ratings = rate(key, **{m: lambda s: rng.integers(0, 4, 6).tolist() for m in METHODS})
    out = fresh(tmp_path, key, new(ratings), "one")[1]
    first, seen[:] = seen[:], []
    again = fresh(tmp_path, reverse(key), new(reverse(ratings)), "two")[1]
    assert first and seen == first and again == out


# ---- the comparison without the titles rated before the text model ----
def text_model_line(out):
    """The last line of the output, which stands on its own after a blank one."""
    assert out.splitlines()[-2] == ""
    return out.splitlines()[-1]


LEAD = "profile minus embedding without the titles rated before the text model was added: "


def test_the_comparison_without_the_earlier_titles(tmp_path):
    """On the 10 titles rated earlier `embedding` ties with `profile`; on the other 30 it is one point worse. So +0.75
    over all 40 and +1.00 without the earlier ones. One earlier title also isn't usable, and is not counted twice."""
    key = make_key(titles(41))
    earlier = titles(10) + ["movie:Start 40"]
    ratings = everyone(key, text=0, embedding=lambda s: 2 if s in earlier else 1)
    del ratings["movie:Start 40"]
    data, out = fresh(tmp_path, key, new(ratings, rated_before_text_model=earlier))
    assert "  embedding  +0.75  (" in out
    assert text_model_line(out) == LEAD + "+1.00  (+1.00 to +1.00)  above zero, on 30 titles."
    assert verdict(data)["case"] == 2


def test_under_30_without_the_earlier_titles_only_the_count_is_given(tmp_path):
    key = make_key(titles(40))
    _, out = fresh(tmp_path, key, new(everyone(key), rated_before_text_model=titles(11)))
    assert text_model_line(out) == LEAD + "29 usable titles left, under 30, so no number."


def test_an_empty_list_of_earlier_titles_is_not_a_missing_one(tmp_path):
    key = make_key(titles(30))
    _, out = fresh(tmp_path, key, new(everyone(key), rated_before_text_model=[]))
    assert text_model_line(out) == LEAD + "+1.00  (+1.00 to +1.00)  above zero, on 30 titles."


def test_the_comparison_never_changes_the_verdict(tmp_path):
    """Without the earlier titles `embedding` is beaten; with them it is not. The verdict counts them all."""
    key = make_key(titles(60))
    earlier = titles(30)
    ratings = everyone(key, embedding=lambda s: 3 if s in earlier else 1)
    data, out = fresh(tmp_path, key, new(ratings, rated_before_text_model=earlier))
    assert "  embedding  +0.00  (" in out and verdict(data)["case"] == 4
    assert text_model_line(out) == LEAD + "+1.00  (+1.00 to +1.00)  above zero, on 30 titles."


def test_the_comparison_names_the_side_of_its_own_titles(tmp_path):
    """`embedding` is two points below `profile` on the 30 earlier titles and one above it on the other 30: +0.50 over
    all 60, above zero, and -1.00 without the earlier ones, below it."""
    key = make_key(titles(60))
    earlier = titles(30)
    ratings = everyone(key, embedding=lambda s: 0 if s in earlier else 3)
    _, out = fresh(tmp_path, key, new(ratings, rated_before_text_model=earlier))
    assert [x for x in out.splitlines() if x.startswith("  embedding  +0.50")][0].endswith(")  above zero")
    assert text_model_line(out) == LEAD + "-1.00  (-1.00 to -1.00)  below zero, on 30 titles."


# ---- the first verdict is final (D-13) ----
def test_a_later_run_shows_the_first_verdict_first_and_never_replaces_it(tmp_path):
    key = make_key(titles(30))
    data, _ = fresh(tmp_path, key, new(everyone(key)))
    first = (data / "verdict.json").read_bytes()
    today = verdict(data)["date"]
    out = run(data, new(everyone(key, profile=0)))
    assert out.startswith(f"FIRST VERDICT, final ({today}, 30 usable starting titles):\n  {WORKS}\n"
                          "Everything below is from this run and is not the verdict.\n"
                          "Usable starting titles: 30 ")
    assert "Mean rating, 0 to 3, on 30 titles (95% interval), NOT THE VERDICT:\n  profile    0.00" in out
    assert "profile minus each rival, on 30 titles (95% interval), NOT THE VERDICT:\n  text       -1.00" in out
    assert '"Don\'t know", share of the picks on the 30 finished titles, NOT THE VERDICT:\n' in out
    assert "added, NOT THE VERDICT: none recorded" in out
    assert "does not work" not in out and out.count(WORKS) == 1
    assert (data / "verdict.json").read_bytes() == first


def test_the_same_file_again_is_also_not_the_verdict(tmp_path):
    key = make_key(titles(30))
    data, _ = fresh(tmp_path, key, new(everyone(key)))
    assert run(data, new(everyone(key))).startswith("FIRST VERDICT, final")


def test_a_later_run_under_30_shows_the_first_verdict_and_counts_only(tmp_path):
    key = make_key(titles(30))
    data, _ = fresh(tmp_path, key, new(everyone(key)))
    today = verdict(data)["date"]
    assert run(data, {}) == f"""FIRST VERDICT, final ({today}, 30 usable starting titles):
  {WORKS}
Everything below is from this run and is not the verdict.
No scores: under 30 usable starting titles.
Usable starting titles: 0 (30 needed for a verdict)
Half-done (not every pick answered): 0
Unusable (every pick answered, but a method has only "Don't know"): 0
Not started: 30
Left out (D-09): 0
Ratings ignored, their pick is no longer on the page: 0
"OK" answers in this old-format file, not counted (asked again): 0
"OK" answers on left-out titles, not counted and not needed for the verdict: 0"""


def test_a_verdict_written_by_another_run_in_the_meantime_is_kept(tmp_path, monkeypatch):
    """The other run writes after this one has looked for a verdict and before it saves its own."""
    theirs = {"date": "2000-01-01", "ratings_sha256": "0" * 64, "usable": 33, "case": 4, "verdict": "Theirs."}

    class Meanwhile(datetime.date):
        @classmethod
        def today(cls):
            (tmp_path / "data" / "verdict.json").write_text(json.dumps(theirs))
            return datetime.date(2000, 1, 2)

    monkeypatch.setattr(score.datetime, "date", Meanwhile)
    key = make_key(titles(30))
    data, out = fresh(tmp_path, key, new(everyone(key)))
    assert verdict(data) == theirs
    assert out.startswith("FIRST VERDICT, final (2000-01-01, 33 usable starting titles):\n  Theirs.\n")
    assert "NOT THE VERDICT" in out and WORKS not in out
    assert files(data) == INPUTS + ["verdict.json"]


@pytest.mark.parametrize("step", ["fsync", "link"])
def test_a_verdict_that_cannot_be_written_in_full_leaves_no_file(tmp_path, monkeypatch, step):
    def fail(*a, **k):
        raise OSError("disk full")

    monkeypatch.setattr(score.os, step, fail)
    key = make_key(titles(30))
    data = folder(tmp_path / "data", key)
    with pytest.raises(OSError, match="disk full"):
        run(data, new(everyone(key)))
    assert files(data) == INPUTS


def test_the_verdict_is_written_beside_its_place_and_then_linked_there(tmp_path, monkeypatch):
    """A hard link cannot cross volumes, and the system's temporary folder may be on another one."""
    real, linked = score.os.link, []

    def link(src, dst):
        linked.append((Path(src).parent, Path(src).suffix, Path(dst)))
        real(src, dst)

    monkeypatch.setattr(score.os, "link", link)
    key = make_key(titles(30))
    data, _ = fresh(tmp_path, key, new(everyone(key)))
    assert linked == [(data, ".tmp", data / "verdict.json")]  # .tmp: what .gitignore covers if a run is killed


def test_git_ignores_a_leftover_temporary_file_and_not_the_verdict(tmp_path):
    """In a new repository under tmp_path holding only our .gitignore, without the user's own ignore list."""
    shutil.copy(ROOT / ".gitignore", tmp_path)
    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True, timeout=60)

    def ignored(name):
        return subprocess.run(["git", "-C", str(tmp_path), "-c", "core.excludesFile=/dev/null", "check-ignore", "-q",
                               name], timeout=60).returncode == 0

    assert ignored("data/tmpk3_x9q.tmp")
    for kept in ("data/verdict.json", "data/answer_key.json", "data/catalogue.json", "notes.tmp", "dev/x.tmp"):
        assert not ignored(kept), kept


GOOD = {"date": "2000-01-01", "ratings_sha256": "0" * 64, "usable": 30, "case": 2, "verdict": "Fine."}


@pytest.mark.parametrize("content", [
    "", "{", json.dumps(GOOD)[:-9], "[]", "{}", "null", "\udcff",
    json.dumps({k: v for k, v in GOOD.items() if k != "case"}),
    json.dumps({**GOOD, "more": 1}),
    json.dumps({**GOOD, "case": 1}), json.dumps({**GOOD, "case": 5}), json.dumps({**GOOD, "case": 2.0}),
    json.dumps({**GOOD, "usable": "30"}), json.dumps({**GOOD, "date": None}),
    *[json.dumps({k: v for k, v in GOOD.items() if k != gone}) for gone in ("date", "ratings_sha256", "usable",
                                                                            "verdict")],
])
@pytest.mark.parametrize("usable", [3, 30])
def test_a_damaged_verdict_file_stops_the_run_and_is_left_alone(tmp_path, content, usable):
    key = make_key(titles(usable))
    data = folder(tmp_path / "data", key)
    raw = content.encode("utf-8", "surrogateescape")
    (data / "verdict.json").write_bytes(raw)
    with pytest.raises(SystemExit, match="damaged or half-written") as stop:
        run(data, new(everyone(key)))
    assert str(data / "verdict.json") in str(stop.value.code)
    assert (data / "verdict.json").read_bytes() == raw and files(data) == INPUTS + ["verdict.json"]


@pytest.mark.parametrize("kind", ["a folder", "no permission to read", "a link to nothing"])
@pytest.mark.parametrize("usable", [3, 30])
def test_a_verdict_that_cannot_be_opened_stops_the_run_and_is_left_alone(tmp_path, kind, usable):
    """It must not be taken for a missing one: that would leave the first verdict unsaid and score on."""
    key = make_key(titles(usable))
    data = folder(tmp_path / "data", key)
    path = data / "verdict.json"
    if kind == "a folder":
        path.mkdir()
    elif kind == "a link to nothing":
        path.symlink_to(data / "gone.json")
    else:
        path.write_text(json.dumps(GOOD))
        path.chmod(0)
    with pytest.raises(SystemExit) as stop:
        run(data, new(everyone(key)))
    assert f"{path} cannot be read" in str(stop.value.code)
    assert files(data) == INPUTS + ["verdict.json"]
    if kind == "a folder":
        assert path.is_dir() and not list(path.iterdir())
    elif kind == "a link to nothing":
        assert path.is_symlink() and not path.exists()
    else:
        path.chmod(0o600)
        assert path.read_text() == json.dumps(GOOD)


# ---- bad input stops, naming it, and writes nothing ----
def stops(tmp_path, saved, *said, key=None):
    data = folder(tmp_path / "data", make_key(titles(30)))
    if key:  # an answer key to use in place of the sound one
        (data / "answer_key.json").write_text(json.dumps(key))
    with pytest.raises(SystemExit) as stop:
        run(data, saved)
    assert all(s in str(stop.value.code) for s in said), stop.value.code
    assert files(data) == INPUTS


def with_value(value, old):
    """A file that would give a verdict, but for one value."""
    key = make_key(titles(30))
    ratings = rate(key, profile=2, text=0, genre=0, embedding=0, chatbot=0)
    pick = six(key, "movie:Start 29", "text")[2]
    ratings["movie:Start 29"][pick] = value
    return (ratings if old else new(ratings)), pick


NAN, INF = float("nan"), float("inf")


@pytest.mark.parametrize("value", [3, -1, True, False, "2", "", 2.0, 0.0, 1.5, NAN, INF, [2], {}])
def test_a_value_the_old_scale_does_not_have(tmp_path, value):
    saved, pick = with_value(value, old=True)
    stops(tmp_path, saved, pick, "movie:Start 29", repr(value), "0 to 2, or null")


@pytest.mark.parametrize("value", [4, -1, True, False, "3", "OK", 3.0, NAN, INF, [3], {}])
def test_a_value_the_new_scale_does_not_have(tmp_path, value):
    saved, pick = with_value(value, old=False)
    stops(tmp_path, saved, pick, "movie:Start 29", repr(value), "0 to 3, or null")


@pytest.mark.parametrize("version", [1, 3, 0, "2", 2.0, True, None])
def test_an_unknown_version_stops(tmp_path, version):
    key = make_key(titles(30))
    stops(tmp_path, {"version": version, "ratings": everyone(key)}, "unknown ratings format", repr(version))


@pytest.mark.parametrize("saved, said", [
    ([], "not a ratings file"),
    ("null", "not a ratings file"),
    ({"version": 2}, "ratings must be an object: None"),
    (new([]), "ratings must be an object: []"),
    (new({"movie:Start 00": []}), "movie:Start 00: not an object of ratings"),
    ({"movie:Start 00": 2}, "movie:Start 00: not an object of ratings"),
    ({"movie:Nobody": {}}, "unknown title id: 'movie:Nobody'"),
    (new({"movie:Nobody": {}}), "unknown title id: 'movie:Nobody'"),
    ({"movie:Start 00": {"book:Nobody": 2}}, "unknown title id: 'book:Nobody'"),
    (new({"movie:Start 00": {"book:Nobody": None}}), "unknown title id: 'book:Nobody'"),
    ({"ratings": {}}, "unknown title id: 'ratings'"),  # a new file that lost its version is not read as old
    (new({}, rated_before_text_model="movie:Start 00"), "rated_before_text_model is not a list"),
    (new({}, rated_before_text_model=None), "rated_before_text_model is not a list: None"),
    (new({}, rated_before_text_model={}), "rated_before_text_model is not a list"),
    (new({}, rated_before_text_model=["movie:Start 00", "movie:Nobody"]), "unknown title id in rated_before_text_model: "
     "'movie:Nobody'"),
    (new({}, rated_before_text_model=[["movie:Start 00"]]), "unknown title id in rated_before_text_model"),
])
def test_a_file_of_the_wrong_shape(tmp_path, saved, said):
    stops(tmp_path, saved, said)


@pytest.mark.parametrize("field", ["rated_before_text_modle", "Ratings", "saved_at"])
def test_a_field_the_new_format_does_not_have_stops_and_is_named(tmp_path, field):
    """A file that would otherwise give a verdict: a misspelt name must not read as "none recorded"."""
    stops(tmp_path, new(everyone(make_key(titles(30))), **{field: titles(1)}),
          f"unknown field in the ratings file: {field!r}")


@pytest.mark.parametrize("field", ["i", "rated_before_text_modle"])
def test_a_bad_field_stops_beside_a_valid_record_of_earlier_titles(tmp_path, field):
    """The page's three fields and one more: a good rated_before_text_model must not let the other through."""
    stops(tmp_path, new(everyone(make_key(titles(30))), rated_before_text_model=titles(1), **{field: titles(1)}),
          f"unknown field in the ratings file: {field!r}")


@pytest.mark.parametrize("change", [lambda by: by.pop("embedding"), lambda by: by.pop("chatbot"),
                                    lambda by: by.update(extra=by["text"])])
def test_an_answer_key_without_exactly_the_five_methods_stops(tmp_path, change):
    key = make_key(titles(30))
    ratings = everyone(key)
    change(key["movie:Start 17"])
    stops(tmp_path, new(ratings), "movie:Start 17", "not by all of profile, text, genre, embedding, chatbot", key=key)


# ---- the command line ----
def test_the_command_line(tmp_path):
    """In a copy of the two scripts, so it reads and writes the copy's data/. The ratings file is only read (I2)."""
    (tmp_path / "src").mkdir()
    for name in ("score.py", "recommend.py", "catalogue.py"):
        shutil.copy(ROOT / "src" / name, tmp_path / "src")
    key = make_key(titles(30))
    data = folder(tmp_path / "data", key)
    saved = tmp_path / "ratings.json"
    saved.write_text(json.dumps(new(everyone(key))))
    saved.chmod(0o444)
    before = saved.read_bytes(), saved.stat().st_mtime_ns

    def cli(*args):
        return subprocess.run([sys.executable, str(tmp_path / "src" / "score.py"), *args], capture_output=True,
                              text=True, timeout=60)

    for args in ((), (str(saved), str(saved))):
        got = cli(*args)
        assert got.returncode == 1 and "Usage: python src/score.py ratings.json" in got.stderr and not got.stdout
    got = cli(str(saved))
    assert got.returncode == 0 and f"  {WORKS}\n" in got.stdout
    assert verdict(data)["case"] == 2
    assert (saved.read_bytes(), saved.stat().st_mtime_ns) == before
