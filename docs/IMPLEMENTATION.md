# Implementation: how the code works today

Describes the code as it is, not as planned. The builder updates it in the same step as the code (ENGINEERING §9). *Why* it is this way: [DESIGN.md](DESIGN.md) and [DECISIONS.md](DECISIONS.md).

## The pipeline

```
data/{tv,movie,book,game}.txt   hand-listed titles + theme profiles
data/vocabulary.json            the allowed tags
data/pages.json                 ids that use another Wikipedia page
data/type_exceptions.json       ids whose Wikidata type is allowed anyway, with why
data/same_story.json            titles that are one story although Wikidata doesn't say so, with why
        │
        ▼  src/catalogue.py     checks each title against Wikipedia and Wikidata (network, cached)
data/catalogue.json             595 verified titles: profile, text, facts, popularity
        │
        ▼  src/recommend.py     the methods; each ranks one medium for one starting title
        │      ▲ data/chatbot_picks.txt   (fixed picks, not computed)
        │      ▲ data/same_story.json     (read with the catalogue)
        │      ▲ data/embeddings.npz      (from src/embed.py, local model)
        ▼  src/build_test.py    pools and shuffles the picks
rate.html                       the blind rating page      data/answer_key.json   who picked what
        │
        ▼  the user rates and presses Save
ratings.json  ──►  src/score.py ──►  the verdict
```

## Files

| File | Does | Network |
|---|---|---|
| `src/catalogue.py` | Reads the profile files, checks tags, finds each page and its Wikidata entry, checks type, length and duplicates, writes `catalogue.json` only if everything passes | Yes, cached in `data/cache/` |
| `src/recommend.py` | `Catalogue` holds the score tables and `rank()`, `same_story()`, `linked()`, `why()`. `systems()` lists the methods | No |
| `src/embed.py` | Turns each title's text into numbers with a local Ollama model, checks them and writes `data/embeddings.npz` | Local only |
| `src/build_test.py` | Writes `rate.html` and `data/answer_key.json` | No |
| `src/rate_template.html` | The rating page, before titles are filled in | No |
| `src/score.py` | Compares methods from a saved ratings file | No |
| `tests/` | pytest, offline | No |
| `feasibility/text_similarity_test.py` | The first 60-title experiment (RESULTS R1). Kept as a record, not part of the pipeline | Yes |

## Catalogue

**Profile files.** One title per line: `Wikipedia title|themes|tones|worlds|shapes|scale`. Tags are comma-separated, and for themes the order matters. Manga is in `book.txt`; anime is in `tv.txt` or `movie.txt`.

**A title's id** is `medium:Wikipedia title as written in the file`, for example `movie:Dune (2021 film)`. Ratings are stored under these ids, so **renaming a line orphans its ratings**.

**Requests** go out one at a time, 50 titles each, and wait as long as the server asks. Every response is saved in `data/cache/` (about 130 MB, not in git), so a rerun fetches only what is missing.

**Page overrides.** `data/pages.json` maps an id to the page to use when the name in the profile file leads to the wrong one (three games, one novel). The id and title stay, so ratings keyed by id still find their title.

**Checks.** The page exists and isn't a disambiguation page; Wikidata's "instance of" fits the medium (`KIND`; a game's type must end in "video game" or say "expansion pack", so a developer, genre or console doesn't count) and names nothing on the refuse list (`REFUSE`): no franchise, character or universe; no series of any kind for a film, book or game; for TV, where "television series" is what is wanted, no TV episode and no series of films, games, books, novels, manga or comics; nor, for a book, anything on a screen (a TV season is not on the list, so one row, `tv:The Haunting of Hill House (TV series)`, typed "television series season", passes); the cleaned article has at least 2,000 characters; no two titles are the same Wikidata item. `data/type_exceptions.json` allows named types for named ids, each with a reason (books that are really series, manga, two film or TV items typed as franchises). An exception excuses only the types it lists: if the item has other types too, one of those must still fit the medium. One that is no longer needed is a problem. So is an override or exception for an unknown id, which stops the run before anything is fetched.

**On any problem** the script prints it, exits 1 and leaves the old `catalogue.json` untouched. Otherwise it writes `catalogue.json.new` and swaps it in.

**Creators** are authors, directors, developers and creators (P50, P57, P178, P170). For TV, directors (P57) are left out: they direct episodes.

**A row in `catalogue.json`:** `id, medium, wiki, profile, page, qid, kinds, sitelinks, story, chars, title, facts, genres`. `story` is every section, at any heading level, whose heading has one of the whole words plot(s), synopsis, synopses, premise, story, storyline(s), setting(s), theme(s), summary or summaries, or is nothing but "Overview" or "Series overview", with its subsections; cast, character lists, history, reception and episode lists inside it are left out. A heading about a theme song, theme music, theme tune or theme park never counts. Nor does a story heading that sits under a section about something else (production, development, creation, release, marketing, reception, controversies, music, cast, other media, adaptations, spin-offs, continuations, comparisons, downloadable content). Such words don't remove a subsection from inside a story section: a plot's own "Release" part stays. If what is left is shorter than 300 characters, the first 3,000 of the article stand in. `sitelinks` counts Wikipedia languages and stands in for fame.

