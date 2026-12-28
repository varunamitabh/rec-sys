"""Shared people (PLAN 1.7, D-15): who counts, how much, and what a reason says. Made-up titles and people; offline."""
import io, json, runpy, shutil, sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
import catalogue, recommend, test_catalogue  # noqa: E402
from test_catalogue import build, untouched  # noqa: E402

made = test_catalogue.made  # the made-up data folder, with its stand-in for the names requests
REAL_CALL = catalogue.call  # before any test replaces it


def title(medium, name, qid=None, names=None, **facts):
    profile = dict(themes=["power"], tones=["epic"], worlds=["court"], shapes=["quest"], scale=2)
    return {"id": f"{medium}:{name}", "medium": medium, "title": name, "qid": qid or f"Q-{name}", "page": name,
            "profile": profile, "facts": facts, "names": names or {}}


def added(a, b, turn=1):
    """What shared people add to the profile score of two made-up titles with these facts. `turn=-1` lists them the
    other way round, so the pair is compared from the other side."""
    def table(x, y):
        rows = [title("movie", "Alder", "QA", **x), title("book", "Birch", "QB", **y)]
        return recommend.Catalogue(rows[::turn]).profile

    got = table(a, b) - table({}, {})
    assert got[0, 0] == got[1, 1] == 0  # nothing is added to a title's match with itself
    assert got[0, 1] == pytest.approx(got[1, 0], abs=1e-12)
    return got[0, 1]


@pytest.mark.parametrize("want, a, b", [
    (0.08, {"creator": ["Q1"]}, {"creator": ["Q1"]}),
    (0.08, {"writer": ["Q1"]}, {"writer": ["Q1"]}),
    (0.08, {"creator": ["Q1"]}, {"writer": ["Q1"]}),                      # an author who also wrote the screenplay
    (0.08, {"creator": ["Q1", "Q2"]}, {"writer": ["Q2"], "creator": ["Q1"]}),  # once, however many
    (0.08, {"inspired_by": ["QB"]}, {}),
    (0.08, {}, {"inspired_by": ["QA"]}),
    (0.08, {"inspired_by": ["QB"], "creator": ["Q1"]}, {"creator": ["Q1"]}),   # one maker bonus, not two
    (0.02, {"cast": ["Q1", "Q2"]}, {"cast": ["Q2", "Q3"]}),
    (0.04, {"cast": ["Q1", "Q2"]}, {"cast": ["Q2", "Q1"]}),
    (0.04, {"cast": ["Q1", "Q2", "Q3"]}, {"cast": ["Q1", "Q2", "Q3"]}),
    (0.10, {"creator": ["Q9"], "cast": ["Q1"]}, {"creator": ["Q9"], "cast": ["Q1"]}),
    (0.10, {"creator": ["Q9"], "cast": ["Q1", "Q2"]}, {"creator": ["Q9"], "cast": ["Q1", "Q2"]}),
    (0.10, {"creator": ["Q9"], "cast": ["Q1", "Q2", "Q3"]}, {"creator": ["Q9"], "cast": ["Q1", "Q2", "Q3"]}),
    (0.10, {"inspired_by": ["QB"], "cast": ["Q1", "Q2"]}, {"cast": ["Q1", "Q2"]}),
    (0.0, {"cast": ["Q1"]}, {"creator": ["Q1"]}),                          # acted in one, directed the other
    (0.0, {"cast": ["Q1"]}, {"writer": ["Q1"]}),
    (0.08, {"creator": ["Q1"], "cast": ["Q1"]}, {"creator": ["Q1"], "cast": ["Q1"]}),  # counted as maker only
    (0.08, {"writer": ["Q1"], "cast": ["Q1"]}, {"writer": ["Q1"], "cast": ["Q1"]}),
    (0.10, {"creator": ["Q1"], "cast": ["Q1", "Q2"]}, {"creator": ["Q1"], "cast": ["Q1", "Q2"]}),
    (0.02, {"creator": ["Q1"], "cast": ["Q1"]}, {"cast": ["Q1"]}),          # made only one of them: a shared performer
    (0.0, {"creator": [], "writer": [], "cast": []}, {"creator": [], "writer": [], "cast": []}),
    (0.0, {"cast": ["Q1"]}, {"cast": []}),
    (0.0, {}, {}),
])
def test_what_shared_people_add(want, a, b):
    assert added(a, b) == pytest.approx(want, abs=1e-12)
    assert added(a, b, turn=-1) == pytest.approx(want, abs=1e-12)


