"""Verify every title against Wikipedia + Wikidata and store text, facts, the names of shared people and popularity.

Batched (50 titles per request) so it is quick and polite. Output: data/catalogue.json, written only when every
title passes; otherwise the script exits non-zero and the old file stays.
"""
import hashlib, json, os, re, sys, time, urllib.error, urllib.parse, urllib.request
from pathlib import Path

DATA = Path(__file__).resolve().parent.parent / "data"
MEDIA = ["tv", "movie", "book", "game"]
UA = {"User-Agent": "cross-media-recommender-research/0.1"}
FACTS = {"P136": "genre", "P144": "based_on", "P8345": "franchise", "P1434": "universe",
         "P941": "inspired_by", "P179": "series", "P50": "creator", "P57": "creator", "P178": "creator", "P170": "creator",
         "P58": "writer"}
CAST_LISTED = 10  # performers per title, P161 then P725 (D-15): whole casts, with their guests, link almost everything
# One of a page's Wikidata "instance of" labels must match this for its medium...
KIND = {"tv": r"\btelevision (series|program)|\bminiseries\b|\b(web|limited-run|anime|animated|star trek) series\b",
        "movie": r"\b(film|movie)\b",
        "book": r"\b(novel|novella|book|literary work|written work|poem|poetry|manga|comics?|play|epic|short story)\b",
        "game": r"\bvideo game$|\bexpansion pack\b"}  # at the end: not a video game developer, genre or console
# ...and none may match this: it says the page is a series, franchise, character or TV episode rather than one
# whole work, or, for a book, something on a screen. data/type_exceptions.json lists the titles for which that is right.
MANY = r"franchise|character|universe|trilogy|duology|tetralogy|pentalogy"
REFUSE = {"tv": MANY + r"|\bepisode\b|(film|video game|book|novel|manga|comics?|literary) series",
          "movie": MANY + r"|series",
          "book": MANY + r"|series|television|\bfilm\b|\banime\b",
          "game": MANY + r"|series"}
HEADING = re.compile(r"(?m)^(={2,6})[ \t]*(.*?)[ \t]*\1[ \t]*$")
# These words, or a heading that is nothing but an overview ("Overview and gameplay" is something else). Not
# "stories": such headings list other works.
STORY = re.compile(r"\b(plots?|synops[ie]s|premise|story|storylines?|settings?|themes?|summary|summaries)\b"
                   r"|^(series )?overview$", re.I)
# A signature tune or a ride isn't a theme of the work.
TUNE_OR_PARK = re.compile(r"\btheme[ -](song|music|tune|park)s?\b", re.I)
# A story word under one of these is about the making, the reception or another work. Taken from the headings that
# sit above story words in the cached pages.
ELSEWHERE = re.compile(r"\b(production|development|creation|release|marketing|reception|controvers(y|ies)|music|cast"
                       r"|media|adaptations?|spin-?offs?|continuation|comparison|downloadable content)\b", re.I)
# Inside a story section these are left out, with everything under them.
NOT_STORY = re.compile(r"\bcast(ing)?\b|^characters\b|\bcharacters$|\bcharacter list\b|\bhistory\b|\breception\b"
                       r"|^episodes$|\bepisode list\b|\blist of episodes\b", re.I)


CACHE = DATA / "cache"


