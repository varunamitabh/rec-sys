"""The rating page and its builder (PLAN 1.3b). Made-up titles; offline.

The page's own script, taken from a built rate.html, is run by Node against tests/page_stand_in.js (D-19), so these
tests need Node on PATH. They fail without it; they are never skipped. Everything is written under tmp_path."""
import json, re, shutil, subprocess, sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
import build_test, score  # noqa: E402

STAND_IN = ROOT / "tests" / "page_stand_in.js"
TEMPLATE = ROOT / "src" / "rate_template.html"
OLD, NEW = "blind-ratings-v1", "blind-ratings-v2"
LABELS = ["Great", "Good", "Similar", "Bad", "Don't know"]

# ---- a made-up catalogue, with the punctuation real titles have ----
ORCHARD, HARBOUR = "movie:The Glass Orchard", "tv:Harbour Lights (TV series)"
SALT, LANTERN = "book:Salt & Iron", "game:Paper Lantern; Zero"
STARTS = [ORCHARD, HARBOUR, SALT, LANTERN]
PICKS = {"movie": ["movie:Night Ferry", "movie:七つの灯"],
         "tv": ["tv:Low Water", "tv:Copper Fields (TV series)"],
         "book": ["book:The Cartographer's Widow", "book:A Year of Moths"],
         "game": ["game:Embervault", "game:Tidewright"]}
FERRY, LAMPS = PICKS["movie"]
LOW, COPPER = PICKS["tv"]
WIDOW, MOTHS = PICKS["book"]
EMBER, TIDE = PICKS["game"]
DROPPED, GONE = "book:The Dropped Title", "movie:Gone Before"  # still in the catalogue, on no page any more
MEDIA = ["movie", "tv", "book", "game"]


def row(i):
    medium, page = i.split(":", 1)
    return {"id": i, "medium": medium, "page": page, "title": re.sub(r" \(.*\)$", "", page)}


ROWS = [row(i) for i in [*STARTS, *(p for ps in PICKS.values() for p in ps), DROPPED, GONE]]
TITLE = {r["id"]: r["title"] for r in ROWS}
ABOUT = {r["id"]: f"{r['title']} is a made-up {r['medium']}. It follows a family who mend bells for a living."
         for r in ROWS}
ABOUT[LOW] = 'Low Water is a <img src=x onerror="alert(1)"> series. It follows </script> &amp; <!--<script> here.'


class Made:
    """Stands for recommend.Catalogue: only what the builder reads."""
    rows, ix = ROWS, {r["id"]: n for n, r in enumerate(ROWS)}

    @classmethod
    def load(cls):
        return cls()


def two_each(start, medium):
    return PICKS[medium]


def made_systems(picks=two_each):
    return {name: picks for name in score.METHODS}


def build_site(root, about=ABOUT, picks=two_each, starts=STARTS):
    """Run the real builder, with its real template, in `root`."""
    (root / "src").mkdir(parents=True, exist_ok=True)
    (root / "data").mkdir(exist_ok=True)
    shutil.copy(TEMPLATE, root / "src")
    (root / "data" / "descriptions.json").write_text(json.dumps(about, ensure_ascii=False), encoding="utf-8")
    with pytest.MonkeyPatch.context() as mp:
        mp.setattr(build_test, "ROOT", root)
        mp.setattr(build_test, "DATA", root / "data")
        mp.setattr(build_test, "Catalogue", Made)
        mp.setattr(build_test, "chatbot_picks", lambda cat: {s: {} for s in starts})
        mp.setattr(build_test, "systems", lambda cat: made_systems(picks))
        build_test.main()
    return root / "rate.html"


def screens_of(page):
    html = page.read_text(encoding="utf-8")
    return json.JSONDecoder().raw_decode(html, html.index("const S=") + len("const S="))[0]


@pytest.fixture(scope="module")
def page(tmp_path_factory):
    return build_site(tmp_path_factory.mktemp("site"))


@pytest.fixture(scope="module")
def order(page):
    """The starting titles' ids in the order the page has them."""
    return [s["id"] for s in screens_of(page)]


def shown(start):
    """The ids of the six picks under one starting title."""
    return [p for m in MEDIA if m != start.split(":")[0] for p in PICKS[m]]


# ---- running the page ----
def node():
    found = shutil.which("node")
    if not found:
        pytest.fail("These tests run the rating page's script with Node (D-19), and there is no `node` on PATH. Put "
                    "Node on PATH and run them again; they are not skipped.", pytrace=False)
    return found


# Goes to the title with this heading, from anywhere.
GO = """const go = (t, heading) => { while (!t.disabled('back')) t.press('back');
  while (t.heading() !== heading) { if (t.disabled('next')) throw new Error('no title ' + heading); t.press('next'); } };
"""


def run(page, code, old=None, new=None, v=None, keep=(), old_after=None, **flags):
    """One browser session. `old` and `new` are the raw text under the two keys when it starts. Every session is
    checked for I2: the page wrote nothing but with setItem, never to the old key, whose bytes are the ones put there."""
    storage = dict(keep)
    storage.update({k: t for k, t in ((OLD, old), (NEW, new)) if t is not None})
    got = subprocess.run([node(), str(STAND_IN), str(page)], capture_output=True, text=True, encoding="utf-8",
                         timeout=30, input=json.dumps({"code": GO + code, "v": v, "storage": storage, "flags": flags}))
    assert got.returncode == 0, got.stderr
    out = json.loads(got.stdout)
    assert [op for op in out["ops"] if op[0] != "set" or op[1] == OLD] == []
    assert out["storage"].get(OLD) == (old if old_after is None else old_after)
    return out


def old_text(ratings, i=0):
    """What the old page stored. Spaced differently from anything the new page would write."""
    return json.dumps({"R": ratings, "i": i}, indent=1, ensure_ascii=False)


def new_text(ratings, before=None):
    d = {"ratings": ratings}
    if before is not None:
        d["rated_before_text_model"] = before
    return json.dumps(d, ensure_ascii=False)


def stored(out, key=NEW):
    return json.loads(out["storage"][key])


def file_of(download):
    assert download["name"] == "ratings.json"
    return json.loads(download["text"])


def full_marks(start, value=2):
    return dict.fromkeys(shown(start), value)


NOT_SAVED, UNREAD = "are not being saved", "could not be read"


def test_without_node_the_tests_fail_and_say_why(monkeypatch):
    monkeypatch.setattr(shutil, "which", lambda name: None)
    with pytest.raises(pytest.fail.Exception, match="no `node` on PATH"):
        node()


# ---- first visit, and old answers ----
def test_a_first_visit(page, order):
    out = run(page, """const t = b.open();
      return {heading: t.heading(), count: t.label('count'), warning: t.warning(), back: t.disabled('back'),
              pressed: t.rows().flatMap(r => r.pressed), file: t.export()};""")
    got = out["result"]
    assert got["heading"] == TITLE[order[0]]
    assert (got["count"], got["warning"], got["back"], got["pressed"]) == ("Title 1 of 4 · 0 finished", "", True, [])
    assert file_of(got["file"]) == {"version": 2, "ratings": {}, "rated_before_text_model": []}
    assert out["storage"] == {NEW: '{"ratings":{}}'}  # nothing is recorded as "rated before"


OLD_ANSWERS = {ORCHARD: {LOW: 2, COPPER: 1, WIDOW: 0, MOTHS: None, DROPPED: 2},
               HARBOUR: {FERRY: 1},  # nothing but an OK
               GONE: {EMBER: 0}}