def test_the_bonus_goes_to_each_pair_by_its_own_people():
    """Catches the bonus landing on the wrong cell, or one pair's people counting for another."""
    facts = [{"creator": ["Q9"]}, {"cast": ["Q1"]}, {"creator": ["Q9"], "cast": ["Q1"]}]
    rows = [title("movie", f"T{n}", **f) for n, f in enumerate(facts)]
    plain = [title("movie", f"T{n}") for n in range(3)]
    got = recommend.Catalogue(rows).profile - recommend.Catalogue(plain).profile
    assert got == pytest.approx(np.array([[0, 0, .08], [0, 0, .02], [.08, .02, 0]]), abs=1e-12)


# ---- reasons ----
PEOPLE = ["Q1", "Q2", "Q3", "Q4", "Q5", "Q6", "Q7", "Q8"]
NAMES = dict(zip(PEOPLE, ["Hale", "Gray", "Frost", "Ember", "Dunn", "Cole", "Birk", "Ash"], strict=True))


def pair(a, b):
    names = {**NAMES, "Q20": "Only Alder", "Q21": "Only Birch", "Q22": "Only Alder's actor", "Q23": "Only Birch's actor"}
    return recommend.Catalogue([title("movie", "Alder", "QA", names, **a), title("book", "Birch", "QB", names, **b)])


def reason(cat, a="movie:Alder", b="book:Birch"):
    w = cat.why(a, b)
    assert {k: w[k] for k in ("inspired", "makers", "cast")} == {
        k: cat.why(b, a)[k] for k in ("inspired", "makers", "cast")}
    return w["inspired"], w["makers"], w["cast"]


def test_a_reason_names_only_shared_people_and_says_who_made_it():
    """Names come out in name order whatever order Wikidata or a set has them in. Eight of them, so that the order of a
    set is very unlikely to be the right one by chance."""
    makers, cast = PEOPLE[:4], PEOPLE[4:]
    cat = pair({"creator": makers[:2] + ["Q20"], "writer": makers[2:], "cast": cast + ["Q22"]},
               {"writer": makers + ["Q21"], "cast": ["Q23"] + cast[::-1]})
    assert reason(cat) == (False, ["Ember", "Frost", "Gray", "Hale"], ["Ash", "Birk", "Cole", "Dunn"])
    cat = pair({"creator": PEOPLE}, {"creator": PEOPLE[::-1]})
    assert reason(cat)[1] == sorted(NAMES.values())
    assert reason(pair({"cast": PEOPLE}, {"cast": PEOPLE}))[2] == sorted(NAMES.values())


def test_an_inspiration_is_told_apart_from_a_shared_maker():
    assert reason(pair({"inspired_by": ["QB"]}, {})) == (True, [], [])
    assert reason(pair({}, {"inspired_by": ["QA"]})) == (True, [], [])
    assert reason(pair({"creator": ["Q1"]}, {"creator": ["Q1"]})) == (False, ["Hale"], [])
    assert reason(pair({"creator": ["Q1"], "inspired_by": ["QB"]}, {"creator": ["Q1"]})) == (True, ["Hale"], [])


def test_a_maker_who_performs_in_both_is_named_once():
    cat = pair({"creator": ["Q1"], "cast": ["Q1", "Q2"]}, {"writer": ["Q1"], "cast": ["Q2", "Q1"]})
    assert reason(cat) == (False, ["Hale"], ["Gray"])


def test_a_reason_without_people_needs_no_names():
    cat = recommend.Catalogue([{k: v for k, v in title("movie", n).items() if k != "names"} for n in ("Alder", "Birch")])
    w = cat.why("movie:Alder", "movie:Birch")
    assert (w["inspired"], w["makers"], w["cast"], w["themes"]) == (False, [], [], ["power"])


