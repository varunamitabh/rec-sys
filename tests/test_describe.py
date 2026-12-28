"""The description of each title: what is taken from the introduction, and what is refused. Offline.

The wikitext shapes are copied from pages in data/cache (named beside each), with made-up titles and people."""
import json, shutil, subprocess, sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
import catalogue  # noqa: E402
import describe  # noqa: E402


def text(raw):
    """The whole introduction as plain text, one paragraph per line."""
    return "\n".join(describe.paragraphs(raw))


# ---- the introduction ----
def test_the_introduction_leaves_out_hatnotes_infoboxes_and_everything_from_the_first_heading():
    # shape: Game of Thrones
    raw = ("{{Short description|American fantasy drama TV series}}\n{{About|the TV series|the franchise|Glass (franchise)}}\n"
           "{{Redirect|GoG|other uses|GOG (disambiguation){{!}}GOG}}\n{{pp-vandalism|small=yes}}\n{{Use mdy dates|date=August 2026}}\n"
           "{{Infobox television\n| image = Glass.jpg\n| genre = {{Plainlist|\n* [[Action television|Action]]\n}}\n"
           "| first_aired = {{Start date|2011|4|17}}\n}}\n'''''Glass Orchard''''' is a drama.\n\nIt has a second paragraph.\n\n"
           "== Premise ==\nA body sentence.\n")
    assert describe.paragraphs(raw) == ["Glass Orchard is a drama.", "It has a second paragraph."]


def test_a_heading_inside_a_comment_does_not_end_the_introduction():
    raw = "'''Glass''' is a drama.<!--\n== Old heading ==\n--> It stays.\n\n== Plot ==\nBody."
    assert describe.paragraphs(raw) == ["Glass is a drama. It stays."]


def test_files_tables_quotes_and_lists_are_not_prose():
    # shapes: Adventure Time (a file with a linked caption), Star Trek: The Next Generation (blockquote), Ramayana (list)
    raw = ("[[File:Tree House.png|thumb|The [[Tree|House]] from Glass. A caption sentence.]]\n"
           "{|class=\"wikitable\"\n|-\n| A cell.\n|}\n'''Glass''' is a drama. Its voice-over stated the purpose:\n"
           "<blockquote>Space: the final frontier. These are the voyages.</blockquote>\n"
           "* A list line that follows a hero.\n:''For the film, see elsewhere.''\n# Another.\n\nThe end.")
    assert describe.paragraphs(raw) == ["Glass is a drama. Its voice-over stated the purpose:", "The end."]


def test_one_sentence_per_source_line_is_still_one_paragraph():
    raw = "'''Glass''' is a drama about a man\nwho keeps an orchard."
    assert describe.paragraphs(raw) == ["Glass is a drama about a man who keeps an orchard."]


def test_html_and_entities_are_shown_as_a_reader_sees_them():
    # shapes: It (novel) <sup>, Friends <abbr>, Delhi Crime <nowiki/>, Station Eleven &nbsp;, Dexter &hairsp;
    raw = ("'''Glass''' is his 22<sup>nd</sup> book<br />and a <abbr>n</abbr><abbr>umber</abbr> 1&nbsp;hit for "
           "''Glass''<nowiki/>'s maker &amp; heirs&hairsp;.")
    assert text(raw) == "Glass is his 22nd book and a number 1 hit for Glass's maker & heirs."


def test_links_show_their_words():
    raw = ("'''Glass''' is a [[Spain|Spanish]] [[heist]] [[crime drama]] in ''[[Mad Glass|The ''Mad'' Saga]]''"
           " [https://example.org official site].")
    assert text(raw) == "Glass is a Spanish heist crime drama in The Mad Saga official site."


# ---- templates that carry words, and those that don't ----
@pytest.mark.parametrize("raw, shown", [
    ("Created by {{nowrap|[[D. B. Writer]]}} alone.", "Created by D. B. Writer alone."),      # Game of Thrones
    ("Seen in ''Glass''{{'s}} run.", "Seen in Glass's run."),                                 # Better Call Saul
    ("Seen in ''Glass''{{'}}s run.", "Seen in Glass's run."),                                 # Sherlock
    ("A{{nbsp}}drama here.", "A drama here."),                                                 # Dexter, Terminator 2
    ("A drama{{snd}}of sorts.", "A drama – of sorts."),                                       # Watchmen
    ("A drama{{mdash}}of sorts.", "A drama—of sorts."),                                       # Paatal Lok
    ("A drama{{em dash}}of sorts.", "A drama—of sorts."),                                     # Adventure Time
    ("A drama{{hsp}}{{px2}}{{two pixel space}}.", "A drama."),                                 # Dexter, Genshin Impact
    ("The sinking of {{RMS|Glassic}} in 1912.", "The sinking of RMS Glassic in 1912."),       # Titanic
    ("Drawn from {{lang|ja-Latn|[[Hojoki]]}} itself.", "Drawn from Hojoki itself."),          # Princess Mononoke
    ("A Korean game, {{xlit|ko|[[Squid (game)|ojingeo]]}}, is played.", "A Korean game, ojingeo, is played."),  # Squid Game
    ("A {{translit|ja|[[jidaigeki]]}} film.", "A jidaigeki film."),                           # Seven Samurai
    ("With {{ill|Shirine Actor|fr}}.", "With Shirine Actor."),                                # Lupin
    ("Called {{langx|fr|Verre}} there.", "Called Verre there."),
    ("Called {{transliteration|ja|Garasu}} there.", "Called Garasu there."),
    ("Called {{xlit|ko|Yuri}} there.", "Called Yuri there."),
    ("Glass (or ''Pane''{{--)}} is a game.", "Glass (or Pane) is a game."),                    # WALL-E, Baldur's Gate 3
])
def test_a_template_that_shows_words_keeps_them(raw, shown):
    assert text(raw) == shown


def test_footnotes_and_maintenance_marks_disappear_without_a_trace():
    # shapes: The Witcher ({{efn}} with a template inside), Neon Genesis Evangelion ({{sfn}}), BoJack ({{refn}}),
    # Project Hail Mary ({{r}}), Jane Eyre ({{Who}}), Project Hail Mary (<noinclude>)
    raw = ("<noinclude>{{Requested move notice|1=Glass (novel)}}</noinclude>\n"
           "'''Glass'''{{efn|Original title in {{langx|pl|Szklo}}. Another sentence.}} is a drama{{sfn|Haslem|2007|p=113}}."
           " It is old{{refn|group=note|Renamed in ''[[Glass|Glasses]]'' (later).}},{{citation needed|date=May 2026}}"
           " very{{Who|date=December 2025}} old.{{r|deadline-2014}} It ends."
           "<ref name=\"a/b\" /><ref>{{cite web|title=A title. With full stops}}</ref>")
    assert describe.paragraphs(raw) == ["Glass is a drama. It is old, very old. It ends."]