CARRIED = {ORCHARD: {LOW: 3, WIDOW: 0, MOTHS: None, DROPPED: 3}, GONE: {EMBER: 0}}


def test_old_answers_are_carried_over_and_an_ok_is_asked_again(page):
    old = old_text(OLD_ANSWERS, i=2)
    out = run(page, """const t = b.open(), seen = {};
      go(t, v.orchard); for (const r of t.rows()) seen[r.title] = r.pressed;
      go(t, v.harbour); seen.ferry = t.pressed(v.ferry);
      return {seen, count: t.label('count'), warning: t.warning(), file: t.export()};""",
              old=old, v={"orchard": TITLE[ORCHARD], "harbour": TITLE[HARBOUR], "ferry": TITLE[FERRY]})
    got = out["result"]
    assert got["seen"] == {TITLE[LOW]: ["Great"], TITLE[COPPER]: [], TITLE[WIDOW]: ["Bad"],
                           TITLE[MOTHS]: ["Don't know"], TITLE[EMBER]: [], TITLE[TIDE]: [], "ferry": []}
    assert got["count"].endswith("· 0 finished") and got["warning"] == ""
    assert stored(out)["ratings"] == CARRIED
    assert sorted(stored(out)["rated_before_text_model"]) == sorted([ORCHARD, HARBOUR, GONE])  # an OK counts
    assert file_of(got["file"]) == {"version": 2, "ratings": CARRIED,
                                    "rated_before_text_model": stored(out)["rated_before_text_model"]}


def test_an_answer_already_in_the_new_key_wins_and_the_record_stays(page):
    old = old_text({ORCHARD: {LOW: 2, COPPER: 2, WIDOW: 2, MOTHS: None, EMBER: 0}})
    new = new_text({ORCHARD: {LOW: 0, COPPER: None, MOTHS: 2, EMBER: 1}}, [HARBOUR])
    out = run(page, "const t = b.open(); return t.export();", old=old, new=new)
    want = {ORCHARD: {LOW: 0, COPPER: None, MOTHS: 2, EMBER: 1, WIDOW: 3}}
    assert stored(out) == {"ratings": want, "rated_before_text_model": [HARBOUR]}
    assert file_of(out["result"]) == {"version": 2, "ratings": want, "rated_before_text_model": [HARBOUR]}


def test_a_changed_answer_outlives_the_old_one_after_reloading_and_in_another_tab(page):
    old = old_text({ORCHARD: {LOW: 2, COPPER: 2}})
    out = run(page, """const a = b.open(), other = b.open();          // both hold the carried-over Great
      go(a, v.orchard); a.answer(v.low, 'Bad');
      go(other, v.orchard); other.answer(v.copper, 'Similar');
      const again = b.open(); go(again, v.orchard);
      return [again.pressed(v.low), again.pressed(v.copper), other.pressed(v.low)];""",
              old=old, v={"orchard": TITLE[ORCHARD], "low": TITLE[LOW], "copper": TITLE[COPPER]})
    assert out["result"] == [["Bad"], ["Similar"], ["Bad"]]
    assert stored(out)["ratings"] == {ORCHARD: {LOW: 0, COPPER: 1}}


def test_old_answers_that_turn_up_after_a_first_visit_without_any_are_recorded_then(page, order):
    later = old_text({HARBOUR: {FERRY: 2}, SALT: {LOW: 1}})
    out = run(page, """const t = b.open(); t.answer(t.rows()[0].title, 'Good');
      const first = JSON.parse(b.get('blind-ratings-v2'));
      b.put('blind-ratings-v1', v.later);          // the old page, still open in another tab
      b.open();
      return first;""", v={"later": later}, old_after=later)
    assert list(out["result"]) == ["ratings"]  # no record yet
    assert sorted(stored(out)["rated_before_text_model"]) == sorted([HARBOUR, SALT])
    assert stored(out)["ratings"][HARBOUR][FERRY] == 3


def test_later_old_answers_are_copied_but_never_change_the_record(page):
    first = old_text({ORCHARD: {LOW: 2}})
    later = old_text({ORCHARD: {LOW: 0, COPPER: 0}, SALT: {LOW: None}})
    out = run(page, """b.open(); b.put('blind-ratings-v1', v.later); b.open(); b.open(); return null;""",
              old=first, v={"later": later}, old_after=later)
    assert stored(out) == {"ratings": {ORCHARD: {LOW: 3, COPPER: 0}, SALT: {LOW: None}},  # LOW: the copy wins
                           "rated_before_text_model": [ORCHARD]}


# ---- answering ----
def test_the_five_answers(page, order):
    start = order[0]
    a, c = shown(start)[0], shown(start)[1]
    out = run(page, """const t = b.open(), seen = [];
      for (const label of v.labels) {
        t.answer(v.a, label);
        seen.push([t.pressed(v.a), JSON.parse(b.get('blind-ratings-v2')).ratings[v.start][v.id]]);
      }
      return {seen, buttons: t.rows().map(r => r.buttons), other: t.pressed(v.c)};""",
              v={"labels": LABELS, "a": TITLE[a], "c": TITLE[c], "start": start, "id": a})
    assert out["result"]["seen"] == [[["Great"], 3], [["Good"], 2], [["Similar"], 1], [["Bad"], 0],
                                     [["Don't know"], None]]
    assert out["result"]["buttons"] == [LABELS] * 6
    assert out["result"]["other"] == []  # unanswered is not "Don't know"


def test_a_title_is_finished_only_when_every_pick_has_an_answer(page, order):
    out = run(page, """const t = b.open(), seen = [];
      const titles = t.rows().map(r => r.title);
      for (const title of titles.slice(0, 5)) t.answer(title, "Don't know");
      seen.push([t.label('count'), t.label('next')]);
      t.answer(titles[5], 'Bad');
      seen.push([t.label('count'), t.label('next')]);
      return seen;""")
    assert out["result"] == [["Title 1 of 4 · 0 finished", "Skip"], ["Title 1 of 4 · 1 finished", "Next"]]


# ---- where it opens, and the jump ----
@pytest.mark.parametrize("done, opens, finished", [
    ([], 0, 0), ([0], 1, 1), ([0, 1], 2, 2), ([0, 2], 1, 2), ([1, 2, 3], 0, 3), ([0, 1, 2], 3, 3), ([0, 1, 2, 3], 0, 4),
])
def test_it_opens_at_the_first_unfinished_title(page, order, done, opens, finished):
    new = new_text({order[k]: full_marks(order[k]) for k in done})
    out = run(page, """const t = b.open(); return [t.heading(), t.label('count')];""", new=new)
    assert out["result"] == [TITLE[order[opens]], f"Title {opens + 1} of 4 · {finished} finished"]


def test_a_title_with_one_pick_unanswered_is_where_it_opens(page, order):
    ratings = {s: full_marks(s) for s in order}
    del ratings[order[2]][shown(order[2])[3]]
    out = run(page, "return b.open().heading();", new=new_text(ratings))
    assert out["result"] == TITLE[order[2]]


