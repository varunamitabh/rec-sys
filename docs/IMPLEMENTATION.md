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
data/catalogue.json             595 verified titles: profile, text, facts, names of shared people, popularity
        │
        ▼  src/recommend.py     the methods; each ranks one medium for one starting title
        │      ▲ data/chatbot_picks.txt   (fixed picks, not computed)
        │      ▲ data/same_story.json     (read with the catalogue)
        │      ▲ data/embeddings.npz      (from src/embed.py, local model)
        ▼  src/build_test.py    pools and shuffles the picks
rate.html                       the blind rating page      data/answer_key.json   who picked what
        │
        ▼  the user rates and presses Save
ratings.json  ──►  src/score.py ──►  the verdict      data/verdict.json    the first verdict, final
                        ▲ data/answer_key.json, data/catalogue.json (the ids)
```

## Files

| File | Does | Network |
|---|---|---|
| `src/catalogue.py` | Reads the profile files, checks tags, finds each page and its Wikidata entry, checks type, length and duplicates, names the people titles share, writes `catalogue.json` only if everything passes | Yes, cached in `data/cache/` |
| `src/recommend.py` | `Catalogue` holds the score tables and `rank()`, `same_story()`, `shared()`, `inspired()`, `linked()`, `bonus()`, `why()`. `systems()` lists the methods. Takes `credits()` from `catalogue.py` | No |
| `src/embed.py` | Turns each title's text into numbers with a local Ollama model, checks them and writes `data/embeddings.npz` | Local only |
| `src/build_test.py` | Writes `rate.html` and `data/answer_key.json` | No |
| `src/rate_template.html` | The rating page, before titles are filled in | No |
| `src/score.py` | Applies the pass rule to a saved ratings file and saves the first verdict | No |
| `tests/` | pytest, offline | No |
| `feasibility/power_simulation.py` | How often the pass rule finds a made-up advantage, with every pick known and with 40% "Don't know" (RESULTS R7). Calls `score.judge()`; not part of the pipeline | No |
| `feasibility/text_similarity_test.py` | The first 60-title experiment (RESULTS R1). Kept as a record, not part of the pipeline | Yes |

## Catalogue

**Profile files.** One title per line: `Wikipedia title|themes|tones|worlds|shapes|scale`. Tags are comma-separated, and for themes the order matters. Manga is in `book.txt`; anime is in `tv.txt` or `movie.txt`.

**A title's id** is `medium:Wikipedia title as written in the file`, for example `movie:Dune (2021 film)`. Ratings are stored under these ids, so **renaming a line orphans its ratings**.

**Requests** go out one at a time, 50 titles each, and wait as long as the server asks. Every response is saved in `data/cache/` (about 130 MB, not in git), so a rerun fetches only what is missing.

**Page overrides.** `data/pages.json` maps an id to the page to use when the name in the profile file leads to the wrong one (three games, one novel). The id and title stay, so ratings keyed by id still find their title.

**Checks.** The page exists and isn't a disambiguation page; Wikidata's "instance of" fits the medium (`KIND`; a game's type must end in "video game" or say "expansion pack", so a developer, genre or console doesn't count) and names nothing on the refuse list (`REFUSE`): no franchise, character or universe; no series of any kind for a film, book or game; for TV, where "television series" is what is wanted, no TV episode and no series of films, games, books, novels, manga or comics; nor, for a book, anything on a screen (a TV season is not on the list, so one row, `tv:The Haunting of Hill House (TV series)`, typed "television series season", passes); the cleaned article has at least 2,000 characters; no two titles are the same Wikidata item. `data/type_exceptions.json` allows named types for named ids, each with a reason (books that are really series, manga, two film or TV items typed as franchises). An exception excuses only the types it lists: if the item has other types too, one of those must still fit the medium. One that is no longer needed is a problem. So is an override or exception for an unknown id, which stops the run before anything is fetched.

**On any problem** the script prints it, exits 1 and leaves the old `catalogue.json` untouched. Otherwise it writes `catalogue.json.new` and swaps it in.

**People.** `facts.creator` is authors, directors, developers and creators (P50, P57, P178, P170); for TV, directors (P57) are left out: they direct episodes. `facts.writer` is screenwriters (P58), in every medium. `facts.cast` is the first 10 different people of the cast list (P161) followed by the voice cast (P725), in the order Wikidata's reply lists them. For writers and cast, statements Wikidata marks "deprecated" (kept, but wrong) are skipped; `creator` doesn't filter by rank. `credits()` turns these into who made a title (`creator` and `writer`, studios included) and who performs in it (`cast`).

**Names.** Only people (and studios) with the same kind of credit on two or more titles get one, since no one else can appear in a reason. `people_names()` asks Wikidata for their labels, `en|mul`, 50 ids at a time in sorted order, and takes the English one, else the "mul" (all languages) one. For ids with neither, and only those, it then asks for the English Wikipedia link (`props=sitelinks`, `sitefilter=enwiki`) and uses that article's title without one closing bracket set off by a space ("(actor)"). It reads the replies from `call()`, not through `cached()`, so the older requests for type and genre labels (`en` only) keep their cache keys. A shared person with none of the three is a problem like any other: the run stops and names the titles. Each row holds `names: {id: name}` for its own credited people who were named, so names and facts are swapped in together. A cached reply is reused: a label added on Wikidata later is seen only after that cache file is deleted.

**A row in `catalogue.json`:** `id, medium, wiki, profile, page, qid, kinds, sitelinks, story, chars, title, facts, genres, names`. `story` is every section, at any heading level, whose heading has one of the whole words plot(s), synopsis, synopses, premise, story, storyline(s), setting(s), theme(s), summary or summaries, or is nothing but "Overview" or "Series overview", with its subsections; cast, character lists, history, reception and episode lists inside it are left out. A heading about a theme song, theme music, theme tune or theme park never counts. Nor does a story heading that sits under a section about something else (production, development, creation, release, marketing, reception, controversies, music, cast, other media, adaptations, spin-offs, continuations, comparisons, downloadable content). Such words don't remove a subsection from inside a story section: a plot's own "Release" part stays. If what is left is shorter than 300 characters, the first 3,000 of the article stand in. `sitelinks` counts Wikipedia languages and stands in for fame.

## Methods (`src/recommend.py`)

- **`profile`:** each part (themes, tones, worlds, shapes) becomes a vector. Earlier themes weigh more (1, 0.85, 0.7, 0.55, 0.4) and rare tags weigh more. Parts are compared by cosine and added up with `WEIGHTS`. `bonus()` then adds shared people (D-15): `LINK_BONUS` (0.08) once, for a shared maker or a direct "inspired by"; `CAST_BONUS` (0.02) for each shared performer, at most `CAST_CAP` (0.04); together at most `PEOPLE_CAP` (0.10). A shared maker isn't counted again as a performer, and making one title while performing in the other counts for nothing.
- **`text`:** TF-IDF on `story`, cosine.
- **`genre`:** number of shared genre words, at most 2, then fame.
- **`embedding`:** cosine between the vectors in `data/embeddings.npz` (see below).
- **`chatbot`:** read from `data/chatbot_picks.txt`. `§` in that file stands for a `;` inside a title.

`systems()` always lists all five. None is left out because an input is missing: the run stops instead (I5).

**Reasons.** `why(a, b)` returns the shared tags by part, `inspired` (one directly inspired the other), and the names of the shared `makers` and the shared performers (`cast`), each in name order. It stops with a `KeyError` if a shared person has no name in the catalogue. `python src/recommend.py <title>` prints all of these except shapes.

`python dev/t1-blind-test/count_people.py` counts how often the bonus applies, from facts only.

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

`python src/score.py ratings.json` applies the pass rule of DESIGN §4. It only reads the ratings file.

**Two ratings formats.** The `version` field decides which; the values never do.

| Format | Shape | Scale |
|---|---|---|
| Old (the page as it is today) | `{start: {pick: value}}` | 2, 1, 0 or null. 2 becomes 3. 1 ("OK") counts as not answered, because it will be asked again. The number on picks the verdict needs is printed as asked again, and the number on the titles of D-09 on its own line; those on picks no longer on the page are among the ignored ratings |
| New (PLAN 1.3) | `{"version": 2, "ratings": {…}, "rated_before_text_model": [start ids]}`; the last field is optional | 3, 2, 1, 0 or null (D-14) |

`null` is "Don't know" and is an answer. It stops, naming what is wrong, on: any other version; an id that isn't in `data/catalogue.json`; a value the file's own scale doesn't have (also `true`, `"2"`, `2.0` and `NaN`); a top-level field of a new file other than the three above, so that a misspelt one doesn't pass for a missing one; any other shape; and an answer key in which a starting title doesn't have exactly the five methods.

**Which titles count.** The picks of a title are those in `data/answer_key.json`. A title is *usable* when every one is answered and every method, `chatbot` included, has at least one that isn't "Don't know". Others are counted as half-done, not started or unusable (every pick answered, but some method has only "Don't know"). The two titles of D-09 are left out and named. Ratings of picks that are no longer on the page are ignored and counted.

**Under 30 usable titles only those counts are printed**: no score, mean, difference or share, and nothing per method.

**From 30.** A method's score on a title is the mean of its known picks, so a pick two methods share counts for both. Printed: each method's mean over the usable titles; `profile` minus each rival; each method's share of "Don't know" among its picks on all finished titles (usable and unusable); and `profile` minus `embedding` without the titles in `rated_before_text_model` (only the count if fewer than 30 are left, "none recorded" without the field). `chatbot` rows are marked as information and don't enter the verdict.

**Intervals** (`interval()`): the middle 95% (`PERCENTILES`) of 5,000 resamples of the titles, seed 0, titles taken in id order, so the order in a file changes nothing. `side()` calls an interval above or below zero only when its end is more than 1e-9 away, so one that touches zero, or misses it by rounding error, is neither. `judge()` gives cases 2 to 4 of the rule.

**The first verdict** goes to `data/verdict.json`: date, SHA-256 of the ratings file, number of usable titles, case (2, 3 or 4) and the verdict line. It is written to a temporary file and hard-linked into place, so it appears whole or not at all and never replaces a file, also when two runs coincide. Later runs print it first and mark their own numbers "NOT THE VERDICT"; they give no verdict line of their own. A file there that isn't a whole verdict, or can't be opened (a link to nothing included), stops the run with its name and is left as it is. A run killed while saving can leave `data/*.tmp`, which git ignores. A run under 30 writes nothing. The file is not git-ignored: committing it is what keeps it.

## Run it

Python 3.12 at `/opt/anaconda3/bin/python`, with numpy, scikit-learn and pytest.

```
python -m pytest -q tests        # offline, seconds
python src/recommend.py severance  # picks for one title; spoils the blind test for starting titles
python src/score.py <ratings>     # the verdict; the first one is saved for good
python feasibility/power_simulation.py  # the tables of RESULTS R7, about two minutes
python src/catalogue.py          # network only for what the cache lacks; exits 1 and writes nothing on a problem
python src/embed.py              # local Ollama; needed again whenever the catalogue's titles or texts change
```

Don't run `src/build_test.py` in the main checkout while the user is rating (I2).
