# Build log: T1, trustworthy blind test

## T1/1.1 — The text model is a method like any other (base 40c0715)

### Micro-plan

- `src/recommend.py`: `systems()` lists five methods, always. `MODEL`, `EMBEDDINGS`, `embedding_texts()`, `fingerprint()`, `check_vectors()` live here (embed.py imports from recommend, not the other way). `Catalogue.embedding` refuses a missing or unreadable file, other ids or order, other texts or model, unusable vectors.
- `src/embed.py`: `ask()` turns Ollama errors into messages; `embed()` checks each batch's count, one common length, finite and non-zero; `save()` writes vectors, ids, fingerprint; `main()`.
- Storage: `data/embeddings.npz` (numpy archive, no pickle): `vectors` float32, `ids`, `fingerprint` = SHA-256 of [model, the input texts].
- Tests: new `tests/test_embeddings.py`; `tests/test_engine.py` builds the pool with made-up vectors in `tmp_path`.
- Invariants: I3 (no pick of the four existing methods may change), I5 (no method dropped). Patterns: P4, P12, P2 (try a wrong file against each check), P11.
- §5 edge cases: model not installed, not running, short batch, wrong number of vectors, order of titles.
- §7: `!! CHANGES RESULTS`: a fifth method joins the pool. No score exists yet.
- Worked example: start vector (1,0); three others (10,10), (3,1), (1,0.1). Cosines 0.707, 0.949, 0.995, so the top two are the third then the second. Raw dot products (10, 3, 1) would give the first then the second, so the example catches a missing normalisation.

### Seen failing first (old `src/`, new `tests/test_embeddings.py`: 29 failed, 2 passed)

In a scratch copy with the fixture's patch made permissive (old code has no `EMBEDDINGS` to patch):
- `assert [four names] == [five names]`, "Right contains one more item: 'embedding'";
- missing file: `Failed: DID NOT RAISE <class 'ValueError'>`;
- `test_main_...` and the save tests: `embed` had no `save`/`main` (a missing function, not a behaviour; their behaviour is covered by the mutants below).

### Done

- Files: `src/recommend.py`, `src/embed.py`, `tests/test_embeddings.py` (new), `tests/test_engine.py`, `docs/IMPLEMENTATION.md`, `docs/RESULTS.md`, `dev/t1-blind-test/`.
- Also added `strict=False` to the `zip` in `chatbot_picks()` (an unchanged line of a changed file that the §11.6 lint flags); same behaviour.
- `/opt/anaconda3/bin/python -m pytest -q tests` → 40 passed, **1 failed, expected**: `test_committed_vectors_match_the_committed_catalogue` (`data/embeddings.npz can't be used: No such file`). It passes once the orchestrator adds the file.
- Lint (§11.6) on the changed Python: all checks passed.
- `/opt/anaconda3/bin/python dev/t1-blind-test/compare_picks.py` → 600 pick lists (50 starts, 4 methods, 3 media), ordered comparison with `40c0715:data/answer_key.json`: **0 differ**. Run before and after the change.
- `rate.html`, `data/answer_key.json` and every input in `data/` are untouched.

### Mutants (scratch copy, real-file test deselected): 11 of 11 caught

Fifth method dropped when its file is missing; ids/order not checked; fingerprint not checked; model left out of the fingerprint; zero/NaN allowed; batch count not checked; vector lengths not checked; no normalisation; story not cut at 4,000; saved as float64; file written before the checks.

Real-file test, on a copy: made-up vectors saved for the real catalogue → passed; after changing one story → failed.

### For later steps

- A rebuilt page will have a different pool **and a different order of starting titles** (one random stream shuffles both). Don't run `build_test.py` for the user before 1.3.
- Storage is `data/embeddings.npz`, not `.npy`. Old name still in docs a builder may not edit: DECISIONS D-10 ("Where") and PLAN 1.1 (goal).
- `data/embeddings.npz` is not git-ignored, so it can be committed.
- The Ollama request and reply shapes and the 404 for a missing model are fakes marked UNVERIFIED in the tests.

```
REAL CHECK T1/1.1
PURPOSE: that Ollama's /api/embed takes this request and replies as the tests assume (UNVERIFIED), gives one usable vector for each of the 595 titles, and answers 404 for a model that isn't installed.
COMMAND (from the worktree root, Ollama running):
  ollama list
  /opt/anaconda3/bin/python src/embed.py; echo "exit $?"
  /opt/anaconda3/bin/python -c "import numpy as np; f = np.load('data/embeddings.npz'); v = f['vectors']; print(v.shape, v.dtype, len(np.unique(v, axis=0)), 'distinct')"
  /opt/anaconda3/bin/python -c "import sys; sys.path.insert(0, 'src'); import embed, recommend; recommend.MODEL = 'no-such-model'; embed.ask(['a'])"
  /opt/anaconda3/bin/python -m pytest -q tests
  /opt/anaconda3/bin/python dev/t1-blind-test/compare_picks.py
PASS IF: `ollama list` shows nomic-embed-text with id 0a109f422b47; embed.py exits 0 and saves 595 rows; float32, 595 distinct; the no-such-model line fails with "Ollama answered 404"; all tests pass; 0 pick lists differ.
FAIL IF: any of these differs. (If only the error code for a missing model differs, the message is still printed, but the fake in the tests must be corrected.)
```
