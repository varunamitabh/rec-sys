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
        │      ▶ src/describe.py  (reads the cached pages)  ──►  data/descriptions.json
        ▼  src/recommend.py     the methods; each ranks one medium for one starting title
        │      ▲ data/chatbot_picks.txt   (fixed picks, not computed)
        │      ▲ data/same_story.json     (read with the catalogue)
        │      ▲ data/embeddings.npz      (from src/embed.py, local model)
        ▼  src/build_test.py    pools and shuffles the picks, adds each title's description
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
| `src/describe.py` | Writes `data/descriptions.json`, a short description of every title, from the cached Wikipedia pages | No |
| `src/build_test.py` | Writes `rate.html` and `data/answer_key.json` | No |
| `src/rate_template.html` | The rating page, before titles are filled in | No |
| `src/score.py` | Applies the pass rule to a saved ratings file and saves the first verdict | No |
| `tests/` | pytest, offline. `test_page.py` runs the rating page's own script with Node against `page_stand_in.js`, a hand-written stand-in for the DOM and localStorage (D-19) | No |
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

## Descriptions

`python src/describe.py` writes `data/descriptions.json`: `{id: text}` for every title of `data/catalogue.json`, in its order. It reads only the pages in `data/cache/`, through each row's `page` and the cache's redirects, and downloads nothing. The text is the first sentence of the Wikipedia introduction, plus the first later sentence of the introduction about the premise. A sentence is that if it says what happens (`PLAIN`), or gives a setting (`SETTING`) without a word about the making (`MAKING`), and `NOT_PREMISE` doesn't refuse it (reception, intent, another work, play, or "It also" and "The series instead", which lean on a sentence not shown). Those four see the sentence only.

In each paragraph there is also a cut before another work (`OTHER_WORK`): nothing is taken from a sentence that opens "A" or "An", then **at most four plain words** (no comma or bracket among them), then "sequel", "prequel", "spin-off", "follow-up", "remake", "reboot" or "adaptation", nor from anything after it, unless that sentence goes on "to/of/from X, the/it". A longer or punctuated opening, or one with "The", doesn't cut. The rules lower the chance of a premise about another work; they don't rule it out. A premise may mention what the work is based on or who made it.

Templates are dropped, rendered or marked as missing words by name (`SILENT`, `TEXT`, `SHOWS`, `FOREIGN_SHOWS`); anything unlisted is missing words, unless it stands on a line of its own between sentences, where it is a box or hatnote and goes with its line. A sentence with missing words is never shown. A title with no page or no usable first sentence is named, the script exits 1 and the old file stays. The file is written beside and swapped in. Tests: `tests/test_describe.py`. Source: Wikipedia, CC BY-SA 4.0; the page credits it. Run it again after any change to the catalogue's titles or pages: the tests check the ids, not the text.

## Rating page

**Building it.** `python src/build_test.py` writes `rate.html` and `data/answer_key.json`. Every title shown, the starting titles too, gets its description from `data/descriptions.json`; if one has none, the build stops, names it and writes neither file. The starting titles are shuffled (seed 7) before any pool, so their order depends on the list of titles only, not on how many picks each has. The picks of one medium are sorted and then shuffled, so their order says nothing about methods. Each screen holds only `id, title, page, about, medium, groups`; every `<` in the data is escaped.

`rate.html` is one self-contained file that asks nothing of any server. Every title links to its Wikipedia article and shows its description, as text. The answers are **Great** (3), **Good** (2), **Similar** (1), **Bad** (0) and **Don't know** (`null`), with their meanings (PLAN 1.8) on every screen. It credits Wikipedia (CC BY-SA 4.0).

**Storage.** All key names come from one constant, `PREFIX='blind-ratings'`.

| Key | Holds | The page |
|---|---|---|
| `blind-ratings-v1` | `{R: {start: {pick: 2, 1, 0 or null}}, i}`, written by the earlier page | only reads it |
| `blind-ratings-v2` | `{ratings: {start: {pick: 3, 2, 1, 0 or null}}, rated_before_text_model?: [start ids]}` | reads and writes it |
| `…-v1-damaged-N`, `…-v2-damaged-N` | the raw text of a value that couldn't be read in full | writes each different text once, never over another |

**`sync()`** runs on opening, on every answer, on every move and on Save. It reads both keys afresh and layers, weakest first: the old answers converted (2 becomes 3; 0 and null stay; 1, "OK", is left out, so that pick is asked again); what this tab has seen; what `v2` holds now; this tab's clicks that haven't been stored yet, unless dropped (below). It writes `v2` only if the result differs from what is there. So:

- **An answer in `v2` always beats the old one.** An old answer that `v2` lacks is copied at every `sync()`, also one the earlier page adds later. An old answer *changed* later is not copied over the earlier copy.
- **Two tabs** don't wipe each other: a click replaces only its own pick in what is stored; what the tab remembers never goes over a stored answer, it only fills in what storage has lost. On one pick the later click wins **if each could be stored when it was made**; for a click that had to wait, see below. A tab shows the other's answers after its next click, move or Save; there is no storage listener.
- **A click that has to wait** (storage full, blocked, or a damaged `v2` that can't be copied) is kept with what was stored for its pick at the click: `v2`'s value, else the old one converted; nothing stored is not the same as `null`. It is dropped if `v2` then holds something else for that pick, and the page shows the stored answer. So **it can lose although it was the later click**: if two tabs both wait on one pick, the one that stores first stays. A click made while storage can't be read is compared with what the tab last read or wrote; if the tab never read, any answer `v2` holds for that pick wins. **The limit:** an answer given again, or changed and changed back, can't be told from no answer, so the waiting click goes over it. Of two waiting clicks in one tab, the second replaces the first.
- **Nothing is removed.** Answers to picks or titles no longer shown stay in `v2` and are exported, not shown.

**`rated_before_text_model`** (D-11) is the starting titles that had any old answer, "OK" included. It is recorded the first time there are any, and never changed. A first visit without old answers records nothing (the export says `[]`), so old answers that turn up later, from an earlier page still open, are still recorded.

**Damaged storage.** A value that isn't JSON, has the wrong shape or holds something off its scale: what can be read is used, the raw text is copied aside, and the page says so, and goes on saying so while a copy is there. If `v2` is damaged and can't be copied aside, it is not written over. `v1` is left as it is in every case. An unreadable old key records no titles as rated before.

**Blocked or full storage.** If reading or writing fails, the page says that answers aren't being saved and to press Save ratings. The answers stay in the tab, are exported, and are stored at the next action once storage works, except a waiting click that is dropped because `v2` has another answer by then (above). With reading blocked, earlier answers can't be shown or exported (they stay where they are).

**Moving about.** It opens at the first title without an answer to every pick (the first title if none is left). **Next unfinished** goes to the next such title, round to the start again, and is off when there is no other. "Finished" on the page means every pick answered; the scorer's "usable" (DESIGN §4) is stricter.

**Save ratings** downloads `ratings.json`: exactly `{"version": 2, "ratings": {…}, "rated_before_text_model": [start ids]}`, with every answer the page holds, shown or not.

## Scoring

`python src/score.py ratings.json` applies the pass rule of DESIGN §4. It only reads the ratings file.

**Two ratings formats.** The `version` field decides which; the values never do.

| Format | Shape | Scale |
|---|---|---|
| Old (the earlier page) | `{start: {pick: value}}` | 2, 1, 0 or null. 2 becomes 3. 1 ("OK") counts as not answered, because it will be asked again. The number on picks the verdict needs is printed as asked again, and the number on the titles of D-09 on its own line; those on picks no longer on the page are among the ignored ratings |
| New (the page's Save ratings) | `{"version": 2, "ratings": {…}, "rated_before_text_model": [start ids]}`; the scorer takes the last field as optional, the page always writes it | 3, 2, 1, 0 or null (D-14) |

`null` is "Don't know" and is an answer. It stops, naming what is wrong, on: any other version; an id that isn't in `data/catalogue.json`; a value the file's own scale doesn't have (also `true`, `"2"`, `2.0` and `NaN`); a top-level field of a new file other than the three above, so that a misspelt one doesn't pass for a missing one; any other shape; and an answer key in which a starting title doesn't have exactly the five methods.

**Which titles count.** The picks of a title are those in `data/answer_key.json`. A title is *usable* when every one is answered and every method, `chatbot` included, has at least one that isn't "Don't know". Others are counted as half-done, not started or unusable (every pick answered, but some method has only "Don't know"). The two titles of D-09 are left out and named. Ratings of picks that are no longer on the page are ignored and counted.

**Under 30 usable titles only those counts are printed**: no score, mean, difference or share, and nothing per method.

**From 30.** A method's score on a title is the mean of its known picks, so a pick two methods share counts for both. Printed: each method's mean over the usable titles; `profile` minus each rival; each method's share of "Don't know" among its picks on all finished titles (usable and unusable); and `profile` minus `embedding` without the titles in `rated_before_text_model` (only the count if fewer than 30 are left, "none recorded" without the field). `chatbot` rows are marked as information and don't enter the verdict.

**Intervals** (`interval()`): the middle 95% (`PERCENTILES`) of 5,000 resamples of the titles, seed 0, titles taken in id order, so the order in a file changes nothing. `side()` calls an interval above or below zero only when its end is more than 1e-9 away, so one that touches zero, or misses it by rounding error, is neither. `judge()` gives cases 2 to 4 of the rule.

**The first verdict** goes to `data/verdict.json`: date, SHA-256 of the ratings file, number of usable titles, case (2, 3 or 4) and the verdict line. It is written to a temporary file and hard-linked into place, so it appears whole or not at all and never replaces a file, also when two runs coincide. Later runs print it first and mark their own numbers "NOT THE VERDICT"; they give no verdict line of their own. A file there that isn't a whole verdict, or can't be opened (a link to nothing included), stops the run with its name and is left as it is. A run killed while saving can leave `data/*.tmp`, which git ignores. A run under 30 writes nothing. The file is not git-ignored: committing it is what keeps it.

## Run it

Python 3.12 at `/opt/anaconda3/bin/python`, with numpy, scikit-learn and pytest. The page's tests also need [Node](https://nodejs.org) on `PATH` (no package); without it they fail, they are not skipped.

```
python -m pytest -q tests        # offline, seconds
python src/recommend.py severance  # picks for one title; spoils the blind test for starting titles
python src/score.py <ratings>     # the verdict; the first one is saved for good
python feasibility/power_simulation.py  # the tables of RESULTS R7, about two minutes
python src/catalogue.py          # network only for what the cache lacks; exits 1 and writes nothing on a problem
python src/describe.py           # cached pages only; needed again whenever the catalogue's titles or pages change
python src/embed.py              # local Ollama; needed again whenever the catalogue's titles or texts change
```

Don't run `src/build_test.py` in the main checkout while the user is rating (I2).