def test_the_jump_goes_to_the_next_unfinished_title_and_round_again(page, order):
    new = new_text({order[1]: full_marks(order[1])})
    out = run(page, """const t = b.open(), seen = [t.heading()];
      for (let k = 0; k < 3; k++) { t.press('jump'); seen.push(t.heading()); }
      return {seen, label: t.label('jump'), disabled: t.disabled('jump')};""", new=new)
    assert out["result"] == {"seen": [TITLE[order[k]] for k in (0, 2, 3, 0)], "label": "Next unfinished",
                             "disabled": False}


def test_the_jump_is_off_when_no_other_title_is_unfinished(page, order):
    new = new_text({s: full_marks(s) for s in order[:3]})
    out = run(page, """const t = b.open(), seen = [[t.heading(), t.disabled('jump')]];
      t.press('back'); seen.push([t.heading(), t.disabled('jump')]);
      t.press('jump'); seen.push([t.heading(), t.disabled('jump')]);
      for (const r of t.rows()) t.answer(r.title, 'Good');
      seen.push([t.heading(), t.disabled('jump')]);
      return seen;""", new=new)
    last = TITLE[order[3]]
    assert out["result"] == [[last, True], [TITLE[order[2]], False], [last, True], [last, True]]


def test_back_and_next_stop_at_the_ends(page, order):
    out = run(page, """const t = b.open(), seen = [];
      t.press('back');
      for (let k = 0; k < 5; k++) { seen.push([t.heading(), t.disabled('back'), t.disabled('next')]); t.press('next'); }
      return seen;""")
    ends = [(0, True, False), (1, False, False), (2, False, False), (3, False, True), (3, False, True)]
    assert out["result"] == [[TITLE[order[k]], back, nxt] for k, back, nxt in ends]


# ---- answers to what is no longer shown ----
def test_answers_no_longer_shown_are_kept_and_exported_but_not_shown(page):
    ratings = {ORCHARD: {DROPPED: 2}, GONE: {EMBER: 1}}
    out = run(page, """const t = b.open(); go(t, v.orchard);
      const titles = t.rows().map(r => r.title), count = t.label('count');
      t.answer(v.low, 'Good');
      return {titles, count, file: t.export()};""", new=new_text(ratings, [GONE]),
              v={"orchard": TITLE[ORCHARD], "low": TITLE[LOW]})
    want = {ORCHARD: {DROPPED: 2, LOW: 2}, GONE: {EMBER: 1}}
    assert out["result"]["titles"] == [TITLE[p] for p in shown_in_page_order(page, ORCHARD)]
    assert TITLE[DROPPED] not in out["result"]["titles"]
    assert out["result"]["count"].endswith("· 0 finished")
    assert stored(out)["ratings"] == want
    assert file_of(out["result"]["file"])["ratings"] == want


def shown_in_page_order(page, start):
    return [i["id"] for s in screens_of(page) if s["id"] == start for g in s["groups"] for i in g["items"]]


# ---- two tabs ----
def test_answers_from_two_tabs_are_both_kept(page, order):
    x, y = shown(order[0])[:2]
    out = run(page, """const a = b.open(), c = b.open();
      a.answer(v.x, 'Great'); c.answer(v.y, 'Bad'); a.answer(v.x, 'Great');
      return {a: a.export(), c: c.export(), seenByA: a.pressed(v.y), seenByC: c.pressed(v.x)};""",
              v={"x": TITLE[x], "y": TITLE[y]})
    want = {order[0]: {x: 3, y: 0}}
    got = out["result"]
    assert stored(out)["ratings"] == want
    assert file_of(got["a"])["ratings"] == want and file_of(got["c"])["ratings"] == want
    assert (got["seenByA"], got["seenByC"]) == (["Bad"], ["Great"])


def test_a_tab_never_writes_back_an_answer_it_only_remembers(page, order):
    x, y = shown(order[0])[:2]
    out = run(page, """const a = b.open(), c = b.open();      // both show x as Great
      a.answer(v.x, 'Bad');
      const stale = c.pressed(v.x);
      c.answer(v.y, 'Good');
      return {stale, now: c.pressed(v.x), file: c.export()};""",
              new=new_text({order[0]: {x: 3}}), v={"x": TITLE[x], "y": TITLE[y]})
    assert out["result"]["stale"] == ["Great"] and out["result"]["now"] == ["Bad"]
    assert stored(out)["ratings"] == {order[0]: {x: 0, y: 2}}
    assert file_of(out["result"]["file"])["ratings"] == {order[0]: {x: 0, y: 2}}


def test_while_storage_works_the_later_click_on_one_pick_wins_whichever_tab_it_is_in(page, order):
    x, y = shown(order[0])[:2]
    out = run(page, """const a = b.open(), c = b.open();
      a.answer(v.x, 'Great'); c.answer(v.x, 'Similar'); a.answer(v.y, 'Good'); return a.pressed(v.x);""",
              v={"x": TITLE[x], "y": TITLE[y]})
    assert out["result"] == ["Similar"]
    assert stored(out)["ratings"] == {order[0]: {x: 1, y: 2}}


def test_save_moving_and_jumping_see_what_the_other_tab_did(page, order):
    x = shown(order[0])[0]
    out = run(page, """const a = b.open(), saver = b.open(), mover = b.open(), jumper = b.open();
      a.answer(v.x, 'Good');
      const file = saver.export(), afterSave = saver.pressed(v.x);
      mover.press('next'); mover.press('back');
      for (const r of a.rows()) a.answer(r.title, 'Good');
      a.press('next');
      for (const r of a.rows()) a.answer(r.title, 'Good');
      jumper.press('jump');
      return {file, afterSave, moved: mover.pressed(v.x), jumped: jumper.heading()};""", v={"x": TITLE[x]})
    got = out["result"]
    assert file_of(got["file"])["ratings"] == {order[0]: {x: 2}}
    assert got["afterSave"] == ["Good"] and got["moved"] == ["Good"]
    assert got["jumped"] == TITLE[order[2]]  # the second title was finished in the other tab


def test_the_jump_stays_put_when_the_other_tab_has_finished_everything(page, order):
    out = run(page, """const a = b.open(), c = b.open(), before = [c.heading(), c.disabled('jump')];
      do { for (const r of a.rows()) a.answer(r.title, 'Good'); if (a.disabled('next')) break; a.press('next'); }
      while (true);
      c.press('jump');
      return {before, after: [c.heading(), c.disabled('jump')], count: c.label('count')};""")
    first = TITLE[order[0]]
    assert out["result"] == {"before": [first, False], "after": [first, True], "count": "Title 1 of 4 · 4 finished"}


def test_an_answer_from_the_old_page_is_copied_at_the_next_click(page, order):
    x, y = shown(order[0])[:2]
    later = old_text({order[0]: {y: 2}})
    out = run(page, """const t = b.open(); b.put('blind-ratings-v1', v.later); t.answer(v.x, 'Bad');
      return t.pressed(v.y);""", v={"later": later, "x": TITLE[x], "y": TITLE[y]}, old_after=later)
    assert out["result"] == ["Great"]
    assert stored(out) == {"ratings": {order[0]: {y: 3, x: 0}}, "rated_before_text_model": [order[0]]}


