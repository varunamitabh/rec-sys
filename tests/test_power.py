"""The simulation behind the 30-title minimum (RESULTS R7). Made-up ratings only."""
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "feasibility")]
import power_simulation as sim  # noqa: E402
import score  # noqa: E402


def test_the_assumptions_are_the_stated_ones():
    """The guesses made for 0 to 2 were 0.7 per rating, 0.3 method by title, 0.35 title difficulty, average 0.7."""
    assert sim.NOISE["scaled by 1.5"] == pytest.approx((1.5 * 0.7, 1.5 * 0.3))
    assert sim.NOISE["unscaled"] == (0.7, 0.3)
    assert (sim.TITLE_SD, sim.RIVAL_LEVEL) == pytest.approx((1.5 * 0.35, 1.5 * 0.7))
    assert sim.TITLES == (15, 25, 30, 35, 48) and sim.GAPS == (0, 0.3, 0.45, 0.6, 0.75)
    assert sim.PICKS == 6  # two in each of three media
    assert sim.UNKNOWN == (0, 0.4)  # none, and the share of "Don't know" so far: 108 of 273 answers (RESULTS R6)
    assert (sim.TRIALS, sim.SEED) == (4000, 0)  # as RESULTS R7 records


def test_the_mean_of_a_rounded_and_clipped_rating():
    assert sim.expected_rating(1.5, 0.3) == pytest.approx(1.5)  # symmetric about the middle of 0 to 3
    assert sim.expected_rating(1.5, 2.0) == pytest.approx(1.5)
    assert sim.expected_rating(0.5, 1e-9) == pytest.approx(0.5)  # half are rounded to 0, half to 1
    assert sim.expected_rating(-50, 1) == pytest.approx(0) and sim.expected_rating(50, 1) == pytest.approx(3)


@pytest.mark.parametrize("unknown", [0, 0.4])
@pytest.mark.parametrize("noise, method_sd, advantage", [(1.05, 0.45, 0.6), (0.7, 0.3, 0.3), (1.05, 0.45, 0.0)])
def test_the_advantage_is_the_difference_in_the_average_rating(noise, method_sd, advantage, unknown):
    """20,000 made-up titles: the standard error of each mean is under 0.008. It is the same with "Don't know"."""
    d = sim.differences(np.random.default_rng(1), 200, 100, advantage, noise, method_sd, unknown)
    assert d.shape == (200, 3, 100)
    assert d.mean((0, 2)) == pytest.approx([advantage] * 3, abs=0.02)
    assert d * 60 == pytest.approx(np.round(d * 60))  # each title: means of one to six whole ratings
    assert (d * 6 == pytest.approx(np.round(d * 6))) == (not unknown)  # of exactly six only when all are known


def test_ratings_stay_between_0_and_3():
    d = sim.differences(np.random.default_rng(2), 200, 100, 0.0, 1000.0, 0.3, 0)
    assert np.abs(d).max() == 3


def test_a_titles_difficulty_is_shared_and_a_methods_part_is_the_same_for_all_its_picks():
    rng = np.random.default_rng(3)
    assert not sim.differences(rng, 20, 30, 0.0, 0.0, 0.0, 0).any()  # nothing but difficulty: all methods alike
    d = sim.differences(rng, 20, 30, 0.0, 0.0, 0.45, 0)
    assert d.any() and d == pytest.approx(np.round(d))  # no pick-to-pick noise: each title mean is a whole rating


def test_a_titles_score_is_the_mean_of_the_known_picks():
    """3 and 1 are known with a 0 that is: 4/3. Counting "Don't know" as 0 would give 2/3, ignoring it, 10/6."""
    ratings = np.array([[3, 2, 2, 1, 2, 0]], float)
    known = np.array([[True, False, False, True, False, True]])
    assert sim.title_scores(ratings, known) == pytest.approx([4 / 3])


def test_the_scores_are_those_the_scorer_gives():
    """score.py pools the known picks of the three media and takes their mean."""
    rng = np.random.default_rng(4)
    ratings = rng.integers(0, 4, (200, 6)).astype(float)
    known = sim.known_picks(rng, ratings.shape, 0.4)
    by = {m: [f"{m}:Made up {j}" for j in (1, 2)] for m in ("tv", "book", "game")}
    picks = [p for ps in by.values() for p in ps]
    want = [np.mean(score.judged(by, {p: int(x) if seen else None for p, x, seen in zip(picks, r, k, strict=True)}))
            for r, k in zip(ratings, known, strict=True)]
    assert sim.title_scores(ratings, known) == pytest.approx(want)


def test_the_stated_share_is_unknown_and_every_method_keeps_a_pick_on_every_title():
    """All six are unknown with chance 0.4^6 = 0.0041, and those are drawn again, so among 200,000 titles kept the
    share unknown is 1 - 3.6 / (1 - 0.0041) / 6 = 0.3975."""
    known = sim.known_picks(np.random.default_rng(5), (200, 4, 250, 6), 0.4)
    assert known.shape == (200, 4, 250, 6) and known.sum(-1).min() == 1
    assert 1 - known.mean() == pytest.approx(0.3975, abs=0.002)  # standard error 0.0005