def test_a_sidebar_template_on_its_own_line_does_not_spoil_the_sentence_after_it():
    # shape: Mahabharata ({{Hindu scriptures}}, {{Culture of India}} before the opening)
    raw = "{{Hindu scriptures}}\n{{Culture of India}}\n'''Glass''' is an epic."
    assert describe.paragraphs(raw) == ["Glass is an epic."]


@pytest.mark.parametrize("raw", [
    "A {{convert|50|by|20|km|miles|adj=on}} cylinder.",   # Rendezvous with Rama: the shown words are computed
    "It cost {{USD|1 billion}} to make.",                 # The Rings of Power
    "It is pronounced {{IPA|es|la kasa}} there.",         # a pronunciation outside brackets would leave "pronounced  there"
    "By {{Nihongo||鬼|Oni}} standards.",                  # no English name to show
    "A {{some new template|word}} film.",                 # anything not listed
])
def test_a_template_whose_words_are_not_known_marks_the_sentence_as_unshowable(raw):
    [p] = describe.paragraphs(raw)
    assert "template" in describe.flaw(p)


# ---- lines that hold no words ----
def test_a_template_on_its_own_line_in_mid_sentence_is_not_lost_with_its_line():
    # "a film that cost to make." would pass every check
    raw = "'''Glass''' is a film that cost\n{{USD|1 billion}}\nto make."
    [p] = describe.paragraphs(raw)
    assert "template" in describe.flaw(p)
    with pytest.raises(ValueError, match="template"):
        describe.describe(raw)


def test_a_later_sentence_that_runs_through_such_a_line_is_passed_over():
    raw = "'''Glass''' is a film. It follows a man who owes\n{{USD|1 billion}}\nto a bank. It is set on Mars."
    assert describe.describe(raw) == ("Glass is a film. It is set on Mars.", True)


def test_a_template_that_opens_a_sentence_right_before_the_next_line_is_kept():
    [p] = describe.paragraphs("{{USD|1 billion}}\nwas the cost of '''Glass'''.")
    assert "template" in describe.flaw(p)


def test_a_next_line_opening_in_lower_case_carries_on_the_sentence_a_template_opened():
    [p] = describe.paragraphs("{{USD|1 billion}}\neBay paid for '''Glass'''.")
    assert "template" in describe.flaw(p)


def test_an_earlier_full_stop_does_not_finish_the_sentence_that_is_under_way():
    [p] = describe.paragraphs("'''Glass''' is old. It cost\n{{USD|1 billion}}\nEuros to make.")
    assert "template" in describe.flaw(p)


def test_a_template_that_opens_a_sentence_on_its_own_line_is_not_lost_either():
    [p] = describe.paragraphs("{{USD|1 billion}}\n{{some box}}\nwas the cost of '''Glass'''.")
    assert "template" in describe.flaw(p)


@pytest.mark.parametrize("before", [
    "'''Glass''' is old.", "'''Glass''' is old!", "Who made '''Glass'''?", "'''Glass''' is \"old.\"",
    "'''Glass''' (it is old.)", "'''Glass''' is old.<ref>Cite.</ref>", "'''Glass''' is old.{{efn|A note.}} ",
])
def test_a_box_between_two_sentences_goes_with_its_line(before):
    plain = describe.paragraphs(before)[0]
    assert describe.paragraphs(before + "\n{{some box|x}}\nIt is new.") == [plain + " It is new."]


def test_a_line_of_punctuation_in_mid_sentence_stays():
    assert text("'''Glass''' is a film about a man\n{{efn|A note.}}.\nIt is old.") == "Glass is a film about a man. It is old."


# ---- brackets ----
def test_a_bracket_with_a_foreign_name_or_pronunciation_is_dropped_whole():
    # shape: Money Heist
    raw = ("'''''Glass Heist''''' ({{langx|es|'''La casa de vidrio'''|link=no}}, {{IPA|es|la kasa|}}, "
           "{{Literal translation|The House of Glass}}) is a [[Spain|Spanish]] drama.")
    assert text(raw) == "Glass Heist is a Spanish drama."


def test_dropping_a_bracket_leaves_no_space_before_a_comma():
    # shape: Mahabharata, with a reference between the two pronunciations and the transliteration
    raw = ("'''''Glassa''''' ({{IPAc-en|g|l|a|s}} {{respell|GLA|sa}};<ref>A dictionary.</ref> "
           "[[Sanskrit]]: {{IAST3|Glāssam}}, {{lang|sa|ग्लास}}), also called Glass, is an epic.")
    assert text(raw) == "Glassa, also called Glass, is an epic."


@pytest.mark.parametrize("inside", [
    "{{Korean|hangul=올드}}", "{{Korean/auto|^오징어|rr=yes}}", "{{ko|신의}}", "{{zh|t=天}}", "{{lang-zh|t=臥|s=卧}}",
    "{{lang-rus|Стекло|Steklo}}", "{{Transliteration|ja|Garasu}}", "{{translation|Glassworld}}", "{{lit|The Glass}}",
    "Japanese: {{Nihongo|Glass|ガラス|Garasu}}", "{{IPAc-cmn|wo|4}}", "{{respell|GLASS}}",
    "{{IPA|es|la kasa}}", "{{Literal translation|The House}}"])
def test_every_kind_of_foreign_name_takes_its_bracket_with_it(inside):
    assert text(f"'''Glass''' ({inside}) is a film.") == "Glass is a film."


def test_a_nested_bracket_goes_with_the_outer_one():
    raw = "'''Glass''' (known there (formally) as {{lang|ja|ガラス}} (1999)) is a film."
    assert text(raw) == "Glass is a film."


def test_other_brackets_are_kept():
    # shapes: Game of Thrones (years), Dune (actors)
    raw = "'''Glass''' (2011–2019) follows Paul ([[Timothy Actor|Actor]]) (and [a] friend)."
    assert text(raw) == "Glass (2011–2019) follows Paul (Actor) (and [a] friend)."


def test_a_footnote_leaves_no_empty_or_half_empty_bracket():
    raw = "'''Glass''' ({{efn|A note.}}) is a film ( ; born 1999; {{efn|B.}}) here [{{efn|C.}}]."
    assert text(raw) == "Glass is a film (born 1999) here."


