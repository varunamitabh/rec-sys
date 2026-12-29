"""The shared filter (PLAN 1.5): what counts as the same story, what `linked()` means, and what the filter must not
depend on. Expected values come from the titles and their Wikidata facts, never from any method's picks."""
import itertools, json, sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
import build_test, recommend  # noqa: E402


@pytest.fixture(scope="module")
def cat():
    return recommend.Catalogue.load()


def same(cat, a, b):
    x, y = cat.ix[a], cat.ix[b]
    assert cat.same_story(x, y) == cat.same_story(y, x), (a, b)
    return cat.same_story(x, y)


def row(medium, title, qid=None, **facts):
    return {"id": f"{medium}:{title}", "medium": medium, "title": title, "qid": qid or f"Q-{medium}-{title}",
            "page": title, "facts": facts}


def joined(*rows):
    return recommend.Catalogue(list(rows)).same_story(0, 1)


# ---- Wikidata "series" that are lists ----
# 23 films and 5 films, all different stories, that Wikidata puts in one "series" because a list names them.
BBC = ["No Country for Old Men", "There Will Be Blood", "The Assassination of Jesse James by the Coward Robert Ford",
       "Crouching Tiger, Hidden Dragon", "Pan's Labyrinth", "Her (2013 film)", "Eternal Sunshine of the Spotless Mind",
       "Inception", "Memento (film)", "Children of Men", "Mad Max: Fury Road", "WALL-E", "Spirited Away",
       "The Dark Knight", "Oldboy (2003 film)", "Zodiac (film)", "In the Mood for Love", "Lost in Translation (film)",
       "The Social Network", "The Grand Budapest Hotel", "Amélie", "City of God (2002 film)", "A Separation"]
GHIBLI = ["Princess Mononoke", "Spirited Away", "Howl's Moving Castle (film)", "My Neighbor Totoro",
          "Grave of the Fireflies"]


@pytest.mark.parametrize("item, films", [("Q26705935", BBC), ("Q104830727", GHIBLI)], ids=["BBC list", "studio list"])
def test_films_that_only_share_a_list_are_different_stories(cat, item, films):
    ids = [f"movie:{f}" for f in films]
    assert all(item in cat.rows[cat.ix[i]]["facts"]["series"] for i in ids)  # the list is still in the facts
    assert [(a, b) for a, b in itertools.combinations(ids, 2) if same(cat, a, b)] == []


def test_a_list_does_not_hide_a_real_link():
    """Catches the two titles being dropped from every comparison, not only the list item."""
    a, b = (row("movie", t, series=["Q26705935", "Q1"]) for t in ("Alder", "Birch"))
    assert joined(a, b)


# ---- shared Wikidata items. The titles' names never match, so only the facts can join them ----
FIELDS = ["franchise", "universe", "based_on", "series"]


@pytest.mark.parametrize("one, other", itertools.combinations_with_replacement(FIELDS, 2))
def test_a_shared_item_joins_two_titles_whichever_field_holds_it(one, other):
    """Q1 is a franchise, universe, series, or a third item both are based on. It is the middle of three values, so
    reading only the first or the last one misses it."""
    a = row("movie", "Alder", **{one: ["Q-a", "Q1", "Q-c"]})
    b = row("book", "Birch", **{other: ["Q-b", "Q1", "Q-d"]})
    assert joined(a, b) and joined(b, a)


@pytest.mark.parametrize("field", FIELDS)
def test_a_title_that_another_title_names_is_the_same_story(field):
    a = row("movie", "Alder", "QA", **{field: ["Q-a", "QB", "Q-c"]})
    b = row("book", "Birch", "QB")
    assert joined(a, b) and joined(b, a)


def test_genre_creator_and_inspiration_do_not_make_one_story():
    """Both have every field, with different items in the four that join."""
    shared = dict(genre=["Q1"], creator=["Q2"])
    a = row("movie", "Alder", "QA", **shared, inspired_by=["Q3", "QB"], **{f: [f"Q-a-{f}"] for f in FIELDS})
    b = row("book", "Birch", "QB", **shared, inspired_by=["Q3"], **{f: [f"Q-b-{f}"] for f in FIELDS})
    assert not joined(a, b) and not joined(b, a)


@pytest.mark.parametrize("item", ["Q26705935", "Q104830727"])
@pytest.mark.parametrize("field", ["franchise", "universe", "based_on"])
def test_a_list_is_not_a_story_under_any_field(item, field):
    a, b = (row("movie", t, **{field: [item]}) for t in ("Alder", "Birch"))
    assert not joined(a, b)


