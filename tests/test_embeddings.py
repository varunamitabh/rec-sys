"""The text-model method: its input, the vectors file, and every way they can be wrong. Offline, made-up titles."""
import io, json, sys, urllib.error
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
import build_test, embed, recommend  # noqa: E402

FIVE = ["profile", "text", "genre", "chatbot", "embedding"]


def row(medium, name, story="A made-up story."):
    return dict(id=f"{medium}:{name}", medium=medium, title=name, story=story, qid=f"Q-{name}", facts={})


ROWS = [row("movie", "Start"), row("book", "Alder"), row("book", "Birch"), row("book", "Cedar")]
# Cosine with Start: Alder .707, Birch .949, Cedar .995. Without normalising, Alder (10) and Birch (3) would win.
VECTORS = np.array([[1, 0], [10, 10], [3, 1], [1, 0.1]], dtype=np.float32)


@pytest.fixture
def path(monkeypatch, tmp_path):
    """Where this test's vectors file goes, in place of the real one."""
    p = tmp_path / "embeddings.npz"
    monkeypatch.setattr(recommend, "EMBEDDINGS", p)
    return p


# ---- the list of methods ----
def test_all_five_methods_are_listed_without_the_file(path):
    assert list(recommend.systems(recommend.Catalogue.load())) == FIVE


def test_missing_file_stops_the_pool_and_says_how_to_make_it(path):
    with pytest.raises(ValueError, match=r"embeddings\.npz.*src/embed\.py"):
        build_test.build(recommend.Catalogue.load())


# ---- the vectors file ----
def test_saved_vectors_rank_by_angle(path):
    embed.save(ROWS, VECTORS)
    assert recommend.Catalogue(ROWS).rank("embedding", "movie:Start", "book") == ["book:Cedar", "book:Birch"]


@pytest.mark.parametrize("now, message", [
    ([ROWS[0], ROWS[2], ROWS[1], ROWS[3]], "order.*book:Alder"),
    (ROWS[:3], "4 ids.*3"),
    (ROWS[:3] + [row("book", "Damson")], "book:Cedar"),
    (ROWS[:3] + [row("book", "Cedar", "Another story.")], "changed"),
    (ROWS[:3] + [{**ROWS[3], "title": "Cedars"}], "changed"),
], ids=["reordered", "one fewer", "other id", "new story", "new title"])
def test_vectors_made_for_something_else_are_refused(path, now, message):
    embed.save(ROWS, VECTORS)
    with pytest.raises(ValueError, match=f"{message}.*src/embed\\.py"):
        _ = recommend.Catalogue(now).embedding


def test_vectors_from_another_model_are_refused(path, monkeypatch):
    embed.save(ROWS, VECTORS)
    monkeypatch.setattr(recommend, "MODEL", "another-model")
    with pytest.raises(ValueError, match="changed"):
        _ = recommend.Catalogue(ROWS).embedding


def test_story_beyond_what_the_model_reads_changes_nothing(path):
    long = [row("book", "Alder", "x" * 4000), row("book", "Birch")]
    embed.save(long, VECTORS[:2])
    assert recommend.Catalogue([row("book", "Alder", "x" * 4000 + "tail"), long[1]]).embedding.shape == (2, 2)


@pytest.mark.parametrize("vectors", [
    VECTORS[:3], VECTORS * [[1], [0], [1], [1]], VECTORS * [[1], [np.nan], [1], [1]], VECTORS.ravel(),
], ids=["one short", "zero", "nan", "not a table"])
def test_unusable_vectors_in_the_file_are_refused(path, vectors):
    np.savez(path, vectors=vectors, ids=[r["id"] for r in ROWS], fingerprint=recommend.fingerprint(ROWS))
    with pytest.raises(ValueError, match=r"src/embed\.py"):
        _ = recommend.Catalogue(ROWS).embedding


@pytest.mark.parametrize("content", [b"", b"not an archive", b"PK\x03\x04cut off"], ids=["empty", "junk", "cut off"])
def test_unreadable_file_is_refused(path, content):
    path.write_bytes(content)
    with pytest.raises(ValueError, match=r"embeddings\.npz.*src/embed\.py"):
        _ = recommend.Catalogue(ROWS).embedding


def test_archive_without_a_fingerprint_is_refused(path):
    np.savez(path, vectors=VECTORS, ids=[r["id"] for r in ROWS])
    with pytest.raises(ValueError, match=r"fingerprint.*src/embed\.py"):
        _ = recommend.Catalogue(ROWS).embedding


