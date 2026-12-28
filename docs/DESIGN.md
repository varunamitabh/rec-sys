# Design: what we are building and why

Status: v1.0, 2026-12-27. The reasons behind each choice are in [DECISIONS.md](DECISIONS.md). Background and sources are in the [research report](../Cross-media%20recommender%20research%20and%20plan.md); where the two disagree, this file wins.

## 1. The idea

A platform where people make their own profile, log the films, TV and anime, books and manga, and games they have watched, read or played, and get recommendations from what they log. Log one title and get related titles in **all** of them, with a reason that is true. Liking *Game of Thrones* should lead to political fantasy novels and to games about crumbling orders and divided loyalties, not only to "more fantasy TV".

It is a non-commercial portfolio project, meant for many users and not only its author (D-16). Nothing of the platform exists yet: Phase 0 tests the engine it depends on.

## 2. What the user decided

| Topic | Decision | Entry |
|---|---|---|
| Kind of match | Themes and mood first. "People who like this also like that" comes later, once there are users | D-02 |
| Boldness | Mostly safe picks | D-02 |
| Starting point | Recommend from single logs, then grow into a taste profile (taste, mood, themes, habits) | D-02 |
| Scope | All four media, with anime, manga, and Indian and other non-English titles | D-02 |
| Data | Open or openly licensed, public data only. No company APIs | D-03 |
| End product | A platform with user profiles, logging and recommendations from the logs | D-16 |
| Order | Prove quality on about 500 titles first. No app until then | D-01 |

## 3. The bet

Raw facts and raw text both fall short:

- *Game of Thrones* and *Red Dead Redemption 2* share no value in the 11 Wikidata properties checked, so facts alone never connect them.
- Plain text comparison mostly learns "this is a video game". With whole articles, 72% of top matches stayed in the same medium, against 24% by chance (RESULTS R1).

**The bet:** describe every title with the same small set of words, whatever its medium, and compare those descriptions. This is the *theme profile*:

| Part | Example | Share of the score |
|---|---|---|
| Themes, most important first | power, betrayal, family | 45% |
| Tone | epic, brutal, tense | 20% |
| World | medieval-fantasy, royal-court | 15% |
| Story shape | ensemble, war-campaign | 12% |
| Scale, 1 (intimate) to 4 (epic) | 4 | 8% |

A small bonus, at most 0.10, applies when two titles share a maker (writer, author, creator, studio, or director except for TV) or performers, or one inspired the other (D-15). Each medium is ranked separately, so books compete with books. Different versions of the same story are removed, because an adaptation is not a discovery.

## 4. Phase 0: the quality test

**Question:** does theme matching give better picks than simpler methods?

**How it works.** For each of 50 starting titles, every method gives two picks in each of the other three media. The picks are pooled, shuffled and rated by the user as Great (3), Good (2), Similar (1), Bad (0) or Don't know (D-14), without seeing which method chose what.

| Method | What it does | Role |
|---|---|---|
| `profile` | Theme profiles, as above | **The one being tested** |
| `text` | Word overlap between plot summaries | Simple rival |
| `genre` | The most famous titles sharing a genre | Simple rival |
| `embedding` | An open text model (nomic-embed-text), run locally | Simple rival, the strongest |
| `chatbot` | Claude's direct picks | Shown for comparison, no pass mark |

### The pass rule (fixed 2026-12-27, D-08)

Read from top to bottom; the first case that applies decides.

1. **Fewer than 30 usable starting titles:** no verdict. The scorer shows how many are done and no scores.
2. **`profile` beats `text`, `genre` and `embedding`, each with a 95% interval entirely above zero:** theme matching works. Go on to Phase 1.
3. **`profile` is worse than any of the three, with the interval entirely below zero:** it does not work as built. Stop, find out why, and don't build an app on it.
4. **Otherwise:** inconclusive. Say which rivals it did and didn't beat, and claim nothing more.

- *Usable* means every pick on that title has an answer and every method has at least one pick that wasn't "Don't know". The titles in D-09 are left out.
- The difference is taken per starting title, and the interval comes from resampling titles.
- All three must pass, so no further correction for multiple comparisons is needed.
- "Don't know" is left out of the averages, and its share is shown for each method, because a method could look good by making obscure picks nobody can judge.
- The `chatbot` comparison is printed as information only. Its picks were fixed in advance, so they alone don't go through the one-per-franchise rule; 3 of its 150 slots hold two titles of one franchise.
- **The first verdict is final** (D-13). Rating more afterwards and scoring again is allowed, but it doesn't replace the verdict.