# ---- the name rule ----
@pytest.mark.parametrize("a, b", [
    ("tv:Gravity Falls", "movie:Gravity (2013 film)"),
    ("tv:Kingdom (South Korean TV series)", "movie:Kingdom of Heaven (film)"),
    ("tv:Kingdom (South Korean TV series)", "game:Kingdom Come: Deliverance"),
    ("movie:Seven Samurai", "movie:Seven (1995 film)"),
])
def test_a_title_that_only_starts_with_another_title_is_not_the_same_story(cat, a, b):
    assert not same(cat, a, b)


@pytest.mark.parametrize("a, b", [  # none of these pairs shares a Wikidata item: the name is all that joins them
    ("book:Mahabharata", "tv:Mahabharat (1988 TV series)"),
    ("book:The Lord of the Rings", "movie:The Lord of the Rings: The Fellowship of the Ring"),
    ("movie:Spider-Man: Into the Spider-Verse", "game:Spider-Man (2018 video game)"),
])
def test_names_alone_still_join_these(cat, a, b):
    assert same(cat, a, b)


@pytest.mark.parametrize("a, b, one_story", [
    ("Harbour", "Harbour", True),
    ("Harbour", "Harbour: The Return", True),
    ("The Long Harbour", "The Long Harbour: Part Two", True),
    ("Harbour", "Harbour Lights", False),
    ("Harbour", "Harbour of the North", False),
    ("Harbour", "Harbour Come: Home", False),           # a colon further on doesn't make "Harbour" the main title
    ("Harbour", "The Return: Harbour", False),          # the subtitle is not the main title
    ("Harbour: Dawn", "Harbour: Dusk", False),          # two subtitles: only Wikidata can say
    ("Harbour", "New Harbour: Dawn", False),            # the whole main title, not its end
    ("Harbour Lights", "Harbour: Dawn", False),         # nor only its start
    ("Harbour", "Harbour: Dawn: Part Two", True),       # the main title ends at the first colon
    ("Harbour", "HARBOUR!", True),                      # case and punctuation don't count
    ("Tide", "Tide: Ebb", False),                       # 4 letters: too short to be told from a coincidence
    ("Tides", "Tides: Ebb", True),                      # 5 letters: long enough before a colon
    ("Harbour", "Harbours", False),                     # 7 letters: too short for the trailing-letter rule
    ("Harbour!", "Harbours", False),                    # punctuation doesn't make it 8
    ("Moorland", "Moorlands", True),                    # 8 letters and 1 more, as Mahabharat / Mahabharata
    ("Moorland", "Moorlandia", False),                  # 2 more
    ("Saltmarsh", "Saltmarsha", True),
    ("Saltmarsh", "Saltmarshes", False),
    ("Moorland", "Emoorland", False),                   # the extra letter has to trail
    ("Moorland", "Woodlands", False),                   # and the rest has to match
    ("Harbour", "Harbour:Dawn", True),                  # no space needed after the colon
    ("Tide", "Tide!: Ebb", False),                      # nor does punctuation make it 5
    ("Salt & Marsh", "Salt, Marsh", True),              # any run of punctuation is one break between words
    ("Salt Marsh", "Saltmarsh", False),                 # but the break counts
    ("Harbour 2", "Harbour 3", False),                  # so do digits
    ("\u041c\u043e\u0440\u0435", "\u041b\u0435\u0441", False),  # and letters that aren't Latin (two Russian words)
])
@pytest.mark.parametrize("one, other", [("tv", "book"), ("game", "game")], ids=["two media", "one medium"])
def test_the_name_rule(a, b, one_story, one, other):
    x, y = row(one, a, "QA"), row(other, b, "QB")  # two items, so that only the names can join them
    assert joined(x, y) == one_story
    assert joined(y, x) == one_story


# ---- the list of what Wikidata misses ----
@pytest.mark.parametrize("other", ["book:The Hobbit", "book:The Silmarillion",
                                   "tv:The Lord of the Rings: The Rings of Power"])
def test_the_fellowship_film_is_middle_earth(cat, other):
    assert same(cat, "movie:The Lord of the Rings: The Fellowship of the Ring", other)


ROWS = [row("movie", "Alder"), row("book", "Birch"), row("tv", "Cedar"), row("game", "Dogwood")]
A, B, C, D = (r["id"] for r in ROWS)


@pytest.fixture
def listed(monkeypatch, tmp_path):
    """Catalogue.load() on a made-up data folder with the given text as same_story.json."""
    monkeypatch.setattr(recommend, "DATA", tmp_path)
    (tmp_path / "catalogue.json").write_text(json.dumps(ROWS))

    def load(groups):
        (tmp_path / "same_story.json").write_text(groups if isinstance(groups, str) else json.dumps(groups))
        return recommend.Catalogue.load()

    return load