@pytest.mark.parametrize("a, b, said", [
    ({"creator": ["Q1"], "cast": ["Q5", "Q6"]}, {"creator": ["Q1"], "cast": ["Q5", "Q6"]},
     "power, epic, court; made by: Hale; performing in both: Cole, Dunn"),
    ({"inspired_by": ["QB"]}, {}, "power, epic, court; one directly inspired the other"),
    ({}, {}, "power, epic, court"),
    ({"creator": ["Q1", "Q2"]}, {"creator": ["Q2", "Q1"]}, "power, epic, court; made by: Gray, Hale"),
])
def test_the_command_line_prints_the_people(tmp_path, monkeypatch, capsys, a, b, said):
    (tmp_path / "src").mkdir()
    (tmp_path / "data").mkdir()
    shutil.copy(ROOT / "src" / "recommend.py", tmp_path / "src")
    rows = [title("movie", "Alder", "QA", NAMES, **a), title("book", "Birch", "QB", NAMES, **b)]
    (tmp_path / "data" / "catalogue.json").write_text(json.dumps(rows))
    (tmp_path / "data" / "same_story.json").write_text("[]")
    monkeypatch.setattr(sys, "argv", ["recommend.py", "alder"])
    runpy.run_path(str(tmp_path / "src" / "recommend.py"), run_name="__main__")
    assert f"  {'book:Birch':58} {said}\n" in capsys.readouterr().out


def test_a_reason_with_no_shared_tags_has_no_stray_separator(tmp_path, monkeypatch, capsys):
    (tmp_path / "src").mkdir()
    (tmp_path / "data").mkdir()
    shutil.copy(ROOT / "src" / "recommend.py", tmp_path / "src")
    rows = [title("movie", "Alder", "QA", NAMES, cast=["Q1"]), title("book", "Birch", "QB", NAMES, cast=["Q1"])]
    rows[1]["profile"] = dict(themes=["exile"], tones=["dry"], worlds=["sea"], shapes=["siege"], scale=2)
    (tmp_path / "data" / "catalogue.json").write_text(json.dumps(rows))
    (tmp_path / "data" / "same_story.json").write_text("[]")
    monkeypatch.setattr(sys, "argv", ["recommend.py", "alder"])
    runpy.run_path(str(tmp_path / "src" / "recommend.py"), run_name="__main__")
    assert f"  {'book:Birch':58} performing in both: Hale\n" in capsys.readouterr().out


@pytest.mark.parametrize("role", ["creator", "writer", "cast"])
def test_a_shared_person_without_a_name_stops_a_reason(role):
    """A catalogue out of step with its names must stop: not show "Q2", and not leave the person out (I7)."""
    rows = [title("movie", n, names={"Q1": "Hale"}, **{role: ["Q1", "Q2"]}) for n in ("Alder", "Birch")]
    with pytest.raises(KeyError, match="Q2"):
        recommend.Catalogue(rows).why("movie:Alder", "movie:Birch")


# ---- what the catalogue stores ----
def people(made, medium, name, **claims):
    kinds = {"tv": "Qtv", "movie": "Qfilm", "book": "Qbook", "game": "Qgame"}
    made.title(medium, name, [kinds[medium]], claims=claims)


def facts(rows, medium, name):
    return rows[f"{medium}:{name}"]["facts"]


def ids(first, last):
    return [f"Q{n}" for n in range(first, last + 1)]


@pytest.mark.parametrize("listed, spoken, want", [
    (ids(101, 111), [], ids(101, 110)),                          # the 10th counts, the 11th doesn't
    (ids(101, 108), ids(201, 205), ids(101, 108) + ["Q201", "Q202"]),  # the boundary falls between the two lists
    (ids(101, 108), ["Q108", "Q101", "Q201", "Q202", "Q203"], ids(101, 108) + ["Q201", "Q202"]),  # one place each
    (["Q101", "Q101"] + ids(102, 111), [], ids(101, 110)),       # listed twice in one list
    (["Q109", "Q103"], ["Q105", "Q101"], ["Q109", "Q103", "Q105", "Q101"]),  # Wikidata's order, P161 first
    ([], ["Q201"], ["Q201"]),
    ([], [], []),
])
def test_the_cast_is_the_first_ten_different_people(made, listed, spoken, want):
    people(made, "movie", "Harbour", P161=listed, P725=spoken)
    problems, rows = build(made)
    assert problems == [] and facts(rows, "movie", "Harbour")["cast"] == want


