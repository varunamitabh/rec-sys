"""A short description of every title, in Wikipedia's own words: the first sentence of its introduction and, if there
is one, the first later sentence about the premise. One rule for every title, judged by the text alone, because it is
shown under picks on a blind rating page.

Reads only what catalogue.py downloaded. Output: data/descriptions.json, written only when every title gets one;
otherwise the script exits non-zero and the old file stays.
"""
import html, itertools, json, os, re, sys

import catalogue

# Stand-ins left in the text while it is taken apart. None can occur in wikitext.
UNKNOWN = "\x00"     # words would show here and can't be rendered faithfully: the sentence is never used
FOREIGN = "\x02"     # opens a foreign name or pronunciation: a bracket holding one is dropped whole
END = "\x03"
APOSTROPHE = "\x04"  # from a template; a real one now would be read as italic markup next to ''title''
GONE = "\x05"        # something with no words was here, so the space and punctuation around it may need closing up

# Templates that show no words. Only those that stand inside a paragraph, footnotes and the like, need naming: a box
# or hatnote on a line of its own goes with its line. Any other template counts as words that are missing.
SILENT = re.compile(r"infobox.*|efn.*|refn|sfnp?|rp?|citation needed|who")
TEXT = {"nbsp": " ", "snd": " – ", "mdash": "—", "em dash": "—", "hsp": "", "px2": "", "two pixel space": "",
        "'": APOSTROPHE, "'s": APOSTROPHE + "s", "--)": ")"}
SHOWS = ("nowrap", "ill", "rms")  # the first parameter is what a reader sees
# Foreign names and pronunciations -> the parameter a reader sees, or None where it comes with labels or symbols.
FOREIGN_SHOWS = {"nihongo": 0, "nihongo foot": 0, "lang": 1, "langx": 1, "translit": -1, "transliteration": -1,
                 "xlit": -1, **dict.fromkeys(["ipa", "respell", "korean", "korean/auto", "ko", "zh", "translation",
                                              "literal translation", "lit"])}

ABBREVIATION = re.compile(r"(?<![\w'’])[^\W\d_]$"  # an initial, and the last letter of "e.g", "U.S" or "c"
                          r"|\b(Mr|Mrs|Ms|Dr|Prof|St|Mt|Jr|Sr|vs|Vol|No|Bros|Lt|Col|Capt|Sgt|Gen)$")
# …unless what follows plainly opens a new sentence: "World War I. The film", "Glass Bros. It".
OPENER = re.compile(r"(The|It|Its|In|He|She|They|This|Set) ")
INITIAL_OR_SUFFIX = re.compile(r"([A-Z]|Bros|Jr)$")
STOP = re.compile(r"[.!?][\"'”’)\]]*(?=\s)")  # the end of the paragraph needs no finding

# A premise sentence says what happens, where or to whom. A PLAIN one says so in so many words, about the work or a
# part someone plays in it, and stands even if the sentence also says who made the work or when it came out...
PLAIN = re.compile(
    r"\b(?:(?<!\bas )follows(?!-| (a|an|the) ([\w-]+ )?(structure|format|formula))"
    r"|depicts|(?<!who )portrays|(?-i:chronicles)|recounts|dramati[sz]es|traces (the|two)"
    r"|narrates (how|the (\w+ )?(life|rise|events|story of))"
    r"|tells? (the (\w+ )?(story|stories|tale|history)|of\b|(two|three|four|five) (\w+ )?(stories|tales))"
    r"|(revolves|focuses|cent(er|re)s) (\w+ly )?(on|around)"
    r"|(it|film|series|show|novel|book|story|plot) (\w+ly )?"
    r"(concerns|details|presents|pivots|(examines|covers) the (\w+ )?(life|lives))"
    r"|(it|film|series|show|novel|book|story|game) (\w+ly )?"
    r"(opens with|begins (in|with|when|about|after|as|\w+ years)\b)"
    r"|(plot|story) (\w+ly )?features|premise is|protagonist of the \w+ is"
    r"|is (about (a|an|the|two|three)"
    r"|(a|an) ([\w'’-]+ ){0,3}(story|tale|comedy|drama|account) (about|of (a|an|the|two|three)))\b"
    r"|(told|written) (in|from) the (perspective|point of view) of|told [^,.;]*by [^,;]+, (a|an) "
    # an actor's part: "stars X as Y, a …", "plays Z, who …", but not "who also produced"
    r"|(stars|features|led by)[^;]*\bas [^,;]+, (a|an) "
    r"|(stars?|starring|plays)\b[^;]*(who|whose)\b(?! (also|previously))"
    r"|(stars|starring|features)[^;]*as the (main )?protagonist,"
    r"|players? (controls?|assumes?|plays? as|takes? (on the role|the role|control)|(is|are) tasked)"
    r"|^in the (game|film|book|novel)\b[^,]*,)", re.I)