## Methods (`src/recommend.py`)

- **`profile`:** each part (themes, tones, worlds, shapes) becomes a vector. Earlier themes weigh more (1, 0.85, 0.7, 0.55, 0.4) and rare tags weigh more. Parts are compared by cosine and added up with `WEIGHTS`; `LINK_BONUS` (0.08) is added for a shared creator or a direct "inspired by".
- **`text`:** TF-IDF on `story`, cosine.
- **`genre`:** number of shared genre words, at most 2, then fame.
- **`embedding`:** cosine between the vectors in `data/embeddings.npz` (see below).
- **`chatbot`:** read from `data/chatbot_picks.txt`. `§` in that file stands for a `;` inside a title.

`systems()` always lists all five. None is left out because an input is missing: the run stops instead (I5).

**The vectors file.** `src/embed.py` sends `clustering: <title>. <first 4,000 characters of story>` for each title to `nomic-embed-text` in Ollama (D-10), 16 at a time. `data/embeddings.npz` is a numpy archive read without pickle: `vectors` (32-bit floats, one row per title, in catalogue order), `ids`, and `fingerprint` (SHA-256 of the model name and every input text).

- `embed.py` writes nothing, and exits non-zero, if a batch comes back with the wrong number of vectors, the lengths differ, a vector is zero or not finite, or Ollama can't be reached or returns an error.
- `Catalogue.embedding` refuses a file that is missing or unreadable, has other ids or another order, was made from other texts or another model, or holds unusable vectors. The message says how to make it.
- So any change to a title's name or the first 4,000 characters of its story means running `embed.py` again. `tests/test_embeddings.py` fails until the committed file matches the committed catalogue.

**Shared filter, in `rank()`:** skips the starting title, other media, anything that is the same story as the start, and anything that is the same story as a pick already made.

**`same_story()`** is true when any of these holds:

- **Wikidata:** the two share a franchise, universe, series or source, or one is the other's source. Two "series" that are really lists of films don't count (`NOT_SERIES`: BBC's 100 Greatest Films, Studio Ghibli feature films).
- **The list:** both are in one group of `data/same_story.json`.
- **The name:** after lower-casing and dropping punctuation, the titles are equal; or one is the whole title before the other's colon and has at least 5 characters (*Spider-Man* and *Spider-Man: Into the Spider-Verse*); or they differ by one trailing letter and have at least 8 (*Mahabharat*, *Mahabharata*). Words that merely follow don't count (*Gravity* and *Gravity Falls*). The name rule can still join a numbered sequel: when the number comes after the colon ("Name: Part Two"), or adds just one letter to the end. On the current catalogue it joins two pairs of numbered sequels, both by that one letter: *Final Fantasy VI* and *VII*, *Crusader Kings II* and *III*. Any other numbered sequel is joined only through Wikidata or the list.

Loose inspirations are left alone on purpose, and a shared game studio makes two titles linked, not one story. The chatbot's fixed picks don't go through the filter.

**`data/same_story.json`** is a list of groups, `{"ids": [...], "why": "..."}`. Every two titles of a group are one story; two groups that share a title don't merge. `Catalogue.load()` reads it and stops, naming the file, if it is missing or not JSON, a group has another shape, fewer than two different ids or no reason, or an id isn't in the catalogue. A `Catalogue` built from rows directly has no groups.

`python dev/t1-blind-test/list_pairs.py --all` prints every joined pair with its reason.

## Rating page

`rate.html` is one self-contained file. Answers are kept in the browser under the key `blind-ratings-v1` as `{R: {start id: {pick id: 2 | 1 | 0 | null}}, i: position}`; `null` is "Don't know". **Save ratings** downloads `R` as `ratings.json`.

## Scoring

Per starting title, a method's score is the mean rating of its picks, without "Don't know". Only titles where every method has a score count. The `profile` minus rival difference is averaged over titles, with an interval from 5,000 resamples of the titles.

This does not yet follow the pass rule in DESIGN §4. PLAN step 1.2 changes it.

## Run it

Python 3.12 at `/opt/anaconda3/bin/python`, with numpy, scikit-learn and pytest.

```
python -m pytest -q tests        # offline, seconds
python src/recommend.py severance  # picks for one title; spoils the blind test for starting titles
python src/catalogue.py          # network only for what the cache lacks; exits 1 and writes nothing on a problem
python src/embed.py              # local Ollama; needed again whenever the catalogue's titles or texts change
```

Don't run `src/build_test.py` in the main checkout while the user is rating (I2).