# ---- storage blocked or full ----
@pytest.mark.parametrize("flag", ["blocked", "unreadable"])
def test_blocked_storage_says_so_and_still_takes_answers(page, order, flag):
    x = shown(order[0])[0]
    new = new_text({order[0]: {x: 3}})
    out = run(page, """const t = b.open(), y = t.rows()[1].title, warning = t.warning();
      t.answer(y, 'Good'); t.press('next'); t.press('back');
      return {warning, kept: t.pressed(y), file: t.export()};""",
              old=old_text({order[0]: {x: 2}}), new=new, **{flag: True})
    got = out["result"]
    assert NOT_SAVED in got["warning"] and "Save ratings" in got["warning"] and UNREAD not in got["warning"]
    assert got["kept"] == ["Good"]
    assert file_of(got["file"])["ratings"] == {order[0]: {shown_in_page_order(page, order[0])[1]: 2}}
    assert out["storage"][NEW] == new and out["ops"] == []  # what can't be read is not written over


def test_full_storage_says_so_keeps_the_answers_and_saves_them_once_there_is_room(page, order):
    x, y, z = shown(order[0])[:3]
    out = run(page, """const t = b.open(), first = t.warning();
      b.full = true;
      t.answer(v.x, 'Bad');                        // over a stored Great
      t.answer(v.y, 'Good');
      const warning = t.warning();
      t.press('next'); t.press('back');
      const kept = [t.pressed(v.x), t.pressed(v.y)], file = t.export(), held = b.get('blind-ratings-v2');
      b.full = false;
      t.answer(v.z, 'Similar');
      return {first, warning, kept, file, held, after: t.warning()};""",
              new=new_text({order[0]: {x: 3}}), v={"x": TITLE[x], "y": TITLE[y], "z": TITLE[z]})
    got = out["result"]
    assert got["first"] == "" and NOT_SAVED in got["warning"] and "Save ratings" in got["warning"]
    assert got["kept"] == [["Bad"], ["Good"]]
    assert file_of(got["file"])["ratings"] == {order[0]: {x: 0, y: 2}}
    assert json.loads(got["held"])["ratings"] == {order[0]: {x: 3}}
    assert stored(out)["ratings"] == {order[0]: {x: 0, y: 2, z: 1}} and got["after"] == ""


def test_full_storage_is_reported_on_opening_and_old_answers_still_show(page):
    old = old_text({ORCHARD: {LOW: 2}})
    out = run(page, """const t = b.open(); go(t, v.orchard);
      return {warning: t.warning(), low: t.pressed(v.low), file: t.export()};""",
              old=old, v={"orchard": TITLE[ORCHARD], "low": TITLE[LOW]}, full=True)
    assert NOT_SAVED in out["result"]["warning"] and out["result"]["low"] == ["Great"]
    assert file_of(out["result"]["file"]) == {"version": 2, "ratings": {ORCHARD: {LOW: 3}},
                                              "rated_before_text_model": [ORCHARD]}
    assert out["storage"] == {OLD: old}


def test_once_saved_an_answer_is_not_put_back_over_a_later_one(page, order):
    x, y = shown(order[0])[:2]
    out = run(page, """const a = b.open(), c = b.open();
      b.full = true; a.answer(v.x, 'Bad'); b.full = false;
      a.answer(v.y, 'Good');                       // x is written now
      c.answer(v.x, 'Similar');
      a.press('next'); a.press('back');
      return a.pressed(v.x);""", v={"x": TITLE[x], "y": TITLE[y]})
    assert out["result"] == ["Similar"]
    assert stored(out)["ratings"] == {order[0]: {x: 1, y: 2}}


# ---- a click that could not be stored at once ----
UNSET = "nothing stored"  # None is "Don't know", which is an answer
LABEL = {3: "Great", 2: "Good", 1: "Similar", 0: "Bad", None: "Don't know"}
MOVE = "a.press('next'); a.press('back')"


def holding(start, pick, value):
    return new_text({start: {} if value == UNSET else {pick: value}})


@pytest.mark.parametrize("action", [MOVE, "a.export()", "a.answer(v.y, 'Good')"], ids=["move", "save", "answer"])
@pytest.mark.parametrize("before, after", [(3, 1), (UNSET, 1), (UNSET, None), (None, 1), (3, None), (None, 3)])
def test_an_unsaved_click_is_dropped_if_the_stored_answer_has_changed_since(page, order, before, after, action):
    x, y = shown(order[0])[:2]
    out = run(page, f"""const a = b.open(), c = b.open();
      b.full = true; a.answer(v.x, 'Bad'); const warned = a.warning(); b.full = false;
      c.answer(v.x, v.later); const quiet = c.warning();
      {action};
      return {{warned, quiet, shown: a.pressed(v.x), then: a.warning(), file: a.export()}};""",
              new=holding(order[0], x, before), v={"x": TITLE[x], "y": TITLE[y], "later": LABEL[after]})
    got = out["result"]
    assert NOT_SAVED in got["warned"] and got["quiet"] == got["then"] == ""
    assert got["shown"] == [LABEL[after]]
    assert stored(out)["ratings"][order[0]][x] == after
    assert file_of(got["file"])["ratings"][order[0]][x] == after


@pytest.mark.parametrize("meanwhile", ["", "c.answer(v.y, 'Good');"], ids=["nobody", "another pick"])
@pytest.mark.parametrize("before", [UNSET, None, 3])
def test_an_unsaved_click_is_stored_if_nobody_else_has_answered_that_pick(page, order, before, meanwhile):
    x, y = shown(order[0])[:2]
    out = run(page, f"""const a = b.open(), c = b.open();
      b.full = true; a.answer(v.x, 'Bad'); b.full = false;
      {meanwhile}
      {MOVE};
      return a.pressed(v.x);""", new=holding(order[0], x, before), v={"x": TITLE[x], "y": TITLE[y]})
    assert out["result"] == ["Bad"]
    assert stored(out)["ratings"] == {order[0]: {x: 0, **({y: 2} if meanwhile else {})}}


def test_the_last_of_two_unsaved_clicks_on_one_pick_is_stored(page, order):
    x = shown(order[0])[0]
    out = run(page, f"""const a = b.open();
      b.full = true; a.answer(v.x, 'Bad'); a.answer(v.x, 'Good'); b.full = false;
      {MOVE};
      return a.pressed(v.x);""", new=holding(order[0], x, 3), v={"x": TITLE[x]})
    assert out["result"] == ["Good"]
    assert stored(out)["ratings"] == {order[0]: {x: 2}}


@pytest.mark.parametrize("still_full", [False, True], ids=["room", "full again"])
def test_a_click_made_after_the_other_tabs_answer_goes_over_it(page, order, still_full):
    x = shown(order[0])[0]
    out = run(page, f"""const a = b.open(), c = b.open();
      b.full = true; a.answer(v.x, 'Bad'); b.full = false;
      c.answer(v.x, 'Similar');
      b.full = v.full; a.answer(v.x, 'Good'); b.full = false;
      {MOVE};
      return a.pressed(v.x);""", new=holding(order[0], x, 3), v={"x": TITLE[x], "full": still_full})
    assert out["result"] == ["Good"]
    assert stored(out)["ratings"] == {order[0]: {x: 2}}


@pytest.mark.parametrize("first, second, kept", [("a", "c", "Bad"), ("c", "a", "Similar")])
def test_of_two_unsaved_clicks_on_one_pick_the_tab_that_acts_first_wins(page, order, first, second, kept):
    """Tab a clicks before tab c. Which of them stores first decides, not which clicked later."""
    x = shown(order[0])[0]
    out = run(page, f"""const a = b.open(), c = b.open();
      b.full = true; a.answer(v.x, 'Bad'); c.answer(v.x, 'Similar'); b.full = false;
      for (const t of [{first}, {second}]) {{ t.press('next'); t.press('back'); }}
      return [a.pressed(v.x), c.pressed(v.x)];""", new=holding(order[0], x, 3), v={"x": TITLE[x]})
    assert out["result"] == [[kept], [kept]]
    assert stored(out)["ratings"] == {order[0]: {x: {"Bad": 0, "Similar": 1}[kept]}}