# ...the other kind gives a setting or a subject in passing, and doesn't count in a sentence that is about the making.
SETTING = re.compile(
    r"\b(?:(is|are) (\w+ly )?set\b(?! (to|up|apart)\b)|^(\w+ly )?set\b|story occurs|takes? place\b|depicting"
    r"|is (a|an) [^,.]*\bset (\w+ly )?in\b|(focusing|focused|cent(ere|re)d|revolving) (\w+ly )?(on|around)"
    r"|(book|novel) describes)|(\band|,) set (\w+ly )?in\b", re.I)
MAKING = re.compile(
    r"\b(?:filmed|filming|shot|producers?|written|writing|prologue|developed|development|published|released|premiered"
    r"|aired|(?<!-)inspired|introduced)\b", re.I)
# Kinds of sentence that are never the premise, whatever else they say.
NOT_PREMISE = re.compile(
    # how it was received
    r"\b(?:critic(?!al)|review|acclaim|prais|awards?\b(?!-)|nominat"
    # what somebody meant by it, or says of it
    r"|wanted to|conceived|saying|argued|describ\w+ (it|the \w+) as|design (focus|goal)|designers"
    # another work, or a later part of this one; "A prequel to X, the story is set" is about this one
    r"|^(a|an|the) ([\w'’-]+ ){0,4}(sequel|prequel|follow-up|remake|reboot)(?! (to|of) [^,]+, (the|it))"
    r"|spin-?off|adapted (into|for)|followed by|^other\b|same (world|universe)|continuity"
    r"|^(in )?(the )?(second|third|later) (season|book|game|film)|start of [^,.]*(series|franchise|trilogy)"
    # how it is built or played, or what it is about in the abstract
    r"|^thematically|(on|around) (the )?themes of|gameplay|(first|third)[- ]person (view|perspective)|^combat\b"
    r"|combat (system|takes)|focus\w* (\w+ly )?on ([\w-]+ )?combat\b"
    # it leans on a sentence that isn't shown
    r"|^(it|the \w+) (also|instead))", re.I)
# A sentence that opens like this turns to another work, so what follows it in the paragraph may be about that one.
# "A loose adaptation of X, the film follows" and "A prequel to X, it" are about this one.
OTHER_WORK = re.compile(r"^an? ([\w'’-]+ ){0,4}(sequel|prequel|spin-?off|follow-up|remake|reboot|adaptation)"
                        r"(?! (to|of|from) [^,]+, (the|it))", re.I)


def render(template):
    """The words a reader sees in place of {{…}}, or a stand-in for them."""
    name, *params = re.split(r"\|(?![^\[\]]*\]\])", template[1])  # not at the | inside a [[link|label]]
    name = name.strip().lower()
    params = [p.strip() for p in params if not re.match(r"\s*[\w -]+=", p)]

    def shown(n):
        return params[n] if n is not None and -len(params) <= n < len(params) and params[n] else UNKNOWN

    if SILENT.fullmatch(name):
        return GONE
    if name in TEXT:
        return TEXT[name]
    if name in SHOWS:
        first = shown(0)
        return f"RMS {first}" if name == "rms" else first
    if name in FOREIGN_SHOWS or name.startswith(("ipac-", "lang-")):
        which = FOREIGN_SHOWS.get(name, 0 if name.startswith("lang-") else None)
        return FOREIGN + shown(which) + END
    return UNKNOWN


