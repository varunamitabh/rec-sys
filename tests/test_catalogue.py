"""The catalogue builder: story text, page overrides, type checks, creators and safe writing. Offline, made-up titles."""
import json, os, runpy, shutil, sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
import catalogue  # noqa: E402


def filler(word, n=400):
    """A paragraph that can be told apart from every other one."""
    return (f"{word} " * (n // (len(word) + 1) + 1))[:n].strip() + "."


def article(*sections, lead="A made-up lead. " * 250):
    """sections are (level, heading) pairs; each gets its own recognisable paragraph. The lead alone is longer than
    the 3,000 characters story() falls back to, so a paragraph in its result was kept, not just near the start."""
    return lead + "".join(f"\n{'=' * lv} {name} {'=' * lv}\n{filler(f'body-of-{n}')}\n" for n, (lv, name) in enumerate(sections))


def has(story, n):
    return f"body-of-{n} " in story


# ---- which sections are story ----
def test_a_plot_nested_under_another_heading_is_found():
    s = catalogue.story(article((2, "Narrative"), (3, "Plot"), (2, "Legacy")))
    assert has(s, 1) and not has(s, 0) and not has(s, 2)


@pytest.mark.parametrize("name", ["Plot", "Synopsis", "Premise", "Story", "Storyline", "Setting", "Theme", "Themes",
                                  "Summary", "Plot summary", "Themes and analysis", "SETTING"])
def test_story_words_are_recognised(name):
    assert has(catalogue.story(article((2, name), (2, "Other"))), 0)


@pytest.mark.parametrize("name", ["History", "Production history", "Backstory of the production", "Historical context",
                                  "Characters", "Cast and characters", "Analysis", "Thematic analysis"])
def test_parts_of_words_and_other_sections_do_not_count(name):
    s = catalogue.story(article((2, "Plot"), (2, name)))
    assert has(s, 0) and not has(s, 1)


def test_a_story_section_brings_its_subsections_but_not_cast_characters_history_reception_or_episode_lists():
    page = article(
        (2, "Plot"), (3, "Part One"),                                # 0, 1 kept
        (3, "Cast"), (3, "Characters"), (4, "Story of the hero"),    # 2, 3, and 4 with 3
        (3, "Main characters"), (3, "Characters and locations"),     # 5, 6
        (3, "Publication history"), (3, "Critical reception"),       # 7, 8
        (3, "Episodes"), (3, "Episode list"), (3, "List of episodes"),  # 9, 10, 11
        (3, "Voice cast"),                                           # 12
        (3, "Ending"),                                               # 13 kept again
        (3, "Character list"),                                       # 14
    )
    s = catalogue.story(page)
    assert [n for n in range(15) if has(s, n)] == [0, 1, 13]


def test_plot_told_by_episode_and_headings_that_only_mention_characters_are_kept():
    page = article((2, "Plot"), (3, "Episode 1"), (3, "Episodes 10–22, new characters and storylines"),
                   (3, "Integrity and character"), (3, "Connections between episodes"))
    s = catalogue.story(page)
    assert all(has(s, n) for n in range(5))


def test_a_heading_with_a_story_word_is_story_even_if_it_also_names_characters():
    s = catalogue.story(article((2, "Setting and characters"), (3, "Characters"), (3, "World")))
    assert has(s, 0) and has(s, 2) and not has(s, 1)


def test_no_text_is_taken_twice():
    s = catalogue.story(article((2, "Plot"), (3, "Plot summary"), (4, "Story"), (2, "Themes")))
    assert [s.count(f"body-of-{n} body-of-{n}") > 0 for n in range(4)] == [True] * 4
    assert [s.count(h) for h in ("Plot summary", "= Story =", "Themes")] == [1, 1, 1]
    assert len(s) < sum(len(filler(f"body-of-{n}")) for n in range(4)) + 100


def test_under_300_characters_falls_back_to_the_start_of_the_article():
    lead = "L" * 5000
    short = lead + "\n==Plot==\n" + "a" * 290  # "==Plot==" and the newline are 9 characters: 299 in all
    assert catalogue.story(short) == short[:3000]
    assert catalogue.story(lead + "\n==Plot==\n" + "a" * 291) == "==Plot==\n" + "a" * 291


def test_a_page_with_only_a_lead_keeps_its_start():
    assert catalogue.story("Only a lead. " * 300) == ("Only a lead. " * 300)[:3000]


def test_a_self_closing_reference_with_a_slash_does_not_swallow_the_next_section():
    raw = 'Before.<ref name="a/b" />\n==Plot==\nThe plot.<ref name="x/y"/> More.<ref>A cite</ref> End.'
    got = catalogue.plain(raw)
    assert "==Plot==" in got and "The plot." in got and "More." in got and "End." in got
    assert "cite" not in got and "ref" not in got


@pytest.mark.parametrize("name", ["Theme song", "Theme songs", "Theme song and series music", "Theme music",
                                  "Theme tune", "Theme tunes", "Theme park exhibit", "Theme parks attractions"])
def test_theme_tunes_and_theme_parks_are_not_themes(name):
    """Catches a ride or a signature tune passing as the story of a work, on its own or inside a story section."""
    alone = article((2, name), (3, "Story of the recording"))
    assert catalogue.story(alone) == alone[:3000]
    s = catalogue.story(article((2, "Themes"), (3, name), (4, "Setting"), (3, "Loyalty")))
    assert [n for n in range(4) if has(s, n)] == [0, 3]


@pytest.mark.parametrize("name", ["Overview", "OVERVIEW", "Series overview", "Season synopses", "Synopses", "Storylines",
                                  "Plots", "Settings", "Plot summaries", "Summaries", "Characters and settings"])
def test_overviews_and_plural_story_words_count(name):
    """Catches real summaries being missed, with what sits under them."""
    s = catalogue.story(article((2, name), (3, "Season 1"), (2, "Other")))
    assert has(s, 0) and has(s, 1) and not has(s, 2)


@pytest.mark.parametrize("name", ["Overview and gameplay", "Season overview", "Business overview", "Overview of sales",
                                  "Stories", "Short stories"])
def test_other_overviews_and_lists_of_stories_do_not_count(name):
    """Catches a gameplay, broadcast or business overview, or a bibliography, passing as story."""
    s = catalogue.story(article((2, "Plot"), (2, name)))
    assert has(s, 0) and not has(s, 1)


@pytest.mark.parametrize("parent", ["Production", "Development", "Development and production", "Release", "Reception",
                                    "Franchise and spin-offs", "Companion and spin-off series", "Spinoffs", "Media",
                                    "Other media", "Adaptations", "Marketing", "Music", "Cast", "Concept and creation",
                                    "Comparison with the novel", "Continuation", "Controversies", "Downloadable content"])
def test_a_story_heading_under_a_section_about_something_else_does_not_count(parent):
    """Catches writing about the making, the reception or another work passing as story, at any depth."""
    s = catalogue.story(article((2, "Plot"), (2, parent), (3, "Story"), (3, "Writing"), (4, "Themes"),
                                (3, "Series overview"), (2, "Setting")))
    assert [n for n in range(7) if has(s, n)] == [0, 6]


@pytest.mark.parametrize("parent", ["Synopsis", "Gameplay and plot", "Setting and characters", "Gameplay", "Episodes",
                                    "Narrative", "Analysis", "Background", "Series 1", "Premise and production"])
def test_a_story_heading_under_other_parents_still_counts(parent):
    """Catches a parent rule so wide that it loses real plots."""
    assert has(catalogue.story(article((2, parent), (3, "Plot"))), 1)


def test_parts_of_a_plot_are_not_taken_for_sections_about_something_else():
    """Catches a plot losing an act because its title has a word such as release or music in it."""
    s = catalogue.story(article((2, "Plot"), (3, "Release from prison"), (4, "The music box"), (3, "Media frenzy")))
    assert all(has(s, n) for n in range(4))


# ---- the whole run ----
VOCAB = {"themes": ["power"], "tones": ["epic"], "worlds": ["court"], "shapes": ["quest"]}
LABELS = {"Qtv": "television series", "Qanime": "anime television series", "Qfilm": "film", "Qbook": "literary work",
          "Qgame": "video game", "Qtvfr": "media franchise", "Qfilms": "film series", "Qgames": "video game series",
          "Qchar": "literary character", "Qnovels": "novel series", "Qanimefilm": "anime film", "Qworld": "fictional universe",
          "Qhuman": "human", "Qepisode": "television series episode", "Qdeveloper": "video game developer",
          "Qkind": "video game genre", "Qconsole": "home video game console", "Qpublisher": "video game publisher",
          "Qepisodic": "episodic video game", "Qpack": "expansion pack"}


class Made:
    """A made-up data folder with everything main() would download already in its cache.

    The replies are shaped like those saved in data/cache/ (checked 2026-12-27), keeping only what catalogue.py reads:
    Wikipedia's action=query gives query.pages[] (title, pageprops.wikibase_item, revisions[0].slots.main.content)
    and query.redirects[] (from, to); Wikidata's wbgetentities gives entities.<id> with
    claims.<P>[].mainsnak.datavalue.value.id and sitelinks, or with labels.en.value."""

    def __init__(self, data):
        self.data, self.titles, self.pages = data, [], {}
        self.ents = {q: {"labels": {"en": {"value": v}}} for q, v in LABELS.items()}
        (data / "cache").mkdir(parents=True)
        (data / "vocabulary.json").write_text(json.dumps(VOCAB))
        self.overrides, self.exceptions = {}, {}
        self.people, self.asked = {}, []  # id -> {language: name} where it isn't the default; ids of each name request
        self.articles, self.linked = {}, []  # id -> English Wikipedia title; ids of each sitelinks request

    def call(self, host, **p):
        """Stands in for the only requests the made-up cache does not answer: the names of people. Label replies are
        shaped like those in data/cache/, "mul" included. Sitelinks are shaped like those in the cached claims|sitelinks
        replies; that a sitelinks-only request answers with nothing but type, id and sitelinks is UNVERIFIED."""
        got = (host, p.pop("action", None), p.pop("ids", ""), p)
        ids = got[2].split("|")
        if got[:2] == ("www.wikidata.org", "wbgetentities") and p == {"props": "sitelinks", "sitefilter": "enwiki"}:
            self.linked.append(ids)
            return {"entities": {q: {"type": "item", "id": q, "sitelinks": (
                {"enwiki": {"site": "enwiki", "title": self.articles[q], "badges": []}} if q in self.articles else {})}
                for q in ids}}
        if got[:2] != ("www.wikidata.org", "wbgetentities") or p != {"props": "labels", "languages": "en|mul"}:
            raise AssertionError(f"network: {host} {got[1]} {p}")
        self.asked.append(ids)
        return {"entities": {q: {"type": "item", "id": q, "labels": {
            lang: {"language": lang, "value": v} for lang, v in self.people.get(q, {"en": f"Name {q}"}).items()}}
            for q in ids}}

    def page(self, name, kinds, qid=None, claims=None, text=None):
        qid = qid or f"Q{len(self.pages) + 1}"
        claims = {"P31": kinds, **(claims or {})}
        self.pages[name] = {"title": name, "pageprops": {"wikibase_item": qid},
                            "revisions": [{"slots": {"main": {"content": text or article((2, "Plot")) + "x" * 2500}}}]}
        def claim(i):  # an id, or (id, rank); cached claims always carry a rank
            i, rank = i if isinstance(i, tuple) else (i, "normal")
            return {"mainsnak": {"datavalue": {"value": {"id": i}}}, "rank": rank}

        self.ents[qid] = {"claims": {p: [claim(i) for i in ids] for p, ids in claims.items()}, "sitelinks": {"enwiki": {}}}

    def title(self, medium, name, kinds=None, **more):
        self.titles.append((medium, name))
        if kinds:
            self.page(name, kinds, **more)

    def write(self):
        for m in ["tv", "movie", "book", "game"]:
            (self.data / f"{m}.txt").write_text("".join(f"{n}|power|epic|court|quest|2\n" for x, n in self.titles if x == m))
        (self.data / "cache" / "pages.json").write_text(json.dumps({"query": {"pages": list(self.pages.values())}}))
        (self.data / "cache" / "ents.json").write_text(json.dumps({"entities": self.ents}))
        (self.data / "pages.json").write_text(json.dumps(self.overrides))
        (self.data / "type_exceptions.json").write_text(json.dumps(self.exceptions))


@pytest.fixture
def made(monkeypatch, tmp_path):
    d = Made(tmp_path / "data")
    monkeypatch.setattr(catalogue, "DATA", d.data)
    monkeypatch.setattr(catalogue, "CACHE", d.data / "cache")
    monkeypatch.setattr(catalogue, "call", d.call)
    (d.data / "catalogue.json").write_bytes(b"the old catalogue")
    return d


def build(made):
    made.write()
    problems = catalogue.main()
    rows = None if problems else {r["id"]: r for r in json.loads((made.data / "catalogue.json").read_text())}
    return problems, rows


def untouched(made):
    assert (made.data / "catalogue.json").read_bytes() == b"the old catalogue"
    assert not list(made.data.glob("catalogue.json?*"))


def test_an_override_changes_the_page_but_not_the_id_or_title(made):
    made.title("game", "Lantern Road", ["Qgames"])
    made.page("Lantern Road (video game)", ["Qgame"], qid="Q500")
    made.overrides = {"game:Lantern Road": "Lantern Road (video game)"}
    problems, rows = build(made)
    assert problems == []
    r = rows["game:Lantern Road"]
    assert (r["page"], r["qid"], r["kinds"], r["title"], r["wiki"]) == (
        "Lantern Road (video game)", "Q500", ["video game"], "Lantern Road", "Lantern Road")


def test_an_override_that_redirects_is_followed(made):
    made.title("book", "Grey King")
    made.page("Grey King (first novel)", ["Qbook"])
    made.write()
    (made.data / "cache" / "redirect.json").write_text(json.dumps(
        {"query": {"redirects": [{"from": "Grey King (novel)", "to": "Grey King (first novel)"}]}}))
    (made.data / "pages.json").write_text(json.dumps({"book:Grey King": "Grey King (novel)"}))
    assert catalogue.main() == []
    assert json.loads((made.data / "catalogue.json").read_text())[0]["page"] == "Grey King (first novel)"


@pytest.mark.parametrize("which", ["overrides", "exceptions"])
def test_an_unknown_id_stops_the_run_before_anything_is_fetched(made, which):
    made.title("movie", "Harbour", ["Qfilm"])
    made.title("book", "Never downloaded")  # would need the network
    setattr(made, which, {"movie:Harbor": "Harbour" if which == "overrides" else {"allow": ["film series"], "why": "x"}})
    problems, _ = build(made)
    assert "movie:Harbor" in str(problems)
    untouched(made)


@pytest.mark.parametrize("medium, kinds", [
    ("game", ["Qgames"]), ("game", ["Qgame", "Qgames"]), ("game", ["Qgame", "Qtvfr"]), ("game", ["Qgame", "Qworld"]),
    ("movie", ["Qfilms"]), ("movie", ["Qfilm", "Qtvfr"]), ("movie", ["Qfilm", "Qtv"]), ("movie", ["Qtv"]),
    ("book", ["Qchar"]), ("book", ["Qnovels"]), ("book", ["Qtv"]), ("book", ["Qfilm"]), ("book", ["Qbook", "Qfilm"]),
    ("book", ["Qbook", "Qanime"]),
    ("tv", ["Qtvfr"]), ("tv", ["Qtv", "Qtvfr"]), ("tv", ["Qanimefilm"]), ("tv", ["Qtv", "Qfilms"]), ("tv", ["Qnovels"]),
    ("tv", ["Qtv", "Qchar"]),
    ("game", ["Qfilm"]), ("movie", ["Qgame"]), ("movie", ["Qbook"]), ("book", ["Qgame"]),
    ("tv", ["Qepisode"]), ("tv", ["Qtv", "Qepisode"]),
    ("game", ["Qdeveloper"]), ("game", ["Qkind"]), ("game", ["Qconsole"]), ("game", ["Qpublisher"]),
])
def test_a_series_franchise_character_or_wrong_medium_is_refused(made, medium, kinds):
    made.title(medium, "Odd One", kinds)
    problems, _ = build(made)
    assert [p[0] for p in problems] == [f"{medium}:Odd One"] and "type" in problems[0][1]
    untouched(made)


@pytest.mark.parametrize("medium, kinds", [("tv", ["Qtv"]), ("tv", ["Qanime"]), ("movie", ["Qfilm"]),
                                           ("movie", ["Qanimefilm"]), ("book", ["Qbook"]), ("game", ["Qgame"]),
                                           ("game", ["Qepisodic"]), ("game", ["Qpack"])])
def test_single_works_are_accepted(made, medium, kinds):
    made.title(medium, "Plain One", kinds)
    assert build(made)[0] == []


@pytest.mark.parametrize("kind", ["video game series", "book series", "novel series", "manga series", "comic series",
                                  "comics series", "literary series", "film series", "webtoon episode"])
def test_a_tv_type_that_also_names_a_series_of_something_else_or_an_episode_is_refused(kind):
    assert "wrong type" in catalogue.type_problem("tv", ["television series", kind])


@pytest.mark.parametrize("kind", [
    "film adaptation", "video game adaptation", "book adaptation",  # the words alone are not a series of them
    "episodic programme", "webepisode collection",  # neither is the word "episode"
])
def test_a_tv_type_that_only_looks_like_a_refused_one_is_let_through(kind):
    assert catalogue.type_problem("tv", ["television series", kind]) is None


@pytest.mark.parametrize("kind", ["board game", "audiovideo game", "board game expansion", "card pack",
                                  "preexpansion pack", "expansion packaging"])
def test_a_game_type_needs_video_game_or_expansion_pack_as_whole_words(kind):
    assert "wrong type" in catalogue.type_problem("game", [kind])


def test_an_expansion_pack_need_not_end_the_type():
    assert catalogue.type_problem("game", ["expansion pack compilation"]) is None


def test_a_listed_exception_lets_exactly_those_types_through(made):
    made.title("book", "Long Saga", ["Qnovels"])
    made.title("tv", "Old Banner", ["Qtvfr"])
    made.title("movie", "Old Film", ["Qfilm", "Qtvfr"])  # an unlisted type that fits sits beside the listed one
    made.exceptions = {"book:Long Saga": {"allow": ["novel series"], "why": "one story in several volumes"},
                       "tv:Old Banner": {"allow": ["media franchise"], "why": "the article is about the show"},
                       "movie:Old Film": {"allow": ["media franchise"], "why": "the article is about the film"}}
    assert build(made)[0] == []


@pytest.mark.parametrize("kinds, allow, why", [
    (["Qchar"], ["novel series"], "wrong type"),                  # an exception for something else doesn't help
    (["Qnovels", "Qfilm"], ["novel series"], "wrong type"),       # nor does it waive a second fault
    (["Qbook"], ["novel series"], "exception"),                   # left over after the page was corrected
    (["Qnovels"], ["novel series", "film"], "exception"),         # allows more than the item needs
    (["Qnovels", "Qhuman"], ["novel series"], "wrong type"),      # the other types must still fit a book
])
def test_an_exception_can_not_hide_other_faults_or_outlive_its_reason(made, kinds, allow, why):
    made.title("book", "Long Saga", kinds)
    made.exceptions = {"book:Long Saga": {"allow": allow, "why": "x"}}
    problems, _ = build(made)
    assert [p[0] for p in problems] == ["book:Long Saga"] and why in problems[0][1]
    untouched(made)


@pytest.mark.parametrize("entry", [{"allow": ["novel series"]}, {"allow": ["novel series"], "why": " "},
                                   {"why": "x"}], ids=["no reason", "blank reason", "nothing allowed"])
def test_an_exception_needs_a_reason_and_a_type(made, entry):
    made.title("book", "Long Saga", ["Qnovels"])
    made.exceptions = {"book:Long Saga": entry}
    problems, _ = build(made)
    assert "book:Long Saga" in [p[0] for p in problems]
    untouched(made)


def test_tv_episode_directors_are_not_creators_but_film_directors_are(made):
    claims = {"P57": ["Qdirector"], "P170": ["Qmaker"]}
    made.title("tv", "The Show", ["Qtv"], claims=claims)
    made.title("movie", "The Film", ["Qfilm"], claims=claims)
    made.title("game", "The Game", ["Qgame"], claims={"P57": ["Qdirector"], "P178": ["Qstudio"]})
    _, rows = build(made)
    assert rows["tv:The Show"]["facts"]["creator"] == ["Qmaker"]
    assert sorted(rows["movie:The Film"]["facts"]["creator"]) == ["Qdirector", "Qmaker"]
    assert sorted(rows["game:The Game"]["facts"]["creator"]) == ["Qdirector", "Qstudio"]


@pytest.mark.parametrize("fault", ["short", "duplicate", "missing", "bad line", "bad tag"])
def test_any_problem_leaves_the_old_file_alone(made, fault):
    made.title("movie", "Good", ["Qfilm"], qid="Q900")
    if fault == "short":
        made.title("movie", "Stub", ["Qfilm"], text="Too short. " * 20)
    elif fault == "duplicate":
        made.title("movie", "Again", ["Qfilm"], qid="Q900")
    elif fault == "missing":
        made.title("movie", "Gone")
        made.pages["Gone"] = {"title": "Gone"}
    made.write()
    if fault == "bad line":
        (made.data / "book.txt").write_text("No fields\n")
    elif fault == "bad tag":
        (made.data / "book.txt").write_text("Good|nonsense|epic|court|quest|2\n")
        made.page("Good", ["Qbook"], qid="Q901")
        (made.data / "cache" / "pages.json").write_text(json.dumps({"query": {"pages": list(made.pages.values())}}))
        (made.data / "cache" / "ents.json").write_text(json.dumps({"entities": made.ents}))
    assert catalogue.main()
    untouched(made)


@pytest.mark.parametrize("fault", ["disambiguation", "no item"])
def test_a_page_that_is_not_one_work_is_refused_even_with_good_type_and_text(made, fault):
    """Catches a list of meanings entering the catalogue (§6 P1), or a page with no item being called a wrong type.

    A disambiguation page in data/cache/ has pageprops.disambiguation = "" beside its item and text. No cached page
    lacks an item, so that shape is UNVERIFIED."""
    made.title("movie", "Harbour", ["Qfilm"])
    pageprops = made.pages["Harbour"]["pageprops"]
    if fault == "disambiguation":
        pageprops["disambiguation"] = ""
    else:
        del pageprops["wikibase_item"]
    problems, _ = build(made)
    assert problems == [("movie:Harbour", "no usable page -> Harbour")]
    untouched(made)


@pytest.mark.parametrize("length, problems", [(1999, [("movie:Harbour", "short text 1999")]), (2000, [])])
def test_the_cleaned_article_needs_2000_characters(made, length, problems):
    """Catches the minimum moving, or markup counting towards it."""
    made.title("movie", "Harbour", ["Qfilm"], text="a" * length + "'" * 600)  # the quote marks are cleaned away
    assert build(made)[0] == problems


def test_a_crash_while_saving_leaves_the_old_file_whole(made, monkeypatch):
    made.title("movie", "Good", ["Qfilm"])
    made.write()

    def crash(*a, **k):
        raise KeyboardInterrupt

    monkeypatch.setattr(os, "replace", crash)
    with pytest.raises(KeyboardInterrupt):
        catalogue.main()
    untouched(made)


@pytest.mark.parametrize("kinds, code", [(["Qfilm"], 0), (["Qfilms"], 1)], ids=["good", "problem"])
def test_the_command_exits_non_zero_after_a_problem(tmp_path, monkeypatch, capsys, kinds, code):
    def no_network(*a, **k):
        raise AssertionError("network")
    monkeypatch.setattr(catalogue.urllib.request, "urlopen", no_network)
    (tmp_path / "src").mkdir()
    shutil.copy(ROOT / "src" / "catalogue.py", tmp_path / "src")
    d = Made(tmp_path / "data")
    d.title("movie", "Harbour", kinds)
    d.title("movie", "Quay", kinds)
    d.write()
    with pytest.raises(SystemExit) as stop:
        runpy.run_path(str(tmp_path / "src" / "catalogue.py"), run_name="__main__")
    assert stop.value.code == code
    assert (d.data / "catalogue.json").exists() == (code == 0)
    said = capsys.readouterr().out  # each problem is named, not only counted (I6)
    for words in ["movie:Harbour", "movie:Quay", "wrong type", "catalogue.json was not written"]:
        assert (words in said) == (code == 1)


# ---- the real files ----
def test_the_committed_catalogue_uses_the_override_pages_and_passes_the_type_checks():
    """Fails whenever data/pages.json or data/type_exceptions.json change without a rebuild."""
    rows = {r["id"]: r for r in json.loads((ROOT / "data" / "catalogue.json").read_text())}
    overrides = json.loads((ROOT / "data" / "pages.json").read_text())
    exceptions = json.loads((ROOT / "data" / "type_exceptions.json").read_text())
    assert set(overrides) <= set(rows) and set(exceptions) <= set(rows)
    assert {i: rows[i]["page"] for i in overrides} == overrides
    wrong = {i: catalogue.type_problem(r["medium"], r["kinds"], exceptions.get(i, {}).get("allow", []))
             for i, r in rows.items()}
    assert {i: w for i, w in wrong.items() if w} == {}