@pytest.mark.parametrize("meanwhile", ["c.answer(v.x, 'Great');", "c.answer(v.x, 'Similar'); c.answer(v.x, 'Great');"],
                         ids=["the same again", "changed and back"])
def test_an_answer_left_as_it_was_does_not_stop_an_unsaved_click(page, order, meanwhile):
    """The limit of comparing values: it can't be told from no click at all."""
    x = shown(order[0])[0]
    out = run(page, f"""const a = b.open(), c = b.open();
      b.full = true; a.answer(v.x, 'Bad'); b.full = false;
      {meanwhile}
      {MOVE};
      return a.pressed(v.x);""", new=holding(order[0], x, 3), v={"x": TITLE[x]})
    assert out["result"] == ["Bad"]
    assert stored(out)["ratings"] == {order[0]: {x: 0}}


def test_an_unsaved_click_is_not_dropped_because_storage_lost_the_answer(page, order):
    """With the old key still holding its own, different, answer for the pick, as after a rebuild."""
    x = shown(order[0])[0]
    out = run(page, f"""const a = b.open();
      b.full = true; a.answer(v.x, 'Good');
      b.put('blind-ratings-v2', v.empty); {MOVE};   // emptied, and looked at while still full
      b.put('blind-ratings-v2', v.back); b.full = false; {MOVE};
      return a.pressed(v.x);""", old=old_text({order[0]: {x: 0}}), new=holding(order[0], x, 3),
              v={"x": TITLE[x], "empty": new_text({}), "back": holding(order[0], x, 3)})
    assert out["result"] == ["Good"]
    assert stored(out)["ratings"] == {order[0]: {x: 2}}


def test_a_dropped_click_is_gone_and_takes_no_other_with_it(page, order):
    x, y = shown(order[0])[:2]
    out = run(page, f"""const a = b.open(), c = b.open();
      b.full = true; a.answer(v.x, 'Bad'); a.answer(v.y, 'Similar'); b.full = false;
      c.answer(v.x, 'Similar');
      b.full = true; {MOVE};                       // x is dropped here, y still waits
      b.full = false; c.answer(v.x, 'Great');      // back to what a saw at its click
      {MOVE};
      return [a.pressed(v.x), a.pressed(v.y)];""", new=new_text({order[0]: {x: 3, y: 3}}),
              v={"x": TITLE[x], "y": TITLE[y]})
    assert out["result"] == [["Great"], ["Similar"]]
    assert stored(out)["ratings"] == {order[0]: {x: 3, y: 1}}


def test_a_stored_click_is_not_put_back_when_the_other_tab_restores_the_earlier_answer(page, order):
    x = shown(order[0])[0]
    out = run(page, f"""const a = b.open(), c = b.open();
      a.answer(v.x, 'Bad'); c.answer(v.x, 'Great');
      {MOVE};
      return a.pressed(v.x);""", new=holding(order[0], x, 3), v={"x": TITLE[x]})
    assert out["result"] == ["Great"]
    assert stored(out)["ratings"] == {order[0]: {x: 3}}


@pytest.mark.parametrize("appears", ["before opening", "after opening"])
@pytest.mark.parametrize("copied", ["", "c.press('next');"], ids=["not copied", "copied by the other tab"])
def test_a_click_wins_over_an_old_answer_that_had_not_been_copied(page, order, appears, copied):
    """The old answer is Great, in the old key only; the click is made while the new key can't be written."""
    x = shown(order[0])[0]
    later = old_text({order[0]: {x: 2}})
    out = run(page, f"""b.full = true;
      if (v.early) b.put('blind-ratings-v1', v.later);
      const a = b.open(), c = b.open();
      if (!v.early) b.put('blind-ratings-v1', v.later);
      a.answer(v.x, 'Bad'); b.full = false;
      {copied}
      {MOVE};
      return a.pressed(v.x);""",
              v={"x": TITLE[x], "later": later, "early": appears == "before opening"}, old_after=later)
    assert out["result"] == ["Bad"]
    assert stored(out)["ratings"] == {order[0]: {x: 0}}


@pytest.mark.parametrize("flag", ["blocked", "unreadable"])
@pytest.mark.parametrize("earlier, later, kept", [
    ("", "", 0),                                     # nobody else: the click is stored
    ("", "c.answer(v.x, 'Similar');", 1),            # changed after the click
    ("c.answer(v.x, 'Similar');", "", 1),            # changed before it, but this tab had not read that
], ids=["untouched", "changed after", "changed before, unread"])
def test_a_click_while_storage_cannot_be_read_goes_only_over_what_the_tab_had_read(page, order, flag, earlier, later,
                                                                                   kept):
    x = shown(order[0])[0]
    out = run(page, f"""const a = b.open(), c = b.open();
      {earlier}
      b[v.flag] = true; a.answer(v.x, 'Bad'); const held = a.pressed(v.x); b[v.flag] = false;
      {later}
      {MOVE};
      return [held, a.pressed(v.x)];""", new=holding(order[0], x, 3), v={"x": TITLE[x], "flag": flag})
    assert out["result"] == [["Bad"], [LABEL[kept]]]
    assert stored(out)["ratings"] == {order[0]: {x: kept}}


def test_a_tab_that_never_read_storage_only_fills_what_the_new_key_lacks(page, order):
    x, y, z = shown(order[0])[:3]
    old = old_text({order[0]: {z: 2}})  # not copied yet: a click goes over it, as with storage working
    out = run(page, f"""b.blocked = true; const a = b.open();
      a.answer(v.x, 'Bad'); a.answer(v.y, 'Good'); a.answer(v.z, 'Similar'); b.blocked = false;
      {MOVE};
      const seen = [a.pressed(v.x), a.pressed(v.y), a.pressed(v.z)];
      a.answer(v.x, 'Bad');                        // made with the stored answer read: it counts
      return [seen, a.pressed(v.x)];""",
              old=old, new=new_text({order[0]: {x: 3}}), v={"x": TITLE[x], "y": TITLE[y], "z": TITLE[z]})
    assert out["result"] == [[["Great"], ["Good"], ["Similar"]], ["Bad"]]
    assert stored(out)["ratings"] == {order[0]: {x: 0, y: 2, z: 1}}


def test_a_click_is_compared_with_what_the_tab_itself_last_stored(page, order):
    x = shown(order[0])[0]
    out = run(page, f"""const a = b.open();
      a.answer(v.x, 'Bad');                        // stored: nothing reads it back before storage goes
      b.blocked = true; a.answer(v.x, 'Similar'); b.blocked = false;
      {MOVE};
      return a.pressed(v.x);""", new=holding(order[0], x, 3), v={"x": TITLE[x]})
    assert out["result"] == ["Similar"]
    assert stored(out)["ratings"] == {order[0]: {x: 1}}


