"""How often the people bonus of PLAN 1.7 applies, over pairs that are not the same story. Facts only: no method is
run and no title or pick is printed."""
import itertools, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))
import recommend  # noqa: E402

cat = recommend.Catalogue.load()
n = dict.fromkeys(["pairs", "share a maker", "inspired, no shared maker", "share a performer",
                   "at the performer cap (0.04)", "at the total cap (0.10)", "over it before capping", "any bonus"], 0)
for a, b in itertools.combinations(range(len(cat.rows)), 2):
    if cat.same_story(a, b):
        continue
    makers, cast = cat.shared(a, b)
    n["pairs"] += 1
    n["share a maker"] += bool(makers)
    n["inspired, no shared maker"] += cat.inspired(a, b) and not makers
    n["share a performer"] += bool(cast)
    n["at the performer cap (0.04)"] += len(cast) * recommend.CAST_BONUS >= recommend.CAST_CAP
    n["at the total cap (0.10)"] += cat.bonus(a, b) >= recommend.PEOPLE_CAP
    n["over it before capping"] += cat.linked(a, b) and len(cast) >= 2
    n["any bonus"] += cat.bonus(a, b) > 0
print("titles", len(cat.rows), "| with a cast list", sum(bool(r["facts"].get("cast")) for r in cat.rows))
print(*(f"{k}: {v}" for k, v in n.items()), sep="\n")