def test_japanese_titles_written_as_one_template_keep_the_english_name_only():
    # shapes: Cowboy Bebop ({{Nihongo|…|lead=yes}}), Spirited Away ({{nihongo foot|…}}), Demon Slayer (a template inside)
    for raw in ("{{Nihongo|'''''Glass Bebop'''''|ガラス|Garasu|lead=yes}} is an anime.",
                "{{nihongo foot|'''''Glass Bebop'''''|ガラス|Garasu|{{translation|\"Glass\"}}.|lead=yes|group=a}} is an anime.",
                "{{Nihongo|'''''Glass Bebop'''''|鬼|Oni|{{Tooltip|rgh.|rough translation}} 'Blade'|lead=yes}} is an anime."):
        assert text(raw) == "Glass Bebop is an anime."


def test_non_latin_letters_outside_brackets_are_kept():
    assert text("'''ガラス''' is an anime by Śūnya Müller.") == "ガラス is an anime by Śūnya Müller."


# ---- sentences ----
@pytest.mark.parametrize("sentence", [
    "It is by J. R. R. Keeper and George R. R. Orchard.",
    "It stars Mr. Glass, Mrs. Glass, Dr. Pane and Ms. Frame.",
    "It is set in St. Louis near Mt. Glass.",
    "It is based on a novella by John W. Frame Jr. And nothing else.",
    "It is a U.S. Army story, e.g. A war one, i.e. The usual.",
    "It is Vol. 2 of No. 5.",
    "It is set around c. 1200.",
    "It is by Glass Bros. Pictures.",
    "It is by John Frame Sr. And nothing else.",
    "It grew 2.5 times.",
    "It asks who goes there? and says no more.",
    "'''Glass Pirates!''' (also known as ''Panes!: Live the Pane'') is a game.",
    "It is a tale (first told in 1999. Later retold) of glass.",
    "He called it \"a pane. A frame\" and left.",
    "He called it “a pane. A frame” and left.",
    "It is about \"Dr.\" Pane.",
    "Glass Bros. hired Mr. The Who man.",
])
def test_a_full_stop_that_does_not_end_the_sentence(sentence):
    plain = describe.paragraphs(sentence)[0]
    assert describe.sentences(plain) == [plain]


@pytest.mark.parametrize("paragraph, expected", [
    ("It ran until 2011. The end came.", ["It ran until 2011.", "The end came."]),
    ("It is loud! Really?  Yes.", ["It is loud!", "Really?", "Yes."]),
    ("He said \"it is over.\" Then he left.", ["He said \"it is over.\"", "Then he left."]),
    ("It was made (in 1999.) \"Panes\" followed.", ["It was made (in 1999.)", "\"Panes\" followed."]),
    ("It is about World War I. The film follows it.", ["It is about World War I.", "The film follows it."]),  # 1917
    ("It is by Glass Bros. It was a hit.", ["It is by Glass Bros.", "It was a hit."]),
    ("He is John Frame Jr. He left.", ["He is John Frame Jr.", "He left."]),
    ("It is set in the U.S. In 1999 it ended.", ["It is set in the U.S.", "In 1999 it ended."]),
    ("It is set in World War II. 1944 was hard.", ["It is set in World War II.", "1944 was hard."]),
    ("A note: Émile left. Émile returned.", ["A note: Émile left.", "Émile returned."]),
    ("A sign) went up. Then it fell.", ["A sign) went up.", "Then it fell."]),
    ("It was made for NextGen. Pane bought it.", ["It was made for NextGen.", "Pane bought it."]),
    ("Mr. Pane left. Pane returned.", ["Mr. Pane left.", "Pane returned."]),
])
def test_a_full_stop_that_does_end_it(paragraph, expected):
    assert describe.sentences(paragraph) == expected


@pytest.mark.parametrize("short", ["Mr", "Mrs", "Ms", "Dr", "Prof", "St", "Mt", "Jr", "Sr", "vs", "Vol", "No", "Bros", "Lt",
                                   "Col", "Capt", "Sgt", "Gen"])
def test_no_abbreviation_before_a_name_cuts_a_sentence_in_two(short):
    # a cut here would be shown: "It follows Lt." passes every other check
    sentence = f"It follows {short}. Pane to war."
    assert describe.sentences(sentence) == [sentence]


# ---- what may be shown ----
@pytest.mark.parametrize("sentence, why", [
    ("A list of works:", "end"),
    ("It ends without a stop", "end"),
    ("It has a stop. But no end", "end"),
    ("It is a film (1999;) of glass.", "hole"),
    ("It is a film ( , 1999) of glass.", "hole"),
    ("It has a lone (bracket.", "bracket"),
    ("It has a lone ] bracket.", "bracket"),
    ("It has a \"lone quote.", "quote"),
    ("It has a “lone quote.", "quote"),
    ("It is by , set in glass.", "hole"),
    ("It is by the maker of , a film.", "hole"),
    ("It is a film () of glass.", "hole"),
    ("It is a film (, 1999) of glass.", "hole"),
    ("It is a film (1999; ) of glass.", "hole"),
    ("It left {{ here.", "markup"),
    ("It left }} here.", "markup"),
    ("It left [[ here ]] here.", "markup"),
    ("It left <span here.", "markup"),
    ("It left ''italics'' here.", "markup"),
    ("It left a | here.", "markup"),
    ("It left &thinsp; here.", "markup"),
    ("It left == here.", "markup"),
    ("", "end"),
])
def test_a_sentence_with_a_defect_is_refused(sentence, why):
    assert why in describe.flaw(sentence)


@pytest.mark.parametrize("sentence", [
    "Glass is a 1987 novel by A. B. Writer.", "It asks \"why?\"", "It is over (mostly).", "Is it over?", "It is over!",
    "It is a “drama” [sic] with a .22 rifle."])
def test_a_clean_sentence_is_accepted(sentence):
    assert describe.flaw(sentence) is None