def test_clicks_made_while_full_and_then_blocked_are_all_stored(page, order):
    x, y, z = shown(order[0])[:3]
    out = run(page, f"""const a = b.open();
      b.full = true; a.answer(v.x, 'Bad'); a.answer(v.y, 'Good');
      b.blocked = true; a.answer(v.x, 'Similar'); a.answer(v.z, 'Great'); b.blocked = false; b.full = false;
      {MOVE};
      return [a.pressed(v.x), a.pressed(v.y), a.pressed(v.z)];""",
              new=holding(order[0], x, 3), v={"x": TITLE[x], "y": TITLE[y], "z": TITLE[z]})
    assert out["result"] == [["Similar"], ["Good"], ["Great"]]
    assert stored(out)["ratings"] == {order[0]: {x: 1, y: 2, z: 3}}


# ---- damaged storage ----
UNREADABLE = ['{"ratings":{', "not json", "", "null", "7", '"text"', "[]", "{}", '{"R":{},"i":0}',
              '{"ratings":[]}', '{"ratings":null}', '{"ratings":"movie"}',
              '{"ratings":[{"tv:Low Water":0}]}']  # a list is not read as if its places were titles


@pytest.mark.parametrize("raw", UNREADABLE)
def test_an_unreadable_new_key_is_kept_aside_and_the_page_carries_on(page, order, raw):
    """Looks at the screen it opens on, before any move or click reads storage again."""
    x = shown(order[0])[0]
    out = run(page, "const t = b.open(); return [t.heading(), t.pressed(v.x), t.warning()];",
              old=old_text({order[0]: {x: 2}}), new=raw, v={"x": TITLE[x]})
    heading, pressed, warning = out["result"]
    assert (heading, pressed) == (TITLE[order[0]], ["Great"])
    assert UNREAD in warning and NOT_SAVED not in warning
    assert out["storage"][f"{NEW}-damaged-1"] == raw
    assert stored(out) == {"ratings": {order[0]: {x: 3}}, "rated_before_text_model": [order[0]]}


@pytest.mark.parametrize("bad", [
    {ORCHARD: {LOW: 3, COPPER: "Great"}}, {ORCHARD: {LOW: 3, COPPER: 4}}, {ORCHARD: {LOW: 3, COPPER: True}},
    {ORCHARD: {LOW: 3, COPPER: "2"}}, {ORCHARD: {LOW: 3, COPPER: 1.5}}, {ORCHARD: {LOW: 3, COPPER: -1}},
    {ORCHARD: {LOW: 3}, SALT: 5}, {ORCHARD: {LOW: 3}, SALT: [2]}, {ORCHARD: {LOW: 3}, SALT: None},
])
def test_what_can_be_read_of_a_damaged_new_key_is_kept(page, bad):
    raw = new_text(bad, [ORCHARD])
    out = run(page, "const t = b.open(); return [t.warning(), t.export()];", new=raw)
    warning, file = out["result"]
    assert UNREAD in warning
    assert out["storage"][f"{NEW}-damaged-1"] == raw
    assert stored(out) == {"ratings": {ORCHARD: {LOW: 3}}, "rated_before_text_model": [ORCHARD]}
    assert file_of(file)["ratings"] == {ORCHARD: {LOW: 3}}


@pytest.mark.parametrize("before", ["movie:x", {"0": "movie:x"}, [ORCHARD, 3], 5, None])
def test_a_damaged_record_of_earlier_titles_is_made_again_from_the_old_key(page, before):
    raw = json.dumps({"ratings": {SALT: {LOW: 1}}, "rated_before_text_model": before})
    out = run(page, "return b.open().warning();", old=old_text({ORCHARD: {LOW: 2}}), new=raw)
    assert UNREAD in out["result"] and out["storage"][f"{NEW}-damaged-1"] == raw
    assert stored(out) == {"ratings": {ORCHARD: {LOW: 3}, SALT: {LOW: 1}}, "rated_before_text_model": [ORCHARD]}


@pytest.mark.parametrize("ratings", [7, None, [ORCHARD]])
def test_a_record_of_earlier_titles_that_can_be_read_is_kept_when_the_answers_cannot(page, ratings):
    raw = json.dumps({"ratings": ratings, "rated_before_text_model": [HARBOUR]})
    out = run(page, "return b.open().warning();", old=old_text({ORCHARD: {LOW: 2}}), new=raw)
    assert UNREAD in out["result"] and out["storage"][f"{NEW}-damaged-1"] == raw
    assert stored(out) == {"ratings": {ORCHARD: {LOW: 3}}, "rated_before_text_model": [HARBOUR]}


def test_a_later_damaged_value_never_replaces_what_was_kept_aside(page):
    first, second = '{"ratings":{', "[second]"
    out = run(page, """b.open(); b.open();
      b.put('blind-ratings-v2', v.first); b.open();          // the same again: no second copy
      const once = Object.keys(b.dump()).sort();
      b.put('blind-ratings-v2', v.second); const t = b.open();
      return {once, warning: t.warning()};""", new=first, v={"first": first, "second": second})
    assert out["result"]["once"] == [NEW, f"{NEW}-damaged-1"]
    assert out["storage"][f"{NEW}-damaged-1"] == first and out["storage"][f"{NEW}-damaged-2"] == second
    assert sorted(out["storage"]) == [NEW, f"{NEW}-damaged-1", f"{NEW}-damaged-2"]
    assert UNREAD in out["result"]["warning"]


def test_damaged_text_that_was_already_kept_aside_does_not_stop_saving(page):
    """As after a session in which the copy was made and the cleaned value then didn't fit."""
    raw = "junk"
    out = run(page, "return b.open().warning();", new=raw, keep={f"{NEW}-damaged-1": raw})
    assert UNREAD in out["result"] and NOT_SAVED not in out["result"]
    assert stored(out) == {"ratings": {}} and sorted(out["storage"]) == [NEW, f"{NEW}-damaged-1"]


def test_what_a_tab_has_seen_is_written_again_if_the_stored_value_is_spoiled(page, order):
    x, y = shown(order[0])[:2]
    out = run(page, """const t = b.open(); b.put('blind-ratings-v2', 'junk'); t.answer(v.y, 'Bad');
      return [t.pressed(v.x), t.warning()];""", new=new_text({order[0]: {x: 3}}, [HARBOUR]),
              v={"x": TITLE[x], "y": TITLE[y]})
    pressed, warning = out["result"]
    assert pressed == ["Great"] and UNREAD in warning
    assert stored(out) == {"ratings": {order[0]: {x: 3, y: 0}}, "rated_before_text_model": [HARBOUR]}
    assert out["storage"][f"{NEW}-damaged-1"] == "junk"


def test_what_a_tab_has_seen_is_still_exported_if_storage_stops_answering(page, order):
    x, y = shown(order[0])[:2]
    out = run(page, """const t = b.open(); b.unreadable = true; t.answer(v.y, 'Bad');
      return [t.warning(), t.export()];""", new=new_text({order[0]: {x: 3}}, [HARBOUR]),
              v={"x": TITLE[x], "y": TITLE[y]})
    warning, file = out["result"]
    assert NOT_SAVED in warning
    assert file_of(file) == {"version": 2, "ratings": {order[0]: {x: 3, y: 0}}, "rated_before_text_model": [HARBOUR]}


@pytest.mark.parametrize("key", [NEW, OLD])
def test_the_page_goes_on_saying_that_something_was_kept_aside(page, key):
    """After the first load the new key is clean again, and a note shown once could easily be missed."""
    out = run(page, "return b.open().warning();", keep={f"{key}-damaged-1": "junk"}, new=new_text({}))
    assert UNREAD in out["result"] and NOT_SAVED not in out["result"]


