import json, re, sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
import build_test, catalogue, embed, recommend  # noqa: E402


@pytest.fixture(scope="module")
def cat():
    return recommend.Catalogue.load()


@pytest.fixture(scope="module")
def built(tmp_path_factory):
    """The whole pool, with made-up vectors standing in for data/embeddings.npz (test_embeddings.py checks that file)."""
    cat = recommend.Catalogue.load()  # its own copy, so the made-up vectors don't stay cached on `cat`
    with pytest.MonkeyPatch.context() as mp:
        mp.setattr(recommend, "EMBEDDINGS", tmp_path_factory.mktemp("vectors") / "embeddings.npz")
        embed.save(cat.rows, np.random.default_rng(0).standard_normal((len(cat.rows), 8), dtype=np.float32))
        return build_test.build(cat, about())


def about():
    return json.loads((ROOT / "data" / "descriptions.json").read_text(encoding="utf-8"))


def test_profiles_use_only_the_fixed_vocabulary():
    rows, problems = catalogue.load_profiles()
    assert problems == [] and len(rows) >= 500


def test_catalogue_is_in_step_with_the_profile_files(cat):
    assert [(r["id"], r["profile"]) for r in catalogue.load_profiles()[0]] == [(r["id"], r["profile"]) for r in cat.rows]


def test_every_title_is_one_real_distinct_item(cat):
    q = [r["qid"] for r in cat.rows]
    assert all(q) and len(set(q)) == len(q)


def test_every_system_gives_two_valid_picks(cat, built):
    for start, by_system in built[1].items():
        assert list(by_system) == ["profile", "text", "genre", "chatbot", "embedding"]
        for name, by_medium in by_system.items():
            assert len(by_medium) == 3
            for m, picks in by_medium.items():
                assert len(picks) == len(set(picks)) == 2, (start, name, m)
                for p in picks:
                    assert cat.rows[cat.ix[p]]["medium"] == m
                    assert not cat.same_story(cat.ix[start], cat.ix[p]), (start, name, p)


def test_same_story_catches_adaptations_but_not_strangers(cat):
    s = lambda a, b: cat.same_story(cat.ix[a], cat.ix[b])
    assert s("tv:Game of Thrones", "book:A Game of Thrones")
    assert s("movie:Dune (2021 film)", "book:Dune (novel)")
    assert s("tv:The Last of Us (TV series)", "game:The Last of Us")
    assert s("book:Mahabharata", "tv:Mahabharat (1988 TV series)")
    assert not s("tv:Kingdom (South Korean TV series)", "tv:The Last Kingdom (TV series)")
    assert not s("tv:Game of Thrones", "game:Red Dead Redemption 2")


def test_reasons_are_true_of_both_titles(cat):
    a, b = "tv:Game of Thrones", "game:Crusader Kings III"
    w = cat.why(a, b)
    assert w["themes"]
    for i in (a, b):
        for part in ["themes", "tones", "worlds", "shapes"]:
            assert set(w[part]) <= set(cat.rows[cat.ix[i]]["profile"][part])


def test_page_is_blind_and_covers_every_pick(built):
    screens, key = built
    # everything but the descriptions, which are Wikipedia's words and may well say "genre"
    bare = json.loads(json.dumps(screens), object_hook=lambda d: {k: v for k, v in d.items() if k != "about"})
    assert not re.search(r"chatbot|profile|genre|embedding|\"text\"", json.dumps(bare))
    for s in screens:
        assert set(s) == {"id", "title", "page", "about", "medium", "groups"}
        assert all(set(g) == {"medium", "items"} for g in s["groups"])
        assert all(set(x) == {"id", "title", "page", "about"} for g in s["groups"] for x in g["items"])
        shown = {x["id"] for g in s["groups"] for x in g["items"]}
        assert shown == {p for by in key[s["id"]].values() for ps in by.values() for p in ps}


def test_embeddings_keep_catalogue_order_and_batches(monkeypatch):
    monkeypatch.setattr(embed, "ask", lambda texts: [[float(len(t))] for t in texts])
    lengths = [i * 17 % 39 + 1 for i in range(39)]  # 1 to 39, mixed, so batching by length would show
    got = embed.embed([{"title": "x" * n, "story": ""} for n in lengths])
    assert got[:, 0].tolist() == [14 + n for n in lengths]  # "clustering: " and ". " are 14 characters