# ---- the premise: shapes of real introduction sentences, with made-up names ----
@pytest.mark.parametrize("sentence", [
    # found by the first review: clear premises that were missed
    "It stars Ann Actor as Ana Pane, a glazier who faces a crisis.",                       # Moon
    "Ann Actor portrays Ana Pane, a glazier who is betrayed by an heir.",                  # Gladiator
    "Ann Actor plays K, a \"glass runner\" who uncovers a secret.",                        # Blade Runner 2049
    "It stars Ann Actor as the glazier, a woman sent back in time.",                       # The Terminator
    "The series begins about 100 years after the glass broke.",                            # House of the Dragon
    "Set amidst a conflict in 1995, Glass is a modern-day adaptation of an old tragedy.",  # Haider
    "Based on the 2009 book by Ann Maker, the film portrays the founding of a guild.",     # The Social Network
    "The story follows a glazier hooked on a designer drug.",                              # Max Payne
    "The plot focuses on Ana Pane, a photography student.",                                # Life Is Strange
    "A co-production between two studios, the film follows two neighbours.",               # In the Mood for Love
    "A loose adaptation of an older comic, the film follows a glazier.",                   # Oldboy
    "Adapted by Ann Maker from her novel, it tells the story of a farmhand.",              # The Princess Bride
    # a plain story clause stands even where the sentence also says who made the work or when it came out
    "Originally aired from 2008 to 2014, Glass follows a club of glaziers.",               # Sons of Anarchy
    "Originally published in 1969 by a press, the novel details the story of a family.",   # The Godfather (novel)
    "Inspired by two singers, the film is a coming-of-age story about a glazier.",         # Gully Boy
    "Directed by Ann Maker, the film follows a glazier.",
    "The screenplay, written by Ann Maker, focuses on a glazier.",
])
def test_a_plain_story_clause_is_a_premise_even_with_words_about_the_making(sentence):
    assert describe.is_premise(sentence)


@pytest.mark.parametrize("sentence", [
    "Glass follows a glazier.",                                        # Mad Men
    "The series depicts a guild.",                                     # The Lord of the Rings: The Rings of Power
    "The series portrays Ana as a farmer.",                            # Vikings
    "Glass chronicles the fall of a guild.",
    "She recounts the winter.",
    "The series dramatizes a race to the moon.",                       # For All Mankind
    "The series dramatises a race to the moon.",
    "The series traces the fortunes of a guild.",
    "The series traces two heists.",                                   # Money Heist
    "It tells the story of a guild.",
    "It tells the stories of two guilds.",
    "It tells the tale of a guild.",
    "Collectively they tell the early story of a guild.",              # Foundation
    "It tells of a glass world.",                                      # The Silmarillion
    "The plot revolves around a stolen pane.",
    "It primarily revolves around a glazier.",
    "The film focuses on an estranged couple.",
    "It centers on a glazier and her son.",
    "The film centres around a glazier.",
    "It mostly centres on a glazier.",
    "The plot concerns a group of glaziers.",                          # Lord of the Flies
    "It details a guild.",
    "The film examines the life of a glazier.",                        # Citizen Kane
    "The show examines the lives of two glaziers.",
    "The series presents a town without glass.",                       # Fahrenheit 451
    "The novel details the struggles of a guild.",                     # Gardens of the Moon
    "The book details the journey of a father.",                       # The Road
    "The story pivots on a triangle of lovers.",                       # Devdas
    "The story largely details a guild.",
    "The plot features a dystopia.",                                   # The Handmaid's Tale
    "The story features two glaziers.",
    "Its premise is that glass can speak.",                            # Jonathan Strange & Mr Norrell
    "It begins in 1982, when a ship appears.",                         # District 9
    "The film begins with a fire.",
    "The series begins when a pane breaks.",
    "The show begins about a year later.",
    "The novel begins after the war.",
    "The book begins as a glazier leaves home.",
    "The story properly begins in a port.",
    "The game begins with a heist.",
    "It is about a glass teacher.",                                    # Project Hail Mary
    "It is about an heir.",
    "It is about the winter.",
    "It is about two glaziers.",
    "It is about three glaziers.",
    "It is a story of an heir.",
    "The book is a comedy about the end of days.",                     # Good Omens
    "It is an epic war drama about glass.",
    "It is a tale of a guild.",
    "It is a story of the sea.",
    "It is a story of two cities.",
    "It is a tale of three glaziers.",
    "It stars Ann Actor as Ana Pane, a middle-class glazier.",         # The Family Man
    "It features Ann Actor as Ana Pane, an ageing glazier.",           # The Family Man
    "The cast is led by Ann Actor as Ben Blank, a famed detective.",   # Knives Out
    "Ann Actor and Ben Actor star as two people who fall in love.",    # Titanic
    "Starring Ann Actor, it is about her, who will not leave.",
    "Ann Actor plays the lead, who meets a strange man.",              # American Gods
    "Ann Actor plays a glazier whose past returns.",                   # The Last Samurai
    "It features a dhampir as the protagonist, as he explores.",       # Castlevania: Symphony of the Night
    "It stars a glazier as the main protagonist, in a port.",
    "A player controls a glazier.",
    "Players control Ana, a glazier.",
    "The player assumes a new identity.",
    "Players assume the role of a glazier.",
    "The player plays as a glazier.",
    "Players play as glaziers.",
    "The player takes on the role of a glazier.",
    "The player takes the role of a glazier.",
    "Players take control of a glazier.",
    "The player is tasked with a murder case.",                        # Pentiment
    "Players are tasked with a heist.",
    "In the film, a glazier is crowned.",                              # Black Panther
    "In the game's main storyline, Ana is locked in a glass prison.",  # Batman: Arkham City
    "In the book, glaziers are people who enter the zone.",            # Roadside Picnic
    "In the novel, glaziers rule.",
    "The film narrates the rise and fall of a glazier.",               # Goodfellas
    "The epic narrates the life of a glazier.",                        # Ramayana
    "It narrates the events around a war of glaziers.",                # Mahabharata
    "Glass narrates the story of two glaziers.",                       # Bajirao Mastani
    "Glass narrates how a guild rose.",
    "The film narrates the early life of a glazier.",                                # Shōgun (novel)
    "It tells the history of a guild.",                                # I, Claudius
    "It tells two intertwining tales.",
    "It tells three stories.",
    "It tells four intertwining tales of crime.",                      # Pulp Fiction
    "It tells five tales.",
    "The novel covers the early life of a glazier.",                   # Assassin's Apprentice
    "The film covers the lives of two glaziers.",
    "The novel examines the early life of a glazier.",
    "It opens with a glazier on a journey.",
    "The series begins three years after the glass broke.",            # The Leftovers
    "The story is a fictionalised account of the life of a glazier.",  # Vagabond
    "It is written in the perspective of Ana Pane, aged sixteen.",     # The Hunger Games
    "The book is told from the point of view of Ana, a glazier.",      # Klara and the Sun
    "It is written from the perspective of a glazier.",
    "It is told in the point of view of a glazier.",
    "The story is told in the first person by Ana Pane, a glazier.",   # American Psycho
    "It is told by Ana Pane, an ageing glazier.",
    "The story largely features a dystopia.",
    "Starring Ann Actor as Ana and Ben Actor as the protagonist, in a port.",
    "The protagonist of the series is Uhtred the glazier.",            # The Saxon Stories
])
def test_each_way_of_saying_what_happens_counts(sentence):
    assert describe.PLAIN.search(sentence)
    assert describe.is_premise(sentence)