def test_a_title_with_nothing_known_is_drawn_again_not_filled_in():
    """At 90% the two differ: given one known or more, exactly one is known in 6 x 0.1 x 0.9^5 / (1 - 0.9^6) = 75.6%
    of titles (filling one in would give 88.6%), and every place is known equally often, 0.1 / (1 - 0.9^6) = 21.3%."""
    known = sim.known_picks(np.random.default_rng(6), (200_000, 6), 0.9)
    assert known.sum(-1).min() == 1
    assert (known.sum(-1) == 1).mean() == pytest.approx(0.756, abs=0.005)  # standard error 0.001
    assert known.mean(0) == pytest.approx([0.2134] * 6, abs=0.005)


def test_every_made_up_pick_has_its_own_chance_of_being_unknown(monkeypatch):
    """One draw per pick: not one shared by the methods, the made-up tests or the titles."""
    real, seen = sim.known_picks, []

    def spy(rng, shape, unknown):
        seen.append((shape, unknown))
        return real(rng, shape, unknown)

    monkeypatch.setattr(sim, "known_picks", spy)
    sim.differences(np.random.default_rng(8), 20, 30, 0.3, 1.05, 0.45, 0.4)
    assert seen == [((20, 4, 30, 6), 0.4)]


def test_with_every_pick_known_no_random_number_is_drawn():
    """So that the tables without "Don't know" use the numbers they always did."""
    rng = np.random.default_rng(7)
    before = rng.bit_generator.state
    assert sim.known_picks(rng, (2, 4, 3, 6), 0).all()
    assert rng.bit_generator.state == before


@pytest.mark.parametrize("noise_name, advantage, published", [("scaled by 1.5", 0.6, "78.3%"),
                                                              ("unscaled", 0.3, "32.4%")])
def test_the_published_figures_without_dont_know_still_come_out(noise_name, advantage, published):
    """Two cells of RESULTS R7, as published before "Don't know" was added: the same seeds and numbers."""
    assert f"{sim.rate(15, advantage, noise_name, 0):.1%}" == published


def test_the_pass_rule_is_the_scorers_own(monkeypatch):
    seen = []

    def judge(d):
        seen.append(d.shape)
        return np.full(len(d), 2)

    monkeypatch.setattr(score, "judge", judge)
    assert sim.rate(15, 0.0, "unscaled", 0, trials=1100) == 1.0
    assert seen == [(500, 3, 15), (500, 3, 15), (100, 3, 15)]
    monkeypatch.setattr(score, "judge", lambda d: np.full(len(d), 3))  # worse is not a pass
    assert sim.rate(15, 0.0, "unscaled", 0.4, trials=100) == 0.0


def test_a_cell_is_repeatable_and_behaves_like_a_test():
    assert sim.rate(15, 0.3, "unscaled", 0.4, trials=300) == sim.rate(15, 0.3, "unscaled", 0.4, trials=300)
    assert sim.rate(48, 0.75, "scaled by 1.5", 0, trials=200) > 0.95
    assert sim.rate(48, 0.0, "scaled by 1.5", 0, trials=200) < 0.05
    assert sim.rate(30, 0.45, "unscaled", 0, trials=300) > sim.rate(30, 0.45, "scaled by 1.5", 0, trials=300)


def test_dont_know_lowers_the_chance_of_finding_an_advantage():
    """Fewer known picks, noisier titles. 500 made-up tests each: a standard error of about 0.02."""
    with_all = sim.rate(30, 0.45, "scaled by 1.5", 0, trials=500)
    assert sim.rate(30, 0.45, "scaled by 1.5", 0.4, trials=500) < with_all - 0.1


def test_the_table_puts_every_cell_in_its_place(monkeypatch):
    """The made-up share of a cell: its titles and advantage, plus 1 if unscaled and 2 if picks are unknown."""
    def rate(n, g, name, unknown, trials):
        return (n + g + 0.01) / 100 + (name == "unscaled") + 2 * (unknown == 0.4)  # 0.01: no half to round

    monkeypatch.setattr(sim, "rate", rate)
    out = sim.table(trials=7).splitlines()
    head = "| Usable titles | No advantage | 0.3 better | 0.45 better | 0.6 better | 0.75 better |"
    assert out.count(head) == 4 and out.count("|---|---|---|---|---|---|") == 4
    at = [i for i, line in enumerate(out) if line == head]
    assert all(out[i - 1] == "" == out[i - 3] for i in at)  # pasted into markdown, a table needs the blank line
    assert [out[i + 2].split(" | ")[1] for i in at] == ["15.0%", "115.0%", "215.0%", "315.0%"]
    assert out[at[0] + 2] == "| 15 | 15.0% | 15.3% | 15.5% | 15.6% | 15.8% |"
    assert out[at[0] + 6] == "| 48 | 48.0% | 48.3% | 48.5% | 48.6% | 48.8% |"
    assert out[at[3] + 4] == "| 30 | 330.0% | 330.3% | 330.5% | 330.6% | 330.8% |"
    scaled = "Noise scaled by 1.5: 1.05 per rating, 0.45 method by title; a rival averages 1.15. "
    unscaled = "Noise unscaled: 0.7 per rating, 0.3 method by title; a rival averages 1.10. "
    tail = ' "Don\'t know". 7 made-up tests per cell, seed 0.'
    assert [out[i - 2] for i in at] == [scaled + "0%" + tail, unscaled + "0%" + tail, scaled + "40%" + tail,
                                        unscaled + "40%" + tail]