def test_every_two_titles_of_a_group_are_joined_and_groups_do_not_chain(listed):
    got = listed([{"ids": [A, B, C], "why": "one story"}, {"ids": [C, D], "why": "another"}])
    pairs = [(a, b) for a, b in itertools.combinations([A, B, C, D], 2) if same(got, a, b)]
    assert pairs == [(A, B), (A, C), (B, C), (C, D)]


def test_an_empty_list_joins_nothing(listed):
    got = listed([])
    assert not same(got, A, B)


@pytest.mark.parametrize("groups, message", [
    ([{"ids": ["book:Nowhere", A, B], "why": "w"}], "book:Nowhere"),
    ([{"ids": [A, "book:Nowhere", B], "why": "w"}], "book:Nowhere"),
    ([{"ids": [A, B, "book:Nowhere"], "why": "w"}], "book:Nowhere"),
    ([{"ids": [A, B], "why": "w"}, {"ids": [C, "book:Nowhere"], "why": "w"}], "book:Nowhere"),
    ([{"ids": [A, B]}], "reason in why"),
    ([{"ids": [A, B], "why": "  "}], "reason in why"),
    ([{"ids": [A, B], "why": 1}], "reason in why"),
    ([{"ids": [A], "why": "w"}], "two or more"),
    ([{"ids": [A, A], "why": "w"}], "two or more"),
    ([{"ids": A, "why": "w"}], "two or more"),
    ([{"ids": "xy", "why": "w"}], "two or more"),
    ([{"ids": [A, A, B], "why": "w"}], "two or more"),
    ([{"ids": [A, 2], "why": "w"}], "two or more"),
    ([{"why": "w"}], "two or more"),
    ([{"ids": {A: 1, B: 2}, "why": "w"}], "two or more"),
    ([{"ids": [A, B], "why": "w"}, {"ids": [C], "why": "w"}], "two or more"),
    ([{"ids": [A, B], "why": "w", "also": [C]}], "also"),
    ([[A, B]], "a group is"),
    ([[]], "a group is"),
    ([["ids", "why"]], "a group is"),
    ({"ids": [A, B], "why": "w"}, "list of groups"),
    ({}, "list of groups"),
    ("[{", "same_story.json"),
], ids=["unknown id first", "unknown id in the middle", "unknown id last", "unknown id in the second group", "no reason", "blank reason", "reason not text", "one title", "same title twice",
        "ids not a list", "ids two letters", "one title repeated beside another", "id not text", "no ids", "ids an object", "second group bad", "extra key",
        "group not an object", "group an empty list", "group a list of key names", "not a list", "an empty object", "not JSON"])
def test_a_bad_list_stops_the_run_and_names_the_fault(listed, groups, message):
    with pytest.raises(ValueError, match=message) as stop:
        listed(groups)
    assert "same_story.json" in str(stop.value)


def test_a_missing_list_stops_the_run(listed):
    with pytest.raises(FileNotFoundError, match="same_story.json"):
        recommend.Catalogue.load()


# ---- left alone on purpose (PLAN 1.5) ----
@pytest.mark.parametrize("a, b", [
    ("game:Spec Ops: The Line", "book:Heart of Darkness"),
    ("game:S.T.A.L.K.E.R.: Shadow of Chernobyl", "book:Roadside Picnic"),
    ("tv:Castlevania (TV series)", "book:Dracula"),
    ("game:Castlevania: Symphony of the Night", "movie:Bram Stoker's Dracula (1992 film)"),
    ("tv:Penny Dreadful (TV series)", "book:Dracula"),
])
def test_loose_inspirations_are_not_repeats(cat, a, b):
    assert not same(cat, a, b)


def test_a_shared_studio_links_two_games_but_does_not_make_them_one_story(cat):
    a, b = cat.ix["game:Dark Souls"], cat.ix["game:Bloodborne"]
    assert cat.linked(a, b) and not cat.same_story(a, b)


def test_the_fixed_picks_are_not_filtered_to_one_per_franchise(monkeypatch):
    rows = [row("movie", t, series=["Q1"]) if t == "Start" else row("book", t, series=["Q1"])
            for t in ("Start", "Saga One", "Saga Two")]  # repeats of each other and of the start
    fixed = [rows[1]["id"], rows[2]["id"]]
    monkeypatch.setattr(recommend, "chatbot_picks", lambda cat: {rows[0]["id"]: {"book": fixed}})
    assert recommend.systems(recommend.Catalogue(rows))["chatbot"](rows[0]["id"], "book") == fixed