@pytest.mark.parametrize("sentence", [
    "It is set in a port.",
    "They are set on a moon.",
    "It is largely set at sea.",                                       # The Departed
    "Set in a port, it is long.",
    "The novel, set in a port, is long.",                              # Ready Player One
    "The novel, set largely in Wales, is long.",
    "It draws on myth and set in an old land.",                        # God of War II
    "A battle takes place there.",
    "Two battles take place there.",
    "It is an alternate history depicting a race.",
    "It is a film focusing on a war.",                                 # Kingdom of Heaven
    "It is a film focused mainly on a war.",
    "It is a film centred on a mine.",                                 # Gangs of Wasseypur
    "It is a film centered around a mine.",
    "It is a saga revolving around a mine.",
    "The book describes a guild.",                                     # All Quiet on the Western Front
    "The novel describes a guild.",
    "Largely set in a glass state, the novel is long.",                # Brave New World
    "The story occurs near a border in 1980.",                         # No Country for Old Men (novel)
    "It is a historical murder mystery set in a glass town.",          # The Name of the Rose
    "It is set upon a high plateau.",
    "It is an epic set largely in a glass works.",
])
def test_a_setting_or_subject_given_in_passing_counts_when_nothing_is_said_of_the_making(sentence):
    assert describe.SETTING.search(sentence) and not describe.PLAIN.search(sentence)
    assert describe.is_premise(sentence)


@pytest.mark.parametrize("sentence", [
    "The town it is set in was filmed on a lot.",
    "Filming took place in Malta, where part of it is set.",           # Vikings
    "It was shot in Jordan, which stands in for the town it is set in.",
    "It was written while she lived in the port where it is set.",
    "A team developed it in the port where it is set.",
    "Set in a port, it spent years in development.",
    "Set in a town, it was published in three parts.",                 # The Lord of the Rings
    "Set in the Middle Ages, it was released in 2012.",                # Crusader Kings II
    "Set in 1936, it premiered in May.",
    "Set in 1936, it aired for two years.",
    "Its setting is a town inspired by the one where it takes place.",
    "The novel is set in a town introduced in an earlier tale.",       # The Left Hand of Darkness
    "Executive producers focused on the structure of a short life.",   # Spartacus
    "A producer is focused on the port it is set in.",
    "The river on which it takes place is not named at the time of writing.",  # Heart of Darkness
    "A later prologue was added, focusing on Ana.",                    # The Eye of the World
])
def test_a_passing_setting_does_not_count_in_a_sentence_about_the_making(sentence):
    assert describe.SETTING.search(sentence) and describe.MAKING.search(sentence)
    assert not describe.is_premise(sentence)


def test_a_word_that_only_ends_in_inspired_says_nothing_about_the_making():
    # shape: The Witcher
    assert describe.is_premise("Set on a medieval-inspired landmass, Glass explores a legend.")


@pytest.mark.parametrize("sentence", [
    # how it was received
    "One critic found that it follows a guild too slowly.",
    "In a review it was said that the film follows a guild.",
    "It drew acclaim for how it follows a guild.",
    "It was praised for the way it depicts grief.",
    "It won an award for the way it tells the story.",
    "Its awards include one for how it portrays a port.",
    "It was nominated for the way it follows its rival.",
    # what somebody meant by it, or says of it
    "Ann Maker wanted to show a man who follows no road.",             # The Godfather Part II
    "It was conceived to be an adaptation that follows the whole story.",  # Fullmetal Alchemist: Brotherhood
    "Ann Maker spoke up for it, saying it tells the story of a guild.",    # The Silence of the Lambs
    "She argued that it tells the story of one man.",                  # The Silence of the Lambs
    "Ann Maker describes it as a tale that follows a guild.",
    "Ann Maker describes the film as one that follows a guild.",
    "A design focus was a hero who follows no road.",                  # Civilization VI
    "A design goal was a hero who follows no road.",
    "Its designers chose a hero who follows no road.",                 # Civilization VI
    # another work, or a later part
    "A sequel, Glass Two, follows the glazier's son.",
    "The prequel follows the glazier's mother.",
    "An official follow-up follows a guild.",
    "A remake follows a guild.",
    "The reboot follows a guild.",
    "Its spin-off follows a guild.",                                   # Breaking Bad
    "Glass Two, a spinoff, follows a guild.",
    "It was adapted into a film that follows a glazier.",
    "It was adapted for a series that follows a glazier.",
    "It was followed by a film that follows a glazier.",
    "Other series by her follow the same road and are set at sea.",    # Assassin's Apprentice
    "It is set in the same world as an older tale.",
    "It is set in the same universe as an older film.",
    "It is set in a shared glass saga, sharing continuity with films.",  # Daredevil
    "The second season is set in a glass camp.",                       # The Terror
    "In later seasons, the series follows his sons.",                  # Vikings
    "The third book follows her brother.",
    "In the second game, players control a guild.",
    "The later film follows a guild.",
    "It was the start of a long series, set largely in Wales.",        # Master and Commander
    "It was the start of the franchise, set in a port.",
    "It was the start of a trilogy, set in a port.",
    # how it is built or played, or what it is about in the abstract
    "Thematically, it centres on grief.",                              # Nineteen Eighty-Four
    "The film centres on themes of grief.",                            # Nineteen Eighty-Four
    "The film focuses around the themes of loss.",
    "Gameplay takes place in a port.",
    "Play takes place from a first-person view.",
    "Play takes place from a third person view.",
    "Its combat takes place in real time.",
    "It focuses on combat.",
    "It focuses on close combat.",
    "Play takes place from a third-person perspective.",
    "Its combat system focuses on timing.",
    "It focuses largely on combo-based combat.",                       # God of War II
    "Combat focuses on chaining attacks together.",                    # Spider-Man (2018 video game)
    # it leans on a sentence that isn't shown
    "It instead revolves around how a glazier is caught.",             # Columbo
    "The series also focuses on the glazier's friends.",               # Narcos
    "It also follows a guild.",
    "The show instead follows a guild.",
])
def test_each_kind_of_sentence_that_is_never_the_premise(sentence):
    assert describe.PLAIN.search(sentence) or describe.SETTING.search(sentence), "it must otherwise count"
    assert not describe.is_premise(sentence)