def test_screenwriters_count_everywhere_but_tv_directors_still_do_not(made):
    for m in ("tv", "movie", "book", "game"):
        people(made, m, f"The {m}", P58=["Qwriter"], P57=["Qdirector"])
    problems, rows = build(made)
    assert problems == []
    assert [facts(rows, m, f"The {m}")["writer"] for m in ("tv", "movie", "book", "game")] == [["Qwriter"]] * 4
    assert facts(rows, "tv", "The tv")["creator"] == []
    assert facts(rows, "movie", "The movie")["creator"] == ["Qdirector"]


def test_statements_wikidata_marks_as_wrong_give_no_writer_or_performer(made):
    """A deprecated statement is one Wikidata keeps but says is wrong, so no reason may rest on it (I7). `creator` is
    read as it was before this step."""
    listed = [("Q101", "deprecated"), ("Q102", "preferred"), "Q103"]
    people(made, "movie", "Harbour", P58=listed, P161=listed, P725=[("Q201", "deprecated")], P170=listed)
    _, rows = build(made)
    f = facts(rows, "movie", "Harbour")
    assert (f["writer"], f["cast"], f["creator"]) == (["Q102", "Q103"], ["Q102", "Q103"], ["Q101", "Q102", "Q103"])


@pytest.mark.parametrize("prop, fact", [
    ("P50", "creator"), ("P57", "creator"), ("P178", "creator"), ("P170", "creator"), ("P144", "based_on"),
    ("P8345", "franchise"), ("P1434", "universe"), ("P941", "inspired_by"), ("P179", "series"), ("P136", "genre"),
])
def test_only_writers_and_performers_skip_deprecated_statements(made, prop, fact):
    """The other facts were read with every statement before people were added, and still are."""
    people(made, "movie", "Harbour", **{prop: [("Qfilm", "deprecated")]})  # a labelled id, which genres need
    _, rows = build(made)
    assert facts(rows, "movie", "Harbour")[fact] == ["Qfilm"]


def test_a_deprecated_type_statement_is_still_read(made):
    """Only writers and performers skip them: the type check sees every statement, as before people were added."""
    people(made, "movie", "Harbour", P31=[("Qfilm", "deprecated"), "Qanimefilm"])
    problems, rows = build(made)
    assert problems == [] and rows["movie:Harbour"]["kinds"] == ["film", "anime film"]


def test_names_are_asked_only_for_people_two_titles_share_in_the_same_kind_of_work(made):
    people(made, "movie", "Harbour", P170=["Qstudio"], P57=["Qboth"], P58=["Qscribe", "Qscribe"],
           P161=["Qactor", "Qcross", "Qonly", "Qonly"] + ids(101, 108), P725=["Qlate"])
    people(made, "book", "Quay", P50=["Qcross", "Qscribe"])
    people(made, "game", "Pier", P178=["Qstudio"], P725=["Qactor", "Qboth", "Qlate"])
    problems, rows = build(made)
    assert problems == []
    assert made.asked == [["Qactor", "Qscribe", "Qstudio"]]
    assert rows["movie:Harbour"]["names"] == {q: f"Name {q}" for q in ("Qactor", "Qscribe", "Qstudio")}
    assert rows["book:Quay"]["names"] == {"Qscribe": "Name Qscribe"}
    assert rows["game:Pier"]["names"] == {"Qactor": "Name Qactor", "Qstudio": "Name Qstudio"}


def test_nothing_is_asked_when_nobody_is_shared(made):
    people(made, "movie", "Harbour", P161=["Q101"])
    people(made, "book", "Quay", P50=["Q102"])
    problems, rows = build(made)
    assert problems == [] and made.asked == []
    assert [r["names"] for r in rows.values()] == [{}, {}]


def test_the_english_name_comes_first_then_the_one_for_all_languages(made):
    for name in ("Harbour", "Quay"):
        people(made, "movie", name, P161=["Q101", "Q102", "Q103"])
    made.people = {"Q101": {"en": "English One", "mul": "Other One"}, "Q102": {"mul": "Только Ünë"},
                   "Q103": {"en": "English Three"}}
    problems, rows = build(made)
    assert problems == []
    assert rows["movie:Quay"]["names"] == {"Q101": "English One", "Q102": "Только Ünë", "Q103": "English Three"}


