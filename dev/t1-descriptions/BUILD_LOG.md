# T1/1.3a: a short description for every title

## Micro-plan (written before the code)

Files (all new): `src/describe.py`, `data/descriptions.json`, `tests/test_describe.py`, this log.

Functions: `paragraphs(raw)` (introduction -> plain paragraphs, unrenderable template marked), `sentences(paragraph)`,
`flaw(sentence)` (why it can't be shown, or None), `is_premise(sentence)`, `describe(raw)`, `build(rows, names, pages)`,
`save(descriptions)`, `main()`. Reuses `catalogue.cached/resolve/HEADING/DATA/CACHE`.

At risk: I4 (cache only, no fetch), I5 (one rule for every title: text alone), I6 (a title without a first sentence
is named, never dropped), P2 (a flaw check too loose to fail), P3 (premise rule misses or over-catches), P12 (success
reported after a failure).

Edge cases (ENGINEERING 5): all titles (595 real run); same name in two media (ids carry the medium); non-Latin
letters kept; `Steins;Gate`; redirects and `data/pages.json` (the row's `page`); very short introductions; missing page
or empty text in a partly filled cache (problem, no download); order of ids = catalogue order, so no set or dict order
leaks. Ratings, browser and service cases don't apply.

Results effect (ENGINEERING 7): none until the page shows the text (step 1.3b).

Worked example: `'''''The Glass Orchard''''' ({{langx|fr|Le Verger de verre}}) is a 1987 novel by [[A. B. Writer]].
It won the Example Prize. The story follows J. R. Keeper, who guards an orchard.` must give
`The Glass Orchard is a 1987 novel by A. B. Writer. The story follows J. R. Keeper, who guards an orchard.`
(the bracket with the French name goes, the initials don't end a sentence, the prize sentence is not a premise).

## Built

Files (all new): `src/describe.py`, `data/descriptions.json`, `tests/test_describe.py`, this log. No existing file changed.
Branch `xm-t1-descriptions`, base `1cd36e2`. Run: `python src/describe.py` (offline, about 5 s).

**Seen failing first:** the tests were run against a stub module: 126 failed, 61 passed, each on a wrong value (no import
error). Tests added later for errors found in the real output were also run before their fix.

### Result of the real run (2026-12-28, from the copied cache)

`titles 595 | with a premise sentence 414 | first sentence only 181 | problems 0`. With premise: tv 94 of 139, movie 113
of 165, book 91 of 156, game 116 of 135. Length 62 to 710 characters, median 265. Same bytes on a second run and with
another `PYTHONHASHSEED`.

Script check of all 595: 0 leftover markup, 0 refused by `flaw()`, 0 unbalanced brackets or quotes, 0 without a sentence
end. Three hits looked at and correct as Wikipedia has them: "by, and starring" (Citizen Kane), "and, at the same time"
(Hannibal), "Louis Philippe I." (The Count of Monte Cristo). "5pb." (Steins;Gate) is a company name.

### Reading the premise sentences (first build; the rule it describes was replaced after the review)

The rule was written from the text, then corrected from samples and from a read of 213 more. 96 titles (seed 41) were
held out from that tuning and read afterwards: 69 had a premise sentence, **2 were wrong** (one described the book's
structure, one its themes) and 2 more leaned on a sentence that isn't shown. General rules then removed those three kinds
of error, and every description those and later changes altered was read. A last sample of 96 (seed 97) of the final
output: 61 premise sentences, **0 wrong**. That sample is **not unseen**: by then most of the catalogue had been looked at,
so it shows no known error is left in it, not how the rule does on new pages.

Kinds of wrong sentence found and refused: film photography and filming dates, what a director or author wanted or argued,
reception that uses a story word, a game's design aims, editions and added chapters, other books or series in the same
world, a later season, a spin-off, structure and themes.

Weak but true, left in: some only give the setting ("The story is set in Los Angeles."), a few describe play more than
story, and where the main premise sentence is refused (for example it names who produced the work) a title has either a
later, smaller one or none. A missing premise is preferred to a wrong one.

### Changes to Wikipedia's wording (CC BY-SA asks that they be indicated)

No word is added or reworded. Removed: footnotes, references, hatnotes, boxes, files, block quotes and list lines; every
bracket that holds a foreign name, transliteration or pronunciation (the whole bracket, whatever else is in it); English
titles written through Japanese-name templates keep the English name only; italic and link markup. Step 1.3b should say
on the page that the text is from Wikipedia (CC BY-SA 4.0), shortened.

A template whose words can't be rendered faithfully (money, unit conversion and the like) is never guessed: the sentence
holding it is not used, and if it is the first sentence the title is a problem and the run fails.

### For later steps

- After `catalogue.py` changes titles or pages, run `describe.py` again. The test on the committed file checks the ids and
  their order, **not** that the text matches the cached page.
- `catalogue.plain()` still leaves holes in the story text; this step did not touch it.

## Checks

- `python -m pytest -q`, run as three parts at once: `tests/test_describe.py` 534 passed; `test_catalogue.py` +
  `test_people.py` 233 passed; `test_embeddings.py` + `test_engine.py` + `test_filter.py` 184 passed (951 in all).
- `ruff check --isolated --target-version py310 --select E9,F,B,BLE,S110` on both Python files: clean.
- Mutants, in scratch copies: every statement, condition operand, list and dict entry and regex alternative of
  `describe.py`, one at a time (608). The last full run left 4: three lines under `__main__`, which the in-memory
  harness can't reach and which were then broken on disk (4 mutants there, all caught), and one redundant operand,
  since removed. Earlier runs left 293 and 20; they led to shorter rules and more tests.

## Fixing the first review (2026-12-28)

**Split, fixed before any change to the rule:** a title is in half A when `int(sha1(id utf-8).hexdigest(), 16) % 2 == 0`,
else in half B. Only half A is read while the rule is changed. Half B is measured once, at the end. Not clean: the
review named titles it had judged (Arrival, Moon, The Terminator, Haider, The Social Network, Max Payne, Life Is Strange,
In the Mood for Love, Oldboy, The Princess Bride, Scarface, Code Geass), and the first build had read much of the
catalogue, so half B is unread by this fix but not unseen by the project.

### Half B, measured once, before any change made from it (the honest numbers)

316 titles; 256 with a premise, 60 without. Read: the first 100 with a premise in sha1 order, and all 60 without.

- **Wrong premises: 4 of 100** (a sentence that only names an actor's part; one on combat; one on the author's style; one
  on what the producers set out to do).
- **Clear premises missed: 25 of the 60 without** (judgement calls; 22 to 26 would be defensible). Over the half that is
  about 25 of 281 titles that have one.

Both are worse than on half A, where the rule was written. Causes are general, so they are fixed below; after that half B
is no longer unseen.

### What changed after the review

**B1, the rule.** Rebuilt as three kinds of sentence cue and one refusal list, in place of one cue list and 98 refusals:

- `PLAIN`: says what happens, about the work or a part in it ("follows", "portrays", "stars X as Y, a ...", "the player
  controls", "the series begins ..."). Words about the making don't count against it.
- `SETTING`: a setting or subject given in passing ("is set in", "takes place"). Refused when a `MAKING` word is there.
- `NOT_PREMISE`: how it was received, what somebody meant by it, another work or a later part, how it is built or played.

Design choice that follows from "a clear story clause outweighs it": a sentence such as "Directed by X, the film follows
Y" is now a premise, and is shown with its mention of who made it.

**B2.** `unbroken()`: a line with no words is dropped only where no sentence runs through it, so
"a film that cost / {{USD|1 billion}} / to make." keeps the gap, and the title is reported instead of shortened.

**B3.** A premise at sentence nine is tested; the mutant `told[1:3]` fails it.

**Lists, alternatives before -> after:** NOT_PREMISE 98 -> 29, plus 16 in MAKING; STORY 16 -> 23 in PLAIN and 9 in
SETTING (the cue lists grew: that is where the recall came from); SILENT 46 -> 7; ABBREVIATION 24 -> 18; TEXT 17 -> 10;
SHOWS 5 -> 3; FOREIGN_SHOWS 23 -> 16. 229 -> 131 in all. Hatnotes and boxes need no names because their line holds no
words. Unnamed templates still count as missing words, so a removed name can lose a premise or stop the run by name; it
can't put a wrong word on the page. Entries kept with no title needing them guard a plausible error and have a test
(reception words, sequels and spin-offs, "adapted into", "followed by", "other", "same world", "filming", "shot",
"premiered", "aired").

**Changes made after the half B measure** (so not measured on unseen text): a narrator's or actor's part ("who
portrays", "who narrates", "stars as a new character") no longer counts; "tell a story" no longer counts; "as the
protagonist" needs a cast verb and a comma; "Combat focuses on" is refused; "producers", "writing", "prologue" count as
making words; the first-person and combat refusals were narrowed; and cues were added for "narrates", "tells the history
of", "tells four tales", "covers the life", "opens with", "begins three years after", "told from the point of view of",
"the protagonist of the series is", "in the book", "largely set", "the story occurs", "is a mystery set in". After these
I read every half B premise and every description they changed, and found no wrong one left that I am sure of. That is
not a measurement.

Also after the measure, with no change to the output: redundant `\b`, `?` and `portrays` pieces were removed from the
patterns, `critic(?!al\b)` became `critic(?!al)` ("critically wounded" had been refused), "a sunset in" no longer reads as
"set in", and a problem now names the whole first sentence.

### Result after the first review (2026-12-28, same cache; the counts are superseded below)

`titles 595 | with a premise sentence 507 | first sentence only 88 | problems 0` (first build: 414 and 181). With a
premise: tv 116 of 139, movie 152 of 165, book 116 of 156, game 123 of 135. Half A 239 of 279, half B 268 of 316. Length
62 to 710 characters, median 288. Script check of all 595: no markup, hole, doubled space or punctuation, nothing
refused by `flaw()`, every premise is one whole sentence of its page. Looked at and correct as Wikipedia has them:
"28 Days Later...)", "Bros.", "5pb.", "Campbell Jr.", "Louis Philippe I.".

### Known limits

- A premise may lean on a sentence that isn't shown: it may name a person or thing introduced there, or open with "It"
  meaning something said in between. Only "also" or "instead" straight after "It" or "The <one word>" is refused.
- A premise can be about another work. The paragraph is cut only at a sentence that opens "A/An ... sequel, prequel,
  spin-off, follow-up, remake, reboot or adaptation". Another work brought in any other way ("The sequel, ...", "The
  studio later ordered a spin-off") doesn't cut it, and no check proves that none of the premises is about one.
- The cut errs towards losing a premise: a sentence about the work itself that opens that way without "to/of/from X,
  the/it" is taken for another work.
- Plural story verbs don't count ("follow", "are about"), so some real premises are missed (Fargo, Narcos).
- After an initial or "C.C." a new sentence is not split off unless it opens with a common word, so two can be shown
  as one (Code Geass).
- Story sentences that name no story verb, setting or part ("Elite con artists rob the rich of a city") are missed.
- Some premises give only a setting ("The story is set in Los Angeles."), or describe play or parts rather than plot.
- A premise may mention what the work is based on, who made it or when it came out, when it also plainly says the story.
- "Follows" meaning "comes after" counts as a story verb. None was seen in the output.
- A story told through the cast list or through "these survivors" is missed (The Walking Dead gets the first sentence
  only).

**Seen failing first (review fixes):** the new tests were run against the reviewed code (with `PLAIN`, `SETTING` and
`MAKING` aliased to its two lists): 100 failed on behaviour, among them the four box-line tests (B2) and 48 of the cue
cases (B1). The far-down premise test (B3) passes on the reviewed code and was shown failing against `told[1:3]`.

### Checks (review fixes; they replace the "Checks" section above)

- `python -m pytest -q`, in three parts at once: `test_describe.py` 493 passed; `test_catalogue.py` + `test_people.py`
  233; `test_embeddings.py` + `test_engine.py` + `test_filter.py` 184 (910 in all).
- The §11.6 `ruff` line on both Python files: clean.
- The tests pass in a copy without `data/cache`, and write only to `tmp_path`.
- Mutants, in copies outside the worktree. Each of the 213 code lines of `describe.py` deleted: 134 fail a test, 79
  are no longer valid Python. 862 mutants of operands, conditions, numbers, entries and every regex part: 3 survived the
  last full run; one was then given a test, and two change nothing (`lines[i + 1:]` from `i`, where the current line has
  no words; `revisions[0]` to `[-1]`, where a reply holds one revision).
- Same bytes with another `PYTHONHASHSEED`.

## Fixing the second review (2026-12-28)

**Micro-plan.** `describe()` and two patterns in `src/describe.py`. At risk: I5 (one rule for every title), P3 (a rule
that over-catches or misses). Results effect: none until step 1.3b shows the text. Worked example: "Glass is a series. It
ran for years. / A sequel series, Pane, began in May. It follows a glazier." must give "Glass is a series." alone.

1. **Another work (the blocker).** `OTHER_WORK`: from a sentence that opens "A/An ... sequel/prequel/spin-off/follow-up/
   remake/reboot/adaptation" (up to four words before that one) to the end of its paragraph, nothing is a premise.
   Excepted, as about the work itself: "... to/of/from X, the/it". The title's first sentence is never tested. Adaptations
   fit the same rule.
2. **Leaning sentences.** `NOT_PREMISE` also refuses `^(it|the <one word>) (also|instead)`; the search goes on.
3. **Plural verbs: not allowed, now a known limit.** Simulated on all 595 with fixes 1 and 2 in place and plural forms of
   follow, depict, portray, chronicle, recount, dramatize, trace, narrate, revolve, focus, centre and "are about": six
   premises change. Two read right (Fargo, Castlevania); four don't (Narcos: a later season; War and Peace: what the
   author said about the form; World War Z: "is a follow up to"; The Witcher 3: "follow" meaning "come after").
4. The claim under "FOR IMPLEMENTATION" that a premise is never about another work is corrected, and the known limits.

**Every description that changed** (3, all lose their premise; read against the raw introductions):

- `tv:Castlevania (TV series)` (fix 1). Before: "Castlevania is an American adult animated action horror television
  series created and written by Warren Ellis for Netflix. The series focuses on Richter Belmont, a descendant of Trevor
  and Sypha, and Maria Renard during the French Revolution, with James Callis reprising his role as Alucard." After: the
  first sentence alone.
- `tv:Columbo` (fix 2). Before: "Columbo is an American crime drama television series starring Peter Falk as Lieutenant
  Columbo, a homicide detective with the Los Angeles Police Department. It instead revolves around how a perpetrator known
  to the audience will finally be caught and exposed." After: the first sentence alone.
- `tv:Narcos` (fix 2). Before: "Narcos is an American crime drama television series created and produced by Chris
  Brancato, Carlo Bernard, and Doug Miro. The series also focuses on Escobar's interactions with drug lords, Drug
  Enforcement Administration (DEA) agents, and various opposition entities." After: the first sentence alone.

**Result now** (`python src/describe.py`, same cache): `titles 595 | with a premise sentence 504 | first sentence only 91
| problems 0`. With premise: tv 113 of 139, movie 152 of 165, book 116 of 156, game 123 of 135. Length 62 to 710
characters, median 287. Same bytes on a second run with another `PYTHONHASHSEED`. Script check of all 595: no markup,
hole, unbalanced bracket or quote, doubled space or punctuation; every premise is one whole sentence of its page.

**Checks.**

- Seen failing first: on the reviewed code, 20 new tests failed on behaviour (for example `'It also follows a guild.'`
  was a premise). The tests for sentences about the work itself pass there, and are shown failing by the mutants.
- `python -m pytest -q`, in three parts at once: `test_describe.py` 522 passed; `test_catalogue.py` + `test_people.py`
  233; `test_embeddings.py` + `test_engine.py` + `test_filter.py` 184 (939 in all).
- The §11.6 `ruff` line on both Python files: clean. The description tests pass in a copy without `data/cache`.
- Mutants: 62 of the changed lines and new pattern pieces, in scratch copies; 61 fail a test. A survivor in the first
  run (no year between "A" and "remake") got a test. The one left is equivalent: making the subject optional in
  `^(it|the \w+) ` only adds sentences that open with a space, and there are none.

**Reviewer's other nits, left alone:** some cues affect one title each; `{{page needed}}` and `{{clarify}}` are not listed
as silent templates; "ca." and "approx." are read as sentence ends.

## FOR IMPLEMENTATION (paste in step 1.3b)

### Descriptions (`src/describe.py`)

`python src/describe.py` writes `data/descriptions.json`: `{id: text}` for every title of `data/catalogue.json`, in its
order. It reads only the pages in `data/cache/`, through each row's `page` and the cache's redirects, and downloads
nothing. The text is the first sentence of the Wikipedia introduction, plus the first later sentence of the introduction
about the premise. A sentence is that if it says what happens (`PLAIN`), or gives a setting (`SETTING`) without a word
about the making (`MAKING`), and `NOT_PREMISE` doesn't refuse it (reception, intent, another work, play, or "It also"
and "The series instead", which lean on a sentence not shown). Those four see the sentence only. In each paragraph,
nothing is taken from a sentence that opens "A/An ... sequel/prequel/spin-off/follow-up/remake/reboot/adaptation" on
(`OTHER_WORK`), unless it reads "to/of/from X, the/it". The rules lower the chance of a premise about another work; they
don't rule it out. It may mention what the work is based on or who made it.

Templates are dropped, rendered or marked as missing words by name (`SILENT`, `TEXT`, `SHOWS`, `FOREIGN_SHOWS`);
anything unlisted is missing words, unless it stands on a line of its own between sentences, where it is a box or hatnote
and goes with its line. A sentence with missing words is never shown. A title with no page or no usable first sentence is
named, the script exits 1 and the old file stays. The file is written beside and swapped in. Tests:
`tests/test_describe.py`. Source: Wikipedia, CC BY-SA 4.0; the page must credit it.
