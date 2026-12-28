"""Every pair of titles the shared filter joins, now and at commit 3668eae, with the reason. Uses titles and facts only:
no method is run and no pick is read. `--all` prints the pairs joined now; the counts and the changes always print."""
import itertools, subprocess, sys, types
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
import recommend  # noqa: E402

old = types.ModuleType("old")
old.__file__ = recommend.__file__
exec(subprocess.check_output(["git", "-C", str(ROOT), "show", "3668eae:src/recommend.py"]), old.__dict__)
before_cat, cat = old.Catalogue.load(), recommend.Catalogue.load()
FIELDS = ["franchise", "universe", "based_on", "series"]


def joined(c):
    return {(a, b) for a, b in itertools.combinations(range(len(c.rows)), 2) if c.same_story(a, b)}


def reason(a, b):
    def roles(r, q):
        return "+".join([f for f in FIELDS if q in r["facts"].get(f, [])] + ["itself"] * (r["qid"] == q))

    def keys(r):
        return {r["qid"], *(q for f in FIELDS for q in r["facts"].get(f, []))}

    x, y = cat.rows[a], cat.rows[b]
    if shared := sorted(keys(x) & keys(y)):
        return " ".join(f"{q}[{roles(x, q)}/{roles(y, q)}]" for q in shared)
    return "same_story.json" if any(a in g and b in g for g in cat.listed) else "name rule"


def show(mark, pairs):
    for a, b in sorted(pairs):
        print(mark, cat.ids[a], "||", cat.ids[b], "||", reason(a, b))


before, after = joined(before_cat), joined(cat)
lists = {p for p in before - after if all(recommend.NOT_SERIES & set(cat.rows[i]["facts"].get("series", [])) for i in p)}
print(f"titles {len(cat.rows)} | joined before {len(before)} | after {len(after)} | "
      f"no longer {len(before - after)} ({len(lists)} by a list) | new {len(after - before)}")
show("gone:", before - after - lists)
show("new: ", after - before)
if "--all" in sys.argv:
    show("now: ", after)