@pytest.mark.parametrize("role", ["P161", "P50"])
def test_a_shared_person_without_a_name_stops_the_run(made, capsys, role):
    people(made, "movie", "Harbour", **{role: ["Q101", "Q102"]})
    people(made, "movie", "Quay", **{role: ["Q101", "Q102"]})
    made.people = {"Q102": {}}
    problems, _ = build(made)
    assert [p[0] for p in problems] == ["Q102"]
    assert "movie:Harbour" in problems[0][1] and "movie:Quay" in problems[0][1]
    assert "no en or mul label and no English Wikipedia article" in problems[0][1]  # all three sources that were tried
    assert "catalogue.json was not written" in capsys.readouterr().out
    untouched(made)


def test_a_missing_name_is_reported_with_every_title_that_shares_the_person(made):
    """Made two of the titles, performs in the other two: both pairs need the name."""
    for name, p in (("Harbour", "P170"), ("Quay", "P170"), ("Pier", "P161"), ("Wharf", "P161")):
        people(made, "movie", name, **{p: ["Q101"]})
    made.people = {"Q101": {}}
    problems, _ = build(made)
    assert [p[0] for p in problems] == ["Q101"]
    assert all(f"movie:{name}" in problems[0][1] for name in ("Harbour", "Quay", "Pier", "Wharf"))


def test_a_person_the_reply_leaves_out_stops_the_run(made, monkeypatch):
    for name in ("Harbour", "Quay"):
        people(made, "movie", name, P161=["Q101"])
    monkeypatch.setattr(catalogue, "call", lambda host, **p: {"entities": {}})  # both requests answer with nothing
    problems, _ = build(made)
    assert [p[0] for p in problems] == ["Q101"]
    untouched(made)


def test_names_are_asked_fifty_at_a_time_in_a_repeatable_order(made):
    """The ids are part of the cache key, so another order would download them all again."""
    cast = [f"Q{n}" for n in range(1000, 1101)]  # 101 makers, shared by two titles
    for name in ("Harbour", "Quay"):
        people(made, "movie", name, P58=cast[::-1])
    problems, _ = build(made)
    assert problems == []
    assert made.asked == [cast[:50], cast[50:100], cast[100:]]
    assert list(build(made)[1]["movie:Quay"]["names"]) == cast  # so the file doesn't change between runs


# ---- the third source of a name: the English Wikipedia article ----
def shared_cast(made, *qids):
    for name in ("Harbour", "Quay"):
        people(made, "movie", name, P161=list(qids))


def test_a_label_beats_the_article_and_en_beats_mul(made):
    shared_cast(made, "Q101", "Q102", "Q103")
    made.people = {"Q101": {"en": "English", "mul": "All"}, "Q102": {"mul": "All Languages"}, "Q103": {}}
    made.articles = {q: f"Article {q}" for q in ("Q101", "Q102", "Q103")}
    problems, rows = build(made)
    assert problems == []
    assert rows["movie:Quay"]["names"] == {"Q101": "English", "Q102": "All Languages", "Q103": "Article Q103"}
    assert made.linked == [["Q103"]]


@pytest.mark.parametrize("article, name", [
    ("Plain Person", "Plain Person"),
    ("Some One (actor)", "Some One"),
    ("Some One (voice actor, born 1950)", "Some One"),
    ("Some One (actor) (born 1950)", "Some One (actor)"),  # only the final one
    ("Some (Nick) One", "Some (Nick) One"),                # only at the end
    ("Some One (actor) Jr.", "Some One (actor) Jr."),
    ("Some(One)", "Some(One)"),                            # Wikipedia sets its brackets off with a space
    ("(Only)", "(Only)"),                                  # nothing would be left
])
def test_the_article_title_loses_one_closing_bracket(made, article, name):
    shared_cast(made, "Q101")
    made.people, made.articles = {"Q101": {}}, {"Q101": article}
    problems, rows = build(made)
    assert problems == [] and rows["movie:Quay"]["names"] == {"Q101": name}