def call(host, **p):
    """One request at a time, honouring Retry-After; responses are cached on disk."""
    # maxlag = back off when servers lag. Wikidata also counts its separate query service, so allow more there.
    p.update(format="json", formatversion=2, maxlag=60 if "wikidata" in host else 5)
    body = urllib.parse.urlencode(p).encode()
    f = CACHE / (hashlib.sha1(host.encode() + body).hexdigest() + ".json")
    if f.exists():
        return json.loads(f.read_text())
    req = urllib.request.Request(f"https://{host}/w/api.php", data=body, headers=UA)
    err = None
    for _ in range(4):
        wait = 5
        try:
            d = json.load(urllib.request.urlopen(req, timeout=25))
            if "error" not in d:
                CACHE.mkdir(exist_ok=True)
                f.write_text(json.dumps(d))
                time.sleep(0.5)
                return d
            err = d["error"].get("info")
        except urllib.error.HTTPError as e:
            err, wait = e, int(e.headers.get("Retry-After") or 5)
        except OSError as e:
            err = e
        print("  waiting", wait, "s:", err, file=sys.stderr, flush=True)
        time.sleep(wait + 1)
    raise RuntimeError(f"{host}: {err}")


def chunks(xs, n):
    return [xs[i:i + n] for i in range(0, len(xs), n)]


def plain(x):
    x = re.sub(r"(?s)<ref[^<>]*/>|<ref.*?</ref>|<!--.*?-->", " ", x)  # a "/" in a ref's name is common
    for _ in range(6):
        x = re.sub(r"\{\{[^{}]*\}\}", " ", x)
    x = re.sub(r"(?s)\{\|.*?\|\}", " ", x)
    x = re.sub(r"\[\[(?:File|Image|Category):[^\]]*\]\]", " ", x)
    x = re.sub(r"\[\[(?:[^|\]]*\|)?([^\]]*)\]\]", r"\1", x)
    return re.sub(r"'{2,}|<[^>]+>", "", x)


def story(x):
    """The sections whose heading, at any level, says they are about the story, with their subsections but not the
    cast, character, history, reception or episode lists among them, and none that sits under a section about
    something else. Too little of that, and the start stands in."""
    heads = list(HEADING.finditer(x))
    keep, above = [], []  # above: (level, state) of enclosing sections: True in the story, False left out of it
    for h, after in zip(heads, [*heads[1:], None], strict=False):
        level, name = len(h[1]), h[2]
        while above and above[-1][0] >= level:
            above.pop()
        state = above[-1][1] if above else None
        if state is not False:
            if TUNE_OR_PARK.search(name):
                state = False
            elif STORY.search(name):  # before ELSEWHERE, so that "Premise and production" still counts
                state = True
            elif NOT_STORY.search(name) if state else ELSEWHERE.search(name):  # a plot's own "Release" stays
                state = False
        above.append((level, state))
        if state:
            keep.append(x[h.start():after.start() if after else len(x)].rstrip())
    s = "\n".join(keep)
    return s if len(s) >= 300 else x[:3000]


def load_profiles():
    vocab = json.loads((DATA / "vocabulary.json").read_text())
    rows, problems = [], []
    for m in MEDIA:
        for line in (DATA / f"{m}.txt").read_text().splitlines():
            parts = line.split("|")
            if len(parts) != 6:
                problems.append((line, "wrong field count")); continue
            prof = dict(zip(["themes", "tones", "worlds", "shapes"], [p.split(",") for p in parts[1:5]], strict=True))
            for k, vs in prof.items():
                problems += [(parts[0], f"unknown {k}: {v}") for v in vs if v not in vocab[k]]
            rows.append(dict(id=f"{m}:{parts[0]}", medium=m, wiki=parts[0], profile={**prof, "scale": int(parts[5])}))
    return rows, problems


def cached():
    """Everything already downloaded: page name map, pages, entities, labels."""
    names, pages, ents, labels = {}, {}, {}, {}
    for f in sorted(CACHE.glob("*.json")):
        d = json.loads(f.read_text())
        q = d.get("query", {})
        names.update({x["from"]: x["to"] for x in q.get("normalized", []) + q.get("redirects", [])})
        pages.update({x["title"]: x for x in q.get("pages", [])})
        for k, e in d.get("entities", {}).items():
            if "claims" in e: ents[k] = e
            if "labels" in e: labels[k] = e["labels"].get("en", {}).get("value", k)
    return names, pages, ents, labels


