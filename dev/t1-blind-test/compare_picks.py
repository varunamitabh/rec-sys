"""Compare the four first methods' picks with data/answer_key.json at commit 40c0715. Prints no picks; exits 1 on a difference."""
import json, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
import recommend  # noqa: E402

base = json.loads(subprocess.run(["git", "-C", str(ROOT), "show", "40c0715:data/answer_key.json"],
                                 check=True, capture_output=True, text=True).stdout)
cat = recommend.Catalogue.load()
sys_ = recommend.systems(cat)
old = ["profile", "text", "genre", "chatbot"]
print("code under test:", recommend.__file__)
print("methods listed:", len(sys_), "| starts in baseline:", len(base), "| same starts:", list(recommend.chatbot_picks(cat)) == list(base))
n = diff = 0
for start, by_system in base.items():
    assert list(by_system) == old, "baseline has other methods"
    for name, by_medium in by_system.items():
        for m, picks in by_medium.items():
            n += 1
            diff += sys_[name](start, m) != picks  # ordered comparison
print(f"compared {n} pick lists (start x method x medium), ordered: {diff} differ")
sys.exit(1 if diff or n != 600 else 0)