# ---- rank(), linked(), the pool and the weights ----
def test_one_title_per_franchise():
    """A repeat of any earlier pick is skipped, not only of the first or the last one."""
    rows = [row("movie", "Start"), row("book", "Saga One", series=["Q1"]), row("book", "Tale One", series=["Q2"]),
            row("book", "Saga Two", series=["Q1"]), row("book", "Tale Two", series=["Q2"]), row("book", "Alone")]
    cat = recommend.Catalogue(rows)
    cat.profile = np.array([[0, 5, 4, 3, 2, 1]] * 6)  # made-up scores in place of the computed table
    assert cat.rank("profile", "movie:Start", "book", 3) == ["book:Saga One", "book:Tale One", "book:Alone"]


@pytest.mark.parametrize("method", ["profile", "text", "genre", "embedding"])  # not chatbot: its picks are fixed
def test_every_computed_method_goes_through_the_shared_filter(monkeypatch, method):
    """I5. The three best scores are a repeat of the start's story and two titles of one franchise, so each method has
    to skip the repeat and take only one of the two. Only this method's table is there to be read."""
    rows = [row("movie", "Start", series=["Q1"]), row("book", "Again", series=["Q1"]),
            row("book", "Saga One", series=["Q2"]), row("book", "Saga Two", series=["Q2"]),
            row("book", "Alone"), row("book", "Spare")]
    cat = recommend.Catalogue(rows)
    setattr(cat, method, np.array([[0, 9, 8, 7, 6, 5]] * 6))  # made-up scores in place of the computed table
    monkeypatch.setattr(recommend, "chatbot_picks", lambda cat: {})
    assert recommend.systems(cat)[method]("movie:Start", "book") == ["book:Saga One", "book:Alone"]


def test_a_pick_is_two_titles_of_the_asked_medium_that_are_not_the_start_again():
    """The start, a title of another medium and a repeat of the start all score highest, so each has to be skipped."""
    rows = [row("movie", "Start", series=["Q1"]), row("movie", "Other"), row("book", "Again", series=["Q1"]),
            row("book", "First"), row("book", "Second"), row("book", "Third")]
    cat = recommend.Catalogue(rows)
    cat.profile = np.array([[9, 8, 7, 3, 2, 1]] * 6)
    assert cat.rank("profile", "movie:Start", "book") == ["book:First", "book:Second"]
    assert cat.rank("profile", "movie:Start", "movie") == ["movie:Other"]


def test_equal_scores_are_picked_in_catalogue_order():
    """Repeatability (ENGINEERING 5). Forty titles, because an unstable sort can keep a short tie in order."""
    cat = recommend.Catalogue([row("movie", "Start")] + [row("book", f"Tale {n}") for n in range(40)])
    cat.profile = np.array([[n % 3 for n in range(41)]] * 41)  # three levels, so there are many ties
    assert cat.rank("profile", "movie:Start", "book", 5) == [f"book:Tale {n}" for n in (1, 4, 7, 10, 13)]


@pytest.mark.parametrize("a, b, linked", [
    ({"inspired_by": ["QB"]}, {}, True),
    ({}, {"inspired_by": ["QA"]}, True),
    ({"creator": ["Q7", "Q8"]}, {"creator": ["Q8"]}, True),
    ({"creator": ["Q7"]}, {"creator": ["Q8"]}, False),
    ({"inspired_by": ["QZ"]}, {"inspired_by": ["QZ"]}, False),
    ({}, {}, False),
    ({"franchise": ["Q1"]}, {"franchise": ["Q1"]}, False),
    ({"inspired_by": ["QZ", "QB"]}, {}, True),
    ({}, {"inspired_by": ["QZ", "QA"]}, True),
    ({"creator": ["Q7", "Q8"]}, {"creator": ["Q9", "Q8"]}, True),
], ids=["a inspired by b", "b inspired by a", "shared creator", "other creators", "same inspiration", "no facts",
        "same franchise", "a's second inspiration", "b's second inspiration", "second creator of both"])
def test_linked(a, b, linked):
    cat = recommend.Catalogue([row("movie", "Alder", "QA", **a), row("book", "Birch", "QB", **b)])
    assert cat.linked(0, 1) == cat.linked(1, 0) == linked


METHODS = ["profile", "text", "genre", "chatbot", "embedding"]