def test_a_damaged_value_that_cannot_be_copied_is_never_written_over(page, order):
    x, y = shown(order[0])[:2]
    raw = new_text({order[0]: {x: 3, y: "junk" * 100}})  # the cleaned value would fit, a second copy would not
    out = run(page, """b.quota = b.size() + 100;
      const t = b.open(), warning = t.warning();
      t.answer(v.y, 'Good');
      return {warning, after: t.warning(), x: t.pressed(v.x), file: t.export()};""",
              new=raw, v={"x": TITLE[x], "y": TITLE[y]})
    got = out["result"]
    for warning in (got["warning"], got["after"]):
        assert NOT_SAVED in warning and UNREAD in warning
    assert got["x"] == ["Great"]
    assert file_of(got["file"])["ratings"] == {order[0]: {x: 3, y: 2}}
    assert out["storage"] == {NEW: raw}


@pytest.mark.parametrize("raw", ['{"R":{', "not json", "", "null", "[]", "{}", '{"i":3}', '{"R":[]}', '{"R":7}',
                                 '{"ratings":{}}'])
def test_an_unreadable_old_key_is_left_as_it_is_and_copied_aside(page, raw):
    out = run(page, """const t = b.open(); b.open(); t.answer(t.rows()[0].title, 'Good');
      return [t.warning(), t.export()];""", old=raw)
    warning, file = out["result"]
    assert UNREAD in warning and NOT_SAVED not in warning
    assert out["storage"][f"{OLD}-damaged-1"] == raw and f"{OLD}-damaged-2" not in out["storage"]
    assert f"{NEW}-damaged-1" not in out["storage"]
    assert len(file_of(file)["ratings"]) == 1


def test_what_can_be_read_of_a_damaged_old_key_is_carried_over(page):
    old = old_text({ORCHARD: {LOW: 2, COPPER: 3, WIDOW: "Great"}, SALT: 7, HARBOUR: {FERRY: None}})
    out = run(page, "return b.open().warning();", old=old)
    assert UNREAD in out["result"]  # 3 is not on the old page's scale
    assert out["storage"][f"{OLD}-damaged-1"] == old
    assert stored(out) == {"ratings": {ORCHARD: {LOW: 3}, HARBOUR: {FERRY: None}},
                           "rated_before_text_model": [ORCHARD, HARBOUR]}


def test_an_old_key_that_cannot_be_copied_aside_does_not_stop_saving(page):
    old = "junk" * 100
    out = run(page, """b.quota = b.size() + 100; const t = b.open(); t.answer(t.rows()[0].title, 'Good');
      return t.warning();""", old=old)
    assert UNREAD in out["result"] and NOT_SAVED not in out["result"]
    assert len(stored(out)["ratings"]) == 1 and f"{OLD}-damaged-1" not in out["storage"]


# ---- reloading ----
@pytest.mark.parametrize("old, new", [
    (None, None),
    (old_text(OLD_ANSWERS), None),
    (old_text(OLD_ANSWERS), new_text({SALT: {LOW: 1}, ORCHARD: {TIDE: 2, LOW: 0}}, [SALT])),
    (old_text({ORCHARD: {LOW: 2}}), "junk"),
    ("junk", new_text({SALT: {LOW: 1}})),
], ids=["first visit", "old only", "both", "damaged new", "damaged old"])
def test_reload_after_reload_changes_nothing(page, old, new):
    out = run(page, """const t = b.open(), r = t.rows()[2].title; t.answer(r, 'Similar');
      b.open();
      const settled = JSON.stringify(b.dump()), writes = b.ops.length;
      const again = b.open(); b.open();
      return {same: JSON.stringify(b.dump()) === settled, more: b.ops.length - writes};""", old=old, new=new)
    assert out["result"] == {"same": True, "more": 0}


# ---- what the page shows ----
def test_every_title_has_its_description_shown_as_text(page, order):
    out = run(page, """const t = b.open(), seen = [];
      for (const heading of v) {
        go(t, heading);
        seen.push({rows: t.rows(), start: t.elements().filter(e => e.class === 'about')[0].text,
                   link: t.elements().filter(e => e.tag === 'a')[0],
                   images: t.elements().filter(e => e.tag === 'img' || e.tag === 'script').length});
      }
      return seen;""", v=[TITLE[s] for s in order])
    for start, got in zip(order, out["result"], strict=True):
        assert got["start"] == ABOUT[start] and got["link"]["text"] == TITLE[start] and got["images"] == 0
        assert {r["title"]: r["about"] for r in got["rows"]} == {TITLE[p]: ABOUT[p] for p in shown(start)}
        assert all(r["aboutTags"] == 0 for r in got["rows"])


def test_every_title_links_to_its_article(page, order):
    out = run(page, """const t = b.open(); go(t, v.salt);
      return t.elements().filter(e => e.tag === 'a').map(e => [e.text, e.href]);""", v={"salt": TITLE[SALT]})
    links = dict(out["result"])
    wiki = "https://en.wikipedia.org/wiki/"
    assert links["Salt & Iron"] == wiki + "Salt_%26_Iron"
    assert links["Copper Fields"] == wiki + "Copper_Fields_(TV_series)"
    assert links["七つの灯"] == wiki + "%E4%B8%83%E3%81%A4%E3%81%AE%E7%81%AF"
    assert len(links) == 7


def test_the_scale_and_the_minimum_are_stated(page, order):
    out = run(page, """const t = b.open(); return t.text();""")
    text = out["result"]
    for said in ("Great: would recommend it at once", "Good: clearly shares something that matters",
                 "Similar: some overlap, wouldn’t recommend it for that", "Bad: not a match",
                 "Don’t know: you can’t judge it, even with the description", "for someone who loved it",
                 "Judge the match, not how much you like the title", "finished when every pick has an answer", "at least 30 finished titles",
                 "more is better", "may not count", "first verdict is final once scored"):
        assert said.replace("’", "'") in text.replace("’", "'"), said
    assert "OK" not in text  # nothing earlier to speak of on a first visit


def test_each_screen_says_what_was_logged_and_names_its_groups(page, order):
    out = run(page, """const t = b.open(), seen = [];
      for (const heading of v) { go(t, heading);
        seen.push([t.elements().filter(e => e.tag === 'p')[0].text,
                   t.elements().filter(e => e.tag === 'h2').map(e => e.text)]); }
      return seen;""", v=[TITLE[s] for s in order])
    names = {"movie": "Movies", "tv": "TV and anime", "book": "Books and manga", "game": "Games"}
    kinds = {"movie": "movie", "tv": "show", "book": "book", "game": "game"}
    want = [[f"You logged this {kinds[s.split(':')[0]]}", [names[m] for m in MEDIA if m != s.split(":")[0]]]
            for s in order]
    assert out["result"] == want


def test_the_note_about_ok_is_the_same_on_every_title_once_there_are_old_answers(page, order):
    out = run(page, """const t = b.open(), seen = [];
      for (const heading of v) { go(t, heading); seen.push(t.elements().filter(e => e.class === 'dim scale-note')
        .map(e => e.text)); }
      return seen;""", old=old_text({ORCHARD: {LOW: 1}}), v=[TITLE[s] for s in order])
    notes = out["result"]
    assert len(notes[0]) == 1 and "“OK”" in notes[0][0] and notes == [notes[0]] * 4