@pytest.mark.parametrize("sentence", [
    "It follows a pilot holding critical data.",                       # FTL
    "It follows a critically wounded pilot.",
    "It follows a glazier who previews the future.",
    "It follows two combatants.",
    "It focuses on combatants.",
    "It follows a man who awarded himself a medal.",
    "It is thematically rich and follows a guild.",
    "It follows other glaziers.",
    "It follows a man on the remake of a film.",
    "It follows a man who returns for a later game.",
    "Atlas follows a glazier.",
    "A prequel to Glass, it follows a guild.",
    "Otherworldly beings follow him, and it follows too.",
    "Combatants flee, and it follows them.",
    "Set in a port, it looks like a screenshot.",
    "Set in a port, a man with a shotgun waits.",
    "Ann Actor stars as Ana Pane, an award-winning chef.",             # The Bear
    "It follows the team as they combat a villain.",                   # The Boys
    "A prequel to Glass, the story is set in 1899.",
    "A successor to Glass, it follows a glazier.",
    "A remake of Glass, the film follows a guild.",
    "It focuses on civilians rather than frontline combat.",           # This War of Mine
    "It is set in a proxy war, focusing on the actions of a combat android.",           # Nier: Automata
    "Set on an island, the novel depicts first-person narrator Ann and her neighbour.",  # The Great Gatsby
    "The story is told in the first-person by Ana Pane, a banker.",    # American Psycho
    "It follows a glazier who also paints.",                           # True Grit
    "It follows a guild and the people it also feeds.",
])
def test_a_premise_that_looks_like_something_else(sentence):
    assert describe.is_premise(sentence)


@pytest.mark.parametrize("sentence", [
    # part of a longer word, or not where the rule looks for it
    "It unfollows a guild.",
    "He tells officers nothing.",
    "The series begins asking questions.",
    "The series begins innocently.",
    "It is about another film.",
    "The film stars Ann Actor, who also has Pane, a dog.",
    "It has Ann Actor, a star, as broad as ever.",
    "It started with a man who left.",
    "Ann Actor plays a part in the whole affair.",
    "The house is settled.",
    "A boxed set was sold.",
    "Settlers reach a port.",
    "It is a film and settles debts in a port.",
    "It is an ode to sunset in a port.",
    "She mistakes place names.",
    "It takes places in myth seriously.",
    "In the filming process, much was lost.",
    "He hid a key in the book, then left.",
    "He keeps his brand set in gold.",
    "It is a relief set into a wall.",
    "The pane, set into a wall, shines.",
    "It follows an old format.",
    "It is set to return.", "It is set up as a quiz.", "It is set apart by its look.", "It tells him nothing.",
    "It is as follows.", "A follows-up was made.", "It is about 40 hours long.",
    "It follows a similar structure to an older book.",                # Hyperion
    "It follows the usual formula.",
    "It follows the format.",
    "It is the best known of seven novels in The Chronicles of Glass.",   # The Lion, the Witch and the Wardrobe
    "It features an ensemble cast including Ann Actor and Ben Actor.",    # Chernobyl
    "The novel examines modern issues of class.",                         # The White Tiger
    "The film stars Ann Actor, who also produced.",                       # The Last Samurai
    "It stars Ann Actor and Ben Actor, who previously worked together.",  # Master and Commander
    "It was led by a team of director Ann Maker, who made cartoons.",     # Cowboy Bebop
    "Ann Actor, who portrays series protagonist Ana, leads a large cast.",          # Squid Game
    "The cast includes Ann Actor as the voice of God, who narrates the series.",    # Good Omens (TV series)
    "A web of memories, it never pretends to tell a story.",                        # The Shadow Lines
    "Ann Actor stars as a new character.",                                          # Serenity
    "His inclusion of himself as the protagonist blurs fiction and fact.",          # The Things They Carried
    "It stars Ann Actor as the protagonist Ana Pane, with Ben Actor in support.",   # Scam 1992
])
def test_look_alikes_of_premise_words_do_not_count(sentence):
    assert not describe.is_premise(sentence)


@pytest.mark.parametrize("name", ["infobox book", "efn", "efn-lr", "refn", "sfn", "sfnp", "r", "rp", "citation needed", "who"])
def test_each_footnote_template_shows_nothing_inside_a_sentence(name):
    assert text("A drama{{" + name + "|x}}.") == "A drama."


@pytest.mark.parametrize("raw, shown", [
    ("Called {{lang-rus|Стекло|Steklo}} there.", "Called Стекло there."),                       # Crime and Punishment
    ("From {{lang|italic=no|fr|Verre}} itself.", "From Verre itself."),                         # named parameter first
    ("__NOTOC__\nGlass is old.", "Glass is old."),
    ("[[Image:A.png|thumb|A [[b|c]] d.]]Glass is old.", "Glass is old."),
    ("[[file:a.png]]Glass is old.", "Glass is old."),
    ("[[File:a.png|A caption.]]Glass is old.", "Glass is old."),                                    # one | only
    ("[[Image:a.png|A caption.]]Glass is old.", "Glass is old."),
    ("Glass (a {{lang|ja|x}}] b) is old.", "Glass is old."),                                        # a stray ]
    ("Glass<ref name=\"a\" /> is old.<ref>Cite.</ref> Yes.", "Glass is old. Yes."),
    ("Glass is old{{efn|x}} , they say {{efn|y}}.", "Glass is old, they say."),
    ("Glass (born 1999; {{efn|x}}; died 2000) is old.", "Glass (born 1999; died 2000) is old."),
    ("Glass ({{efn|x}}) (a (b] c) is old.", "Glass (a (b] c) is old."),
    ("Glass a) b] ({{lang|ja|x}}) is old.", "Glass a) b] is old."),                       # closers that open nothing
    ("Glass (a [b]) [{{lang|ja|x}}] is old.", "Glass (a [b]) is old."),
    ("Glass<!--a--> stays<!--b--> here.", "Glass stays here."),
    ("Glass<ref>a</ref> stays<ref>b</ref> here.", "Glass stays here."),
    ("<blockquote>A.</blockquote>Kept.<blockquote>B.</blockquote>", "Kept."),
    ("[http://a.org one] [//b.org two] [https://c.org three][http://d.org]!", "one two three!"),
    ("A<br>b<br/>c<br />d.", "A b c d."),
])
def test_markup_that_appears_less_often_is_handled_too(raw, shown):
    assert text(raw) == shown