def resolve(t, names):
    seen = set()
    while t in names and t not in seen:
        seen.add(t); t = names[t]
    return t


def claim_ids(e, p, current=False):
    """`current` leaves out statements Wikidata keeps but marks as wrong (rank "deprecated")."""
    return [c["mainsnak"]["datavalue"]["value"]["id"] for c in e.get("claims", {}).get(p, [])
            if isinstance(c["mainsnak"].get("datavalue", {}).get("value"), dict) and "id" in c["mainsnak"]["datavalue"]["value"]
            and not (current and c.get("rank") == "deprecated")]


def credits(facts):
    """(who made it, who performs in it). Only the same kind of credit is ever compared between two titles."""
    return {*facts.get("creator", []), *facts.get("writer", [])}, set(facts.get("cast", []))


def shared_people(rows):
    """id -> the titles that credit them, for those with the same kind of credit on two or more: nobody else can
    appear in a reason, so nobody else needs a name."""
    out = {}
    for kind in (0, 1):
        on = {}
        for r in rows:
            for q in credits(r["facts"])[kind]:
                on.setdefault(q, []).append(r["id"])
        for q, titles in on.items():
            if len(titles) > 1:
                out.setdefault(q, set()).update(titles)
    return out


def people_names(ids):
    """id -> the English label, else the "mul" (all languages) one, where Wikidata keeps many personal names, else the
    title of the English Wikipedia article about them, without a closing bracket such as "(actor)". An id with none of
    these is left out. `ids` must be sorted: they are part of the cache key."""
    def items(some, **p):
        for c in chunks(some, 50):
            got = call("www.wikidata.org", action="wbgetentities", ids="|".join(c), **p)["entities"]
            yield from ((q, got.get(q, {})) for q in c)

    out = {}
    for q, e in items(ids, props="labels", languages="en|mul"):
        labels = e.get("labels", {})
        if name := (labels.get("en") or labels.get("mul") or {}).get("value"):
            out[q] = name
    for q, e in items([q for q in ids if q not in out], props="sitelinks", sitefilter="enwiki"):
        article = e.get("sitelinks", {}).get("enwiki", {}).get("title", "")
        if name := re.sub(r" \([^()]*\)$", "", article):
            out[q] = name
    return out


def load_fixes(ids):
    """data/pages.json (id -> page to use instead) and data/type_exceptions.json (id -> types allowed, and why)."""
    overrides = json.loads((DATA / "pages.json").read_text())
    exceptions = json.loads((DATA / "type_exceptions.json").read_text())
    problems = [(i, f"{name} names a title that isn't in the lists")
                for name, fixes in (("pages.json", overrides), ("type_exceptions.json", exceptions))
                for i in fixes if i not in ids]
    problems += [(i, "an exception needs the types to allow and a reason")
                 for i, x in exceptions.items() if not (x.get("allow") and x.get("why", "").strip())]
    return overrides, exceptions, problems


def type_problem(medium, kinds, allow=()):
    """Why these Wikidata types aren't one work of this medium, or None. `allow` is an exception's list of types."""
    odd = {k for k in kinds if re.search(REFUSE[medium], k, re.I)}
    rest = [k for k in kinds if k not in allow]  # an exception vouches only for an item with no other type
    if odd - set(allow) or ((rest or not allow) and not any(re.search(KIND[medium], k, re.I) for k in rest)):
        return f"wrong type {kinds}"
    if spare := sorted(set(allow) - odd):
        return f"exception allows {spare}, which this item does not need"
    return None


def save(rows):
    """Written beside the old file and then swapped in, so a crash can't leave half a catalogue."""
    out = DATA / "catalogue.json"
    new = out.with_name(out.name + ".new")
    try:
        new.write_text(json.dumps(rows, ensure_ascii=False))
        os.replace(new, out)
    finally:
        new.unlink(missing_ok=True)