def until_stable(pattern, repl, x):
    """For markup that nests: replace the innermost, then what it sat in."""
    while True:
        x, n = re.subn(pattern, repl, x)
        if not n:
            return x


def brackets(x):
    """Drop each bracket holding a foreign name or pronunciation, and tidy one that lost a footnote or the like."""
    pairs, opened = [], []
    for m in re.finditer(r"[()\[\]]", x):
        if m[0] in "([":
            opened.append(m.start())
        elif opened and x[opened[-1]] + m[0] in ("()", "[]"):
            pairs.append((opened.pop(), m.start()))
    out, done = "", 0
    for i, j in sorted(pairs):
        if i < done:  # inside a bracket already dealt with
            continue
        inside = x[i + 1:j]
        if FOREIGN in inside:
            inside = ""
        elif GONE in inside:
            inside = re.sub(rf"([;,])(?:[\s{GONE}]*[;,])+", r"\1", brackets(inside))
            inside = re.sub(rf"^[\s,;:{GONE}]+|[\s,;:{GONE}]+$", "", inside)
        out += x[done:i] + f"{x[i]}{inside}{x[j]}" if inside else x[done:i].rstrip(" \t")
        done = j + 1
    return out + x[done:]


def unbroken(lines):
    """A block of source lines as one, without the lines that hold no words: boxes, hatnotes and the like. Where a
    sentence runs on through such a line it stays, because what stood there may be words that are now missing."""
    kept = []
    for i, line in enumerate(lines):
        before = re.sub(rf"[{GONE}\s]+$", "", " ".join(kept))
        after = next((later.lstrip() for later in lines[i + 1:] if re.search(r"\w", later)), "")
        if re.search(r"\w", line) or before and not re.search(r"[.!?][\"'”’)\]]*$", before) or after[:1].islower():
            kept.append(line)
    return " ".join(kept)


def paragraphs(raw):
    """The introduction, everything before the first heading, as the paragraphs a reader sees."""
    x = re.sub(r"(?s)<!--.*?-->", "", raw)
    if heading := catalogue.HEADING.search(x):
        x = x[:heading.start()]
    x = re.sub(r"(?s)<ref[^<>]*/>|<ref.*?</ref>", GONE, x)
    x = re.sub(r"(?s)<blockquote.*?</blockquote>", "\n\n", x)
    x = until_stable(r"\{\{([^{}]*)\}\}", render, x)
    x = until_stable(r"(?s)\{\|(?:(?!\{\|).)*?\|\}", "\n\n", x)
    # links before files, whose captions hold links of their own
    x = until_stable(r"\[\[(?!(?i:file|image):)(?:[^\[\]|]*\|)?([^\[\]|]*)\]\]", r"\1", x)
    x = re.sub(r"\[(?:https?:)?//[^\s\]]*[ \t]*([^\[\]]*)\]", r"\1", x)
    x = re.sub(r"(?i)\[\[(?:file|image):[^\[\]]*\]\]", GONE, x)
    x = re.sub(r"'{2,}|__[A-Z]+__", "", x)  # before the tags: <nowiki/> keeps ''title''<nowiki/>'s apart
    x = re.sub(r"<br\s*/?>", " ", x)
    x = html.unescape(re.sub(r"</?[a-zA-Z][^<>]*>", "", x))
    x = re.sub("[\u200a\u200b]", "", x)
    x = re.sub(r"(?m)^[*#:;].*", "", x)  # list items and indented notes aren't prose, and end the paragraph
    out = []
    for block in re.split(r"\n\s*\n", x):
        p = brackets(unbroken(block.split("\n")))
        p = re.sub(rf"[ \t]*{GONE}[{GONE} \t]*(?=[,;:.])", "", p)
        p = re.sub(rf"[{GONE}{FOREIGN}{END}]", "", p).replace(APOSTROPHE, "'")
        if p := " ".join(p.split()):
            out.append(p)
    return out