@pytest.mark.parametrize("articles", [{}, {"Q101": ""}], ids=["no article", "empty title"])
def test_a_person_with_no_label_and_no_article_stops_the_run(made, articles):
    shared_cast(made, "Q101")
    made.people, made.articles = {"Q101": {}}, articles
    problems, _ = build(made)
    assert [p[0] for p in problems] == ["Q101"] and made.linked == [["Q101"]]
    untouched(made)


def test_only_the_unnamed_are_looked_up_sorted_and_fifty_at_a_time(made):
    everyone = [f"Q{n}" for n in range(1000, 1121)]
    unnamed = [q for q in everyone if int(q[1:]) % 6]  # 101 of the 121, with gaps between them
    shared_cast(made)
    for name in ("Pier", "Wharf"):
        people(made, "movie", name, P58=everyone[::-1])
    made.people = {q: {} for q in unnamed}
    made.articles = {q: f"Article {q}" for q in unnamed}
    problems, rows = build(made)
    assert problems == [] and len(unnamed) == 101
    assert made.linked == [unnamed[:50], unnamed[50:100], unnamed[100:]]
    assert made.asked == [everyone[:50], everyone[50:100], everyone[100:]]
    assert rows["movie:Pier"]["names"] == {q: f"Article {q}" if q in unnamed else f"Name {q}" for q in everyone}
    assert list(rows["movie:Pier"]["names"]) == everyone


def test_nothing_is_looked_up_when_every_label_is_there(made):
    shared_cast(made, "Q101")
    made.articles = {"Q101": "Never Asked"}
    problems, rows = build(made)
    assert problems == [] and made.linked == [] and rows["movie:Quay"]["names"] == {"Q101": "Name Q101"}


def test_the_two_name_requests_are_sent_like_this_and_then_come_from_the_cache(made, monkeypatch):
    """The parameters and their order make the cache key: another order would download the names again. The second
    run also shows that the cached name replies do not disturb what is read from the other cached replies."""
    sent = []

    def urlopen(req, timeout):
        sent.append((req.full_url, req.data.decode()))
        if "props=labels" in sent[-1][1]:
            entities = {"Q101": {"type": "item", "id": "Q101", "labels": {"en": {"language": "en", "value": "Hale"}}},
                        "Q102": {"type": "item", "id": "Q102", "labels": {}}}
        else:
            entities = {"Q102": {"type": "item", "id": "Q102",
                                 "sitelinks": {"enwiki": {"site": "enwiki", "title": "Gray (actor)", "badges": []}}}}
        return io.BytesIO(json.dumps({"entities": entities, "success": 1}).encode())

    monkeypatch.setattr(catalogue, "call", REAL_CALL)
    monkeypatch.setattr(catalogue.urllib.request, "urlopen", urlopen)
    monkeypatch.setattr(catalogue.time, "sleep", lambda s: None)
    shared_cast(made, "Q101", "Q102")
    problems, first = build(made)
    assert problems == [] and first["movie:Quay"]["names"] == {"Q101": "Hale", "Q102": "Gray"}
    tail = "&format=json&formatversion=2&maxlag=60"
    assert sent == [("https://www.wikidata.org/w/api.php", body + tail) for body in (
        "action=wbgetentities&ids=Q101%7CQ102&props=labels&languages=en%7Cmul",
        "action=wbgetentities&ids=Q102&props=sitelinks&sitefilter=enwiki")]
    problems, again = build(made)
    assert problems == [] and again == first and len(sent) == 2


# ---- the real files ----
def test_the_committed_catalogue_has_the_people_and_a_name_for_everyone_a_reason_can_name():
    """Fails until data/catalogue.json is rebuilt with `python src/catalogue.py` after a change to these rules."""
    rows = {r["id"]: r for r in json.loads((ROOT / "data" / "catalogue.json").read_text())}
    assert all({"writer", "cast"} <= set(r["facts"]) and "names" in r for r in rows.values())
    assert all(len(set(r["facts"]["cast"])) == len(r["facts"]["cast"]) <= 10 for r in rows.values())
    shared = catalogue.shared_people(rows.values())
    assert shared and any(r["facts"]["cast"] for r in rows.values())
    said = {}
    for q, titles in shared.items():
        for i in titles:
            said.setdefault(q, set()).add(rows[i]["names"][q])
    assert all(len(v) == 1 and all(n.strip() and n != q for n in v) for q, v in said.items())