def test_the_page_depends_only_on_which_titles_were_pooled(monkeypatch):
    """Which method chose a title, and how many did, must not change the page (I1). Titles and picks are made up."""
    rows = [row("movie", "Start")] + [row(m, f"{m} {n}") for m in ("tv", "book", "game") for n in range(10)]
    cat = recommend.Catalogue(rows)
    monkeypatch.setattr(recommend, "chatbot_picks", lambda cat: {})
    assert sorted(recommend.systems(cat)) == sorted(METHODS)  # a new method has to join this test
    monkeypatch.setattr(build_test, "chatbot_picks", lambda cat: {"movie:Start": {}})

    def page(*pairs):
        picks = {name: (lambda s, m, pair=pair: [f"{m}:{m} {n}" for n in pair])
                 for name, pair in zip(METHODS, pairs, strict=True)}
        monkeypatch.setattr(build_test, "systems", lambda cat: picks)
        return build_test.build(cat, {r["id"]: "Made up." for r in rows})[0]

    def pooled(screens):
        return [len({i["id"] for i in g["items"]}) for g in screens[0]["groups"]]

    # Every method takes every pair of titles in turn, so one that was put first or last would move the page.
    pairs = [(0, 1), (2, 3), (4, 5), (6, 7), (8, 9)]
    first = page(*pairs)
    assert pooled(first) == [10, 10, 10]
    for k in range(1, 5):
        assert page(*pairs[k:], *pairs[:k]) == first, k
    # The same six titles, but other ones are now the titles that three methods chose.
    voted = page((0, 1), (2, 3), (4, 5), (0, 1), (0, 1))
    assert pooled(voted) == [6, 6, 6]
    assert page((4, 5), (0, 1), (2, 3), (4, 5), (4, 5)) == voted


def test_the_weights_are_frozen():
    """D-05: set before any output was seen. A change needs the user and new starting titles (I3)."""
    assert recommend.WEIGHTS == {"themes": 0.45, "tones": 0.20, "worlds": 0.15, "shapes": 0.12, "scale": 0.08}
    assert recommend.ORDER == [1.0, 0.85, 0.7, 0.55, 0.4]
    assert recommend.LINK_BONUS == 0.08
    assert (recommend.CAST_BONUS, recommend.CAST_CAP, recommend.PEOPLE_CAP) == (0.02, 0.04, 0.10)  # D-15


def tagged(medium, name, themes, tone, world, shape, scale, **facts):
    profile = dict(themes=themes, tones=[tone], worlds=[world], shapes=[shape], scale=scale)
    return row(medium, name, **facts) | {"profile": profile}


def test_the_profile_score_uses_the_weights_the_theme_order_and_the_link_bonus():
    """Each part joins its own pair, so each weight shows by itself. Every tag of a title is equally common here,
    so how rare a tag is cancels out of the cosine and only the order of the tags is left.

    Themes, Alder and Birch: the same six in reverse order, weighted 1, .85, .7, .55, .4 and .4 again for the sixth.
        dot    = 1*.4 + .85*.4 + .7*.55 + .55*.7 + .4*.85 + .4*1 = 2.25
        length = 1 + .7225 + .49 + .3025 + .16 + .16 = 2.835 (squared, the same for both)
        cosine = 2.25 / 2.835 = 50/63, so themes give .45 * 50/63 = 5/14
    Tones join Cedar and Dogwood (.20), worlds Alder and Cedar (.15), shapes Birch and Dogwood (.12).
    Scales 1, 4, 2, 4 give 1 - difference/3, times .08. Alder and Dogwood share a creator: .08 more."""
    six = ["t1", "t2", "t3", "t4", "t5", "t6"]
    cat = recommend.Catalogue([
        tagged("movie", "Alder", six, "dry", "court", "quest", 1, creator=["Q9"]),
        tagged("book", "Birch", six[::-1], "wry", "sea", "siege", 4),
        tagged("tv", "Cedar", ["exile"], "warm", "court", "heist", 2),
        tagged("game", "Dogwood", ["duty"], "warm", "space", "siege", 4, creator=["Q9"]),
    ])
    ab = 5 / 14                # themes; scales 3 apart
    ac = .15 + .08 * 2 / 3     # world; scales 1 apart
    ad = .08                   # nothing but the link; scales 3 apart
    bc = .08 / 3               # nothing; scales 2 apart
    bd = .12 + .08             # shape; same scale
    cd = .20 + .08 / 3         # tone; scales 2 apart
    want = [[1, ab, ac, ad],   # a title with itself: .45 + .20 + .15 + .12 + .08
            [ab, 1, bc, bd],
            [ac, bc, 1, cd],
            [ad, bd, cd, 1]]
    assert cat.profile == pytest.approx(np.array(want))