def sentences(paragraph):
    out, start = [], 0
    for m in STOP.finditer(paragraph):
        rest = paragraph[m.end():].lstrip()  # not empty: a paragraph has no space at its end
        if not (rest[0] in "\"“‘" or rest[0].isalnum() and not rest[0].islower()):
            continue  # "(" doesn't start a sentence, and follows a title such as "Oh! (also known as …)"
        head = paragraph[start:m.end()]
        if (head.count("(") > head.count(")") or head.count("[") > head.count("]")
                or head.count('"') % 2 or head.count("“") > head.count("”")
                or m[0][0] == "." and ABBREVIATION.search(paragraph[:m.start()])
                and not (OPENER.match(rest) and INITIAL_OR_SUFFIX.search(paragraph[:m.start()]))):
            continue
        out.append(head.strip())
        start = m.end()
    if last := paragraph[start:].strip():
        out.append(last)
    return out


def flaw(sentence):
    """Why this can't be shown to a person, or None."""
    if UNKNOWN in sentence:
        return "a template whose words are not known"
    if not re.search(r"[.!?][\"'”’)\]]*$", sentence):
        return "no sentence end"
    opened = []
    for c in re.findall(r"[()\[\]]", sentence):
        if c in "([":
            opened.append(c)
        elif not opened or opened.pop() + c not in ("()", "[]"):
            return "an unbalanced bracket"
    if opened:
        return "an unbalanced bracket"
    if sentence.count('"') % 2 or sentence.count("“") != sentence.count("”"):
        return "an unbalanced quote"
    # (a lone ]] is already an unbalanced bracket)
    if re.search(r"\{\{|\}\}|\[\[|<|''|\||&#?\w+;|==", sentence):
        return "leftover markup"
    if re.search(r"\s[,;:.](\s|$)|\(\s*[),;:]|[,;:]\s*\)", sentence):
        return "a hole where words are missing"


def is_premise(sentence):
    if NOT_PREMISE.search(sentence):
        return False
    return bool(PLAIN.search(sentence) or SETTING.search(sentence) and not MAKING.search(sentence))


def describe(raw):
    """(the description, whether it has a premise sentence). ValueError without a usable first sentence: a later
    one in its place would not say what the title is."""
    told = [sentences(p) for p in paragraphs(raw)]
    if not told:
        raise ValueError("no first sentence")
    first = told[0][0]
    if why := flaw(first):
        raise ValueError(f"first sentence has {why}: {first!r}")
    later = (s for n, p in enumerate(told)
             for s in itertools.takewhile(lambda s: not OTHER_WORK.search(s), p if n else p[1:]))
    premise = next((s for s in later if is_premise(s) and not flaw(s)), None)
    return (f"{first} {premise}" if premise else first), premise is not None


def build(rows, names, pages):
    """(id -> description in catalogue order, how many have a premise sentence, problems)."""
    out, with_premise, problems = {}, 0, []
    for r in rows:
        found = pages.get(catalogue.resolve(r["page"], names), {})
        raw = found.get("revisions", [{}])[0].get("slots", {}).get("main", {}).get("content", "")
        if not raw:
            problems.append((r["id"], f"no downloaded page -> {r['page']}"))
            continue
        try:
            out[r["id"]], premise = describe(raw)
        except ValueError as e:
            problems.append((r["id"], f"{e} -> {r['page']}"))
            continue
        with_premise += premise
    return out, with_premise, problems


def save(descriptions):
    """Written beside the old file and then swapped in, as catalogue.save() does."""
    out = catalogue.DATA / "descriptions.json"
    new = out.with_name(out.name + ".new")
    try:
        new.write_text(json.dumps(descriptions, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        os.replace(new, out)
    finally:
        new.unlink(missing_ok=True)


def main():
    rows = json.loads((catalogue.DATA / "catalogue.json").read_text(encoding="utf-8"))
    names, pages = catalogue.cached()[:2]
    out, with_premise, problems = build(rows, names, pages)
    if not problems:
        save(out)
    print(f"titles {len(rows)} | with a premise sentence {with_premise} | first sentence only "
          f"{len(out) - with_premise} | problems {len(problems)}")
    for p in problems:
        print("  ", p)
    if problems:
        print("descriptions.json was not written")
    return problems


if __name__ == "__main__":
    sys.exit(1 if main() else 0)