@pytest.mark.parametrize("raw", ["It is {{lang|x}} there.", "It is {{nowrap}} there.", "It is {{IPA|x}} there.",
                                 "It is {{lang-zh|t=臥}} there.", "It is {{literal translation|x}} there."])
def test_a_template_without_the_words_to_show_is_marked_not_guessed(raw):
    [p] = describe.paragraphs(raw)
    assert "template" in describe.flaw(p)


@pytest.mark.parametrize("paragraph, expected", [
    ("He got an A! He left.", ["He got an A!", "He left."]),
    ("He got an A! Nobody left.", ["He got an A!", "Nobody left."]),
    ("It is Part I. It ends.", ["It is Part I.", "It ends."]),
    ("It is Plan B. In May it ended.", ["It is Plan B.", "In May it ended."]),
    ("It is [told in 1999. Later] in glass.", ["It is [told in 1999. Later] in glass."]),
])
def test_initials_and_square_brackets_at_a_sentence_end(paragraph, expected):
    assert describe.sentences(paragraph) == expected


@pytest.mark.parametrize("opener", ["The", "It", "Its", "In", "He", "She", "They", "This", "Set"])
def test_each_word_that_opens_a_sentence_after_an_initial(opener):
    paragraph = f"It is about World War I. {opener} end came."
    assert describe.sentences(paragraph) == ["It is about World War I.", f"{opener} end came."]


@pytest.mark.parametrize("sentence", ["It ends .", "It is by ,", "It left ]] behind.", "It left [[ behind."])
def test_a_hole_or_stray_link_at_the_edge_is_refused(sentence):
    assert describe.flaw(sentence)


# ---- one title ----
INTRO = ("{{Infobox book|name=Glass}}\n'''''The Glass Orchard''''' ({{langx|fr|Le Verger de verre}}) is a 1987 novel by "
         "[[A. B. Writer]].<ref>c</ref> It won the Example Prize. The story follows J. R. Keeper, who guards an orchard."
         " It is set in Wales.\n\n== Plot ==\nBody.")
EXPECTED = ("The Glass Orchard is a 1987 novel by A. B. Writer. The story follows J. R. Keeper, who guards an orchard.")


def test_the_first_sentence_and_the_first_later_premise_sentence():
    assert describe.describe(INTRO) == (EXPECTED, True)


def test_without_a_premise_sentence_the_first_stands_alone():
    assert describe.describe("'''Glass''' is a film. It won a prize.") == ("Glass is a film.", False)


def test_a_premise_in_the_first_sentence_is_not_shown_twice():
    raw = "'''Glass''' is a film that follows a glazier. It won a prize."
    assert describe.describe(raw) == ("Glass is a film that follows a glazier.", False)


def test_a_premise_may_come_from_a_later_paragraph():
    raw = "'''Glass''' is a film. It won a prize.\n\nIts story follows a glazier."
    assert describe.describe(raw) == ("Glass is a film. Its story follows a glazier.", True)


def test_a_premise_is_taken_however_far_down_the_introduction_it_is():
    # shape: Good Omens (TV series), where it is the eighth sentence
    raw = ("'''Glass''' is a series. It is by A. Writer. It has six parts. It began in May. It moved to June. It cost a lot."
           "\n\nIt has a cast.\n\nIts story follows a glazier.")
    assert describe.describe(raw) == ("Glass is a series. Its story follows a glazier.", True)


# ---- a paragraph that turns to another work ----
@pytest.mark.parametrize("turn", [
    "A sequel series, Pane, began in May.",                            # Castlevania
    "A prequel series, Pane, began in May.",                           # Dexter
    "A spin-off series, Pane, began in May.",                          # Penny Dreadful
    "A further spinoff, Pane, began in May.",
    "A follow-up series, Pane, began in May.",                         # The Haunting of Hill House
    "A remake was released in May.",                                   # RoboCop
    "A reboot was released in May.",
    "A 2014 remake was released in May.",                             # RoboCop, with its year
    "A film adaptation was released in May.",                          # Norwegian Wood
    "An animated adaptation was released in May.",
    "A ten-part live action television adaptation began in May.",      # Station Eleven, two words longer
    "A studio's own remake was released in May.",
    "A studio’s own remake was released in May.",
    "A sequel to Pane, Pane Two, the second in a row, came out in May.",
])
def test_no_premise_is_taken_after_a_sentence_that_turns_to_another_work(turn):
    # "It follows …" would now be about that work
    raw = f"'''Glass''' is a series. It ran for years.\n\n{turn} It follows a glazier."
    assert describe.describe(raw) == ("Glass is a series.", False)


def test_the_sentence_that_turns_to_another_work_is_not_the_premise_either():
    raw = "'''Glass''' is a novel. A film adaptation, which follows a glazier, was released in May."
    assert describe.describe(raw) == ("Glass is a novel.", False)


def test_a_premise_before_the_turn_or_in_another_paragraph_still_counts():
    before = "'''Glass''' is a series. It follows a glazier. A sequel, Pane, began in May."
    assert describe.describe(before) == ("Glass is a series. It follows a glazier.", True)
    after = "'''Glass''' is a series. A sequel, Pane, began in May. It follows a guild.\n\nIts story follows a glazier."
    assert describe.describe(after) == ("Glass is a series. Its story follows a glazier.", True)


@pytest.mark.parametrize("about_itself", [
    "A loose adaptation of an older comic, the film was released in May.",     # Oldboy
    "A sequel to Pane, it was released in May.",                               # Blade Runner 2049
    "An adaptation from an old poem, it was released in May.",                 # The Green Knight
    "The game is a prequel to Pane.",                                          # Deus Ex: Human Revolution
    "A man who runs a small remake shop is its hero.",
])
def test_a_sentence_about_the_work_itself_does_not_end_the_search(about_itself):
    raw = f"'''Glass''' is a film. {about_itself} It follows a glazier."
    assert describe.describe(raw) == ("Glass is a film. It follows a glazier.", True)


def test_the_first_sentence_is_about_the_work_itself_whatever_it_opens_with():
    raw = "'''A Glass Remake''' is a film. It follows a glazier."
    assert describe.describe(raw) == ("A Glass Remake is a film. It follows a glazier.", True)


def test_the_next_premise_stands_in_for_one_that_leans_on_a_sentence_not_shown():
    raw = "'''Glass''' is a series. The series also focuses on his friends. It follows a glazier."
    assert describe.describe(raw) == ("Glass is a series. It follows a glazier.", True)