def test_wikipedia_is_credited(page):
    static = re.sub(r"(?s)<script>.*</script>", "", page.read_text(encoding="utf-8"))
    credit = re.search(r'(?s)<p class="[^"]*credit[^"]*">(.*?)</p>', static)[1]
    assert "descriptions" in credit and "shortened" in credit and "CC BY-SA 4.0" in credit and "Wikipedia" in credit
    assert 'href="https://creativecommons.org/licenses/by-sa/4.0/"' in credit
    assert 'href="https://en.wikipedia.org/"' in credit


def test_the_page_names_no_method_and_tells_no_pick_apart(page):
    source = TEMPLATE.read_text(encoding="utf-8")
    assert not re.search(r"(?i)chatbot|profile|genre|embed|nomic|tf-?idf|claude|rival|answer.?key|\bscores\b", source)
    assert not re.search(r"(?i)new (pick|title)|added|newly", source)
    for s in screens_of(page):
        assert set(s) == {"id", "title", "page", "about", "medium", "groups"}
        for g in s["groups"]:
            assert set(g) == {"medium", "items"}
            assert all(set(i) == {"id", "title", "page", "about"} for i in g["items"])


def test_the_page_asks_nothing_of_any_server(page):
    source = TEMPLATE.read_text(encoding="utf-8")
    assert not re.search(r"\bfetch\(|XMLHttpRequest|sendBeacon|WebSocket|<link|<img|<iframe|@import|url\(|src=", source)


def test_the_scroll_padding_allows_for_the_tallest_warning(page):
    """The footer is the buttons, for which 180 px is left, and the warning, whose height is capped. This reads the
    style only; whether a browser lays it out so is for the REAL CHECK."""
    css = re.search(r"(?s)<style>(.*)</style>", page.read_text(encoding="utf-8"))[1]
    cap = re.search(r"#warn\{[^}]*max-height:(\d+)vh;overflow:auto[;}]", css)
    assert cap and f"html{{scroll-padding-bottom:calc({cap[1]}vh + 180px)}}" in css


# ---- the file it saves ----
def test_the_scorer_reads_the_saved_file(page, order):
    x = shown(SALT)[0]
    out = run(page, """const t = b.open(); go(t, v.salt); t.answer(v.x, 'Similar'); return t.export();""",
              old=old_text(OLD_ANSWERS), v={"salt": TITLE[SALT], "x": TITLE[x]})
    text = out["result"]["text"]
    assert list(json.loads(text)) == ["version", "ratings", "rated_before_text_model"]
    ratings, before, old = score.read_ratings(text.encode(), {r["id"] for r in ROWS})
    assert ratings == {**CARRIED, SALT: {x: 1}}
    assert sorted(before) == sorted([ORCHARD, HARBOUR, GONE]) and old is False


def test_the_keys_are_named_in_one_place_so_a_copy_can_use_others(page, tmp_path):
    """The REAL CHECK runs a copy whose storage can't touch the user's: one substitution must rename every key."""
    html = page.read_text(encoding="utf-8")
    assert html.count("blind-ratings") == 1 and html.count("PREFIX='blind-ratings'") == 1
    copy = tmp_path / "rate.html"
    copy.write_text(html.replace("PREFIX='blind-ratings'", "PREFIX='check-ratings'"), encoding="utf-8")
    real = old_text({ORCHARD: {LOW: 0}})
    out = run(copy, "const t = b.open(); go(t, v.orchard); return t.pressed(v.low);",
              old=real, keep={"check-ratings-v1": old_text({ORCHARD: {LOW: 2}}), "check-ratings-v2": "junk"},
              v={"orchard": TITLE[ORCHARD], "low": TITLE[LOW]})
    assert out["result"] == ["Great"]
    assert {k for _, k in out["ops"]} == {"check-ratings-v2", "check-ratings-v2-damaged-1"}
    assert NEW not in out["storage"]


# ---- the builder ----
NINE = [ORCHARD, HARBOUR, SALT, LANTERN, FERRY, LOW, WIDOW, EMBER, LAMPS]


def ids(page):
    return [s["id"] for s in screens_of(page)]


def test_the_order_of_titles_does_not_depend_on_how_many_picks_each_has(tmp_path):
    def uneven(start, medium):
        return PICKS[medium][:1] if len(start) % 2 else PICKS[medium]

    def whole(start, medium):
        return PICKS[medium]

    def one(start, medium):
        return PICKS[medium][:1]

    orders = [ids(build_site(tmp_path / str(k), picks=f, starts=NINE)) for k, f in enumerate((uneven, whole, one))]
    assert orders[0] == orders[1] == orders[2]
    assert sorted(orders[0]) == sorted(NINE) and orders[0] != NINE  # shuffled
    assert ids(build_site(tmp_path / "again", picks=uneven, starts=NINE)) == orders[0]  # and seeded


def test_the_build_writes_the_answer_key_for_exactly_what_the_page_shows(tmp_path):
    screens = screens_of(build_site(tmp_path))
    key = json.loads((tmp_path / "data" / "answer_key.json").read_text(encoding="utf-8"))
    assert sorted(key) == sorted(STARTS)
    for s in screens:
        picked = {p for by_medium in key[s["id"]].values() for ps in by_medium.values() for p in ps}
        assert sorted(key[s["id"]]) == sorted(score.METHODS) and picked == set(shown(s["id"]))
        assert picked == {i["id"] for g in s["groups"] for i in g["items"]}


def test_the_order_within_a_group_is_shuffled_and_seeded(tmp_path):
    first = screens_of(build_site(tmp_path / "a", starts=NINE))
    assert first == screens_of(build_site(tmp_path / "b", starts=NINE))
    pairs = [[i["id"] for i in g["items"]] for s in first for g in s["groups"]]
    assert {p == sorted(p) for p in pairs} == {True, False}  # neither always sorted nor always reversed


@pytest.mark.parametrize("missing", [TIDE, HARBOUR], ids=["a pick", "a starting title"])
@pytest.mark.parametrize("how", ["gone", "empty"])
def test_a_shown_title_without_a_description_stops_the_build_by_name(tmp_path, missing, how):
    about = dict(ABOUT)
    if how == "gone":
        del about[missing]
    else:
        about[missing] = ""
    with pytest.raises(SystemExit) as stopped:
        build_site(tmp_path, about=about)
    assert str(stopped.value) == f"data/descriptions.json has no description for: {missing}"
    assert not (tmp_path / "rate.html").exists() and not (tmp_path / "data" / "answer_key.json").exists()


def test_every_missing_description_is_named_and_an_unshown_one_is_not_needed(tmp_path):
    shown_only = {i: a for i, a in ABOUT.items() if i not in (DROPPED, GONE)}
    build_site(tmp_path / "fine", about=shown_only)
    with pytest.raises(SystemExit) as stopped:
        build_site(tmp_path / "not", about={i: a for i, a in shown_only.items() if i not in (WIDOW, EMBER)})
    assert str(stopped.value) == f"data/descriptions.json has no description for: {WIDOW}, {EMBER}"


def test_no_text_in_the_data_can_end_the_script_or_start_a_tag(page):
    html = page.read_text(encoding="utf-8")
    start = html.index("const S=") + len("const S=")
    end = json.JSONDecoder().raw_decode(html, start)[1]
    assert "<" not in html[start:end]
    assert {i["about"] for s in screens_of(page) for g in s["groups"] for i in g["items"]} >= {ABOUT[LOW]}