def report(problems):
    for p in problems:
        print("  ", p)
    if problems:
        print("catalogue.json was not written")
    return problems


def main():
    rows, problems = load_profiles()
    overrides, exceptions, wrong_fixes = load_fixes({r["id"] for r in rows})
    if wrong_fixes:  # stop before fetching anything
        return report(problems + wrong_fixes)
    wanted = {r["id"]: overrides.get(r["id"], r["wiki"]) for r in rows}
    names, pages, ents, labels = cached()
    for c in chunks([t for t in wanted.values() if resolve(t, names) not in pages], 50):
        call("en.wikipedia.org", action="query", prop="revisions|pageprops", rvprop="content", rvslots="main", redirects=1, titles="|".join(c))
    names, pages, ents, labels = cached()
    text = {}
    for i, t in wanted.items():
        u = resolve(t, names); p = pages.get(u, {}); pp = p.get("pageprops", {})
        text[i] = (u, pp.get("wikibase_item"), "disambiguation" in pp,
                   p.get("revisions", [{}])[0].get("slots", {}).get("main", {}).get("content", ""))
    for c in chunks(sorted({v[1] for v in text.values() if v[1] and v[1] not in ents}), 50):
        call("www.wikidata.org", action="wbgetentities", ids="|".join(c), props="claims|sitelinks")
    ents = cached()[2]
    need = {i for v in text.values() if v[1] for p in ("P136", "P31") for i in claim_ids(ents[v[1]], p)}
    for c in chunks(sorted(need - set(labels)), 50):  # the other facts are compared by ID, so need no names
        call("www.wikidata.org", action="wbgetentities", ids="|".join(c), props="labels", languages="en")
    labels = cached()[3]
    for r in rows:
        page, q, disamb, raw = text[r["id"]]
        e = ents.get(q, {})
        full = plain(raw)
        kinds = [labels[i] for i in claim_ids(e, "P31")]
        r.update(page=page, qid=q, kinds=kinds, sitelinks=len(e.get("sitelinks", {})), story=story(full), chars=len(full),
                 title=re.sub(r"\s*\((?:[^()]*(?:series|film|novel|book|game|story|miniseries)[^()]*)\)$", "", r["wiki"]), facts={})
        for p, n in FACTS.items():
            episode_directors = p == "P57" and r["medium"] == "tv"  # they didn't create the show
            r["facts"].setdefault(n, []).extend([] if episode_directors else claim_ids(e, p, current=n == "writer"))
        cast = [i for p in ("P161", "P725") for i in claim_ids(e, p, current=True)]
        r["facts"]["cast"] = list(dict.fromkeys(cast))[:CAST_LISTED]
        r["genres"] = [labels[i] for i in r["facts"]["genre"]]
        if not q or disamb or not raw: problems.append((r["id"], f"no usable page -> {page}"))
        elif wrong := type_problem(r["medium"], kinds, exceptions.get(r["id"], {}).get("allow", [])):
            problems.append((r["id"], f"{wrong} -> {page}"))
        elif len(full) < 2000: problems.append((r["id"], f"short text {len(full)}"))
    seen = {}
    for r in rows:
        if r["qid"] in seen: problems.append((r["id"], f"duplicate of {seen[r['qid']]}"))
        seen[r["qid"]] = r["id"]
    shared = shared_people(rows)
    named = people_names(sorted(shared))
    problems += [(q, "no en or mul label and no English Wikipedia article for this person or studio, "
                     f"shared by {sorted(shared[q])}") for q in sorted(shared) if q not in named]
    for r in rows:
        r["names"] = {q: named[q] for q in sorted(set.union(*credits(r["facts"]))) if q in named}
    if not problems:
        save(rows)
    print({m: sum(r["medium"] == m for r in rows) for m in MEDIA}, "total", len(rows), "| problems", len(problems))
    return report(problems)


if __name__ == "__main__":
    sys.exit(1 if main() else 0)