# ---- making the file ----
def test_model_input_is_prefix_title_and_first_4000_characters(monkeypatch):
    seen = []
    monkeypatch.setattr(embed, "ask", lambda texts: seen.extend(texts) or [[1.0]] * len(texts))
    embed.embed([row("book", "Alder", "x" * 4000 + "tail")])
    assert seen == ["clustering: Alder. " + "x" * 4000]


def made_up_catalogue(monkeypatch, tmp_path, n=20):
    rows = [row("book", f"Title {i}") for i in range(n)]
    (tmp_path / "catalogue.json").write_text(json.dumps(rows))
    monkeypatch.setattr(embed, "DATA", tmp_path)
    return rows


def test_main_writes_a_file_the_catalogue_accepts(path, monkeypatch, tmp_path):
    rows = made_up_catalogue(monkeypatch, tmp_path)
    monkeypatch.setattr(embed, "ask", lambda texts: [[1.0, 2.0]] * len(texts))
    embed.main()
    with np.load(path, allow_pickle=False) as f:
        assert f["vectors"].dtype == np.float32 and f["vectors"].shape == (20, 2)
        assert f["ids"].tolist() == [r["id"] for r in rows]
    assert recommend.Catalogue(rows).embedding.shape == (20, 20)


# 20 titles go in batches of 16 and 4; each fault is in the second batch.
@pytest.mark.parametrize("last_batch, message", [
    ([[1.0, 2.0]] * 3, "3 vectors for 4"),
    ([[1.0, 2.0]] * 3 + [[1.0]], "Title 19"),
    ([[1.0, 2.0]] * 3 + [[0.0, 0.0]], "Title 19"),
    ([[1.0, 2.0]] * 3 + [[1.0, float("nan")]], "Title 19"),
    ([[1.0, 2.0]] * 3 + [[1.0, float("inf")]], "Title 19"),
], ids=["short batch", "other length", "zero", "nan", "inf"])
def test_bad_replies_stop_the_run_and_leave_the_old_file(path, monkeypatch, tmp_path, last_batch, message):
    made_up_catalogue(monkeypatch, tmp_path)
    path.write_bytes(b"earlier file")
    monkeypatch.setattr(embed, "ask", lambda texts: [[1.0, 2.0]] * 16 if len(texts) == 16 else last_batch)
    with pytest.raises(ValueError, match=message):
        embed.main()
    assert path.read_bytes() == b"earlier file"


# UNVERIFIED fakes: the request and reply shapes of Ollama's /api/embed, and 404 for a model that isn't installed,
# are assumptions until the REAL CHECK in the build log.
def test_request_names_the_model_and_reads_the_vectors(monkeypatch):
    def fake(req, timeout):
        assert req.full_url == "http://localhost:11434/api/embed"
        assert json.loads(req.data) == {"model": "nomic-embed-text", "input": ["a"], "truncate": True}
        return io.BytesIO(b'{"embeddings": [[1.0]]}')
    monkeypatch.setattr(embed.urllib.request, "urlopen", fake)
    assert embed.ask(["a"]) == [[1.0]]


@pytest.mark.parametrize("failure, message", [
    (urllib.error.HTTPError("u", 404, "Not Found", {}, io.BytesIO(b'{"error":"model not found"}')),
     r"404.*model not found.*ollama pull nomic-embed-text"),
    (urllib.error.URLError(ConnectionRefusedError("refused")), r"reach Ollama.*refused"),
    (TimeoutError("timed out"), r"reach Ollama.*timed out"),
], ids=["not installed", "not running", "timeout"])
def test_ollama_failures_say_what_to_do(monkeypatch, failure, message):
    def fake(req, timeout):
        raise failure
    monkeypatch.setattr(embed.urllib.request, "urlopen", fake)
    with pytest.raises(RuntimeError, match=message):
        embed.ask(["a"])


def test_reply_without_vectors_is_refused(monkeypatch):
    monkeypatch.setattr(embed.urllib.request, "urlopen", lambda req, timeout: io.BytesIO(b'{"error": "odd"}'))
    with pytest.raises(RuntimeError, match="odd"):
        embed.ask(["a"])


# ---- the real file ----
def test_committed_vectors_match_the_committed_catalogue():
    """Fails until data/embeddings.npz is made by src/embed.py and committed, and again whenever it falls behind."""
    cat = recommend.Catalogue.load()
    assert cat.embedding.shape == (len(cat.rows), len(cat.rows))