def test_a_premise_sentence_with_unknown_words_is_passed_over_not_patched():
    raw = "'''Glass''' is a film. It follows a {{convert|5|km}} pane. It is set on Mars."
    assert describe.describe(raw) == ("Glass is a film. It is set on Mars.", True)


@pytest.mark.parametrize("raw", [
    "",
    "{{Infobox book|name=Glass}}\n== Plot ==\nA body sentence.",
    "'''Glass''' is a {{convert|5|km}} long film. The story follows a glazier.",
    "'''Glass''' is a film (with no end. The story follows a glazier.",
])
def test_a_title_without_a_usable_first_sentence_raises_rather_than_using_a_later_one(raw):
    with pytest.raises(ValueError, match="first sentence"):
        describe.describe(raw)


def test_the_problem_names_the_sentence_at_fault():
    with pytest.raises(ValueError, match="long film"):
        describe.describe("'''Glass''' is a {{convert|5|km}} long film. It follows a glazier.")


# ---- the whole catalogue ----
def page(title, content):
    return {"title": title, "revisions": [{"slots": {"main": {"content": content}}}]}


def a_project(tmp_path, rows, pages, redirects=()):
    """A catalogue and a cache of downloaded pages, laid out as catalogue.py leaves them."""
    data = tmp_path / "data"
    (data / "cache").mkdir(parents=True)
    (data / "catalogue.json").write_text(json.dumps(rows))
    reply = {"query": {"pages": pages, "redirects": [{"from": a, "to": b} for a, b in redirects]}}
    (data / "cache" / "a.json").write_text(json.dumps(reply))
    return data


ROWS = [{"id": "tv:Steins;Glass", "page": "Steins;Glass"},
        {"id": "book:Glass", "page": "Glass (novel)"},
        {"id": "movie:Glass", "page": "Old Glass"}]
PAGES = [page("Glass (novel)", "'''Glass''' is a novel. It follows a glazier."),
         page("Steins;Glass", "'''ガラス''' is an anime."),
         page("Glass (film)", "'''Glass''' is a film.")]
MOVED = [("Old Glass", "Glass (film)")]
WANTED = {"tv:Steins;Glass": "ガラス is an anime.", "book:Glass": "Glass is a novel. It follows a glazier.",
          "movie:Glass": "Glass is a film."}


@pytest.fixture
def project(tmp_path, monkeypatch):
    def make(rows=ROWS, pages=PAGES, redirects=MOVED):
        data = a_project(tmp_path, rows, pages, redirects)
        monkeypatch.setattr(catalogue, "DATA", data)
        monkeypatch.setattr(catalogue, "CACHE", data / "cache")
        monkeypatch.setattr(catalogue, "call", lambda *a, **k: pytest.fail("a download was attempted"))
        return data
    return make


def test_every_title_is_described_in_catalogue_order_through_its_page_name(project, capsys):
    data = project()
    assert describe.main() == []
    written = (data / "descriptions.json").read_text()
    assert list(json.loads(written).items()) == list(WANTED.items())
    assert written.startswith('{\n "tv:Steins;Glass": ') and written.endswith('"\n}\n')   # one title to a line
    assert "ガラス" in written
    assert "titles 3 | with a premise sentence 1 | first sentence only 2 | problems 0" in capsys.readouterr().out
    assert sorted(f.name for f in data.iterdir()) == ["cache", "catalogue.json", "descriptions.json"]


@pytest.mark.parametrize("rows, pages, why", [
    ([{"id": "tv:Gone", "page": "Gone"}], [], "no downloaded page"),
    ([{"id": "tv:Gone", "page": "Gone"}], [{"title": "Gone", "missing": True}], "no downloaded page"),
    ([{"id": "tv:Gone", "page": "Gone"}], [page("Gone", "")], "no downloaded page"),
    ([{"id": "tv:Gone", "page": "Gone"}], [page("Gone", "A list of works:")], "first sentence"),
])
def test_a_problem_is_named_and_the_old_file_stays(project, capsys, rows, pages, why):
    # after a title with a premise sentence, so that a count carried over from it would show
    data = project(rows=ROWS[:2] + rows + ROWS[2:], pages=PAGES + pages)
    (data / "descriptions.json").write_text("old")
    problems = describe.main()
    assert [p[0] for p in problems] == ["tv:Gone"] and why in problems[0][1] and "Gone" in problems[0][1]
    assert (data / "descriptions.json").read_text() == "old"
    out = capsys.readouterr().out
    assert "titles 4 | with a premise sentence 1 | first sentence only 2 | problems 1" in out
    assert "tv:Gone" in out and "not written" in out
    assert not (data / "descriptions.json.new").exists()


def test_every_problem_is_listed_and_the_refusal_to_write_is_said_once(project, capsys):
    project(rows=[{"id": "tv:Gone", "page": "Gone"}, {"id": "tv:Lost", "page": "Lost"}], pages=[])
    assert len(describe.main()) == 2
    out = capsys.readouterr().out
    assert "tv:Gone" in out and "tv:Lost" in out and out.count("not written") == 1


def test_a_failed_swap_leaves_the_old_file_and_nothing_beside_it(project, monkeypatch):
    data = project()
    (data / "descriptions.json").write_text("old")

    def broken(a, b):
        raise OSError("disk full")
    monkeypatch.setattr(describe.os, "replace", broken)
    with pytest.raises(OSError, match="disk full"):
        describe.main()
    assert (data / "descriptions.json").read_text() == "old"
    assert not (data / "descriptions.json.new").exists()


@pytest.mark.parametrize("content, code", [("'''Glass''' is a film.", 0), ("A list:", 1)])
def test_the_script_exits_non_zero_only_on_a_problem(tmp_path, content, code):
    a_project(tmp_path, [{"id": "movie:Glass", "page": "Glass"}], [page("Glass", content)])
    (tmp_path / "src").mkdir()
    for name in ("catalogue.py", "describe.py"):
        shutil.copy(ROOT / "src" / name, tmp_path / "src" / name)
    run = subprocess.run([sys.executable, str(tmp_path / "src" / "describe.py")], capture_output=True, text=True, timeout=60)
    assert run.returncode == code, run.stdout + run.stderr
    assert (tmp_path / "data" / "descriptions.json").exists() == (code == 0)


# ---- the committed file ----
def test_the_committed_descriptions_cover_exactly_the_catalogue_in_order():
    ids = [r["id"] for r in json.loads((ROOT / "data" / "catalogue.json").read_text())]
    told = json.loads((ROOT / "data" / "descriptions.json").read_text())
    assert list(told) == ids
    assert all(describe.flaw(t) is None for t in told.values())