**Why 30.** A simulation for the 0 to 3 scale (RESULTS R7) says how often the rule finds a real advantage over three equally good rivals. The ranges come from two guesses about how much ratings vary. So far 40% of the user's answers were "Don't know" (R6), so the last two columns are the ones to expect:

| Usable titles | 0.3 better, every pick known | 0.45 better, every pick known | 0.3 better, 40% "Don't know" | 0.45 better, 40% "Don't know" |
|---|---|---|---|---|
| 25 | 31% to 56% | 74% to 95% | 19% to 37% | 52% to 80% |
| **30** | 39% to 67% | 84% to 98% | **25% to 46%** | **63% to 89%** |
| 35 | 47% to 76% | 90% to 99% | 30% to 53% | 71% to 93% |
| 48 | 66% to 91% | 98% to 100% | 44% to 72% | 88% to 99% |

**A false win** happens at most 0.4% of the time when the rivals are equally good. When `profile` only ties with one rival and is well ahead of the other two, it is about 3% at 30 titles.

More titles are better. 30 is the least worth reading, and with a small advantage "inconclusive" is the likelier answer there. The user confirmed 30 for the new scale on 2026-12-28 after seeing only the figures for known picks. They were shown the corrected ones the same day and haven't changed it.

### What the test cannot show

- **It is one person's taste.** It says whether this works for the user, not for people in general.
- **`profile` and `chatbot` share a source.** Claude wrote both, so their comparison is between two uses of the same knowledge.
- **The profiles are not made the way the finished product would make them.** Before any app, an open local model must reproduce them well enough (Phase 1 gate).
- The titles were chosen by hand and lean towards famous ones.

## 5. Keeping the test honest

| Way to fool ourselves | Guard |
|---|---|
| Knowing which method made a pick | Pooled, shuffled, no method names on the page; nobody tells the user (I1) |
| Changing the engine after seeing output or scores | Weights and picks frozen before rating (I3) |
| Looking at the score, then rating more until it passes | No scores under 30 titles; the first verdict is saved and is final |
| Moving the finish line | The pass rule is fixed above, before any score was seen |
| Giving our method an easier job | Same catalogue, same filter, same number of picks for every method (I5) |
| Dropping awkward cases quietly | "Don't know" shares, unfinished titles and left-out titles are always printed (I6) |
| Reasons that sound good but aren't true | A reason may use only tags and links both titles have (I7) |
| Winning because rivals are weak | A modern text model is included, and the rivals get clean story text (D-12) |

## 6. Data sources

| Source | Used for | Licence |
|---|---|---|
| Wikipedia | Plot and theme text, article names | CC BY-SA 4.0, credit needed |
| Wikidata | Identity, type, genre, makers, cast, names, franchise, popularity | CC0 |
| Open Library | Books, later phases | Open dumps |
| TVmaze | TV, later phases | CC BY-SA, credit needed |
| nomic-embed-text | Local text model | Apache 2.0 |

Not used, by the user's rule: IGDB, Hardcover, RAWG, Trakt, Steam, TMDB, and any scraping of Letterboxd, Goodreads, Serializd, Backloggd or IMDb.

## 7. Phases

Only Phase 0 is approved. The rest is direction, and each phase is planned and approved before it starts.

| Phase | Builds | Gate to the next one |
|---|---|---|
| **0. Prove it** (now) | 595 titles, five methods, blind test | The pass rule in §4 |
| 1. Open profiles | An open local model writes profiles from Wikipedia text; a larger catalogue | Its profiles score close to Phase 0's in the same kind of test |
| 2. The platform | User profiles; search, log and rate titles; recommendations with reasons from what was just logged | The user uses it themselves, and a second person can use their own profile |
| 3. Taste profile | Picks from a user's whole history: taste, mood, themes, habits | Beats single-log picks |
| 4. Import | The user's own export files | A real export matches cleanly |
| 5. People | "People who like this also like that" | Enough users exist |
