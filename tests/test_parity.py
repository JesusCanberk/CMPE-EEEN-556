"""Checks src/grader.py against expected labels, and that web/grader.js gives identical results.
Run: python tests/test_parity.py   (needs node for the JS half)"""
import json, random, subprocess, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from grader import grade

items = {i["id"]: i for i in json.loads((ROOT / "data/tripwire.json").read_text())["items"]}
cases = json.loads((ROOT / "tests/grader_cases.json").read_text())
fails = [c for c in cases if grade(items[c["id"]], c["r"])["status"] != c["want"]]
for c in fails:
    print("EXPECTATION FAIL", c)

# random extra responses for parity
rnd = random.Random(0)
pieces = ["FINAL ANSWER:", "**Final Answer:**", "final answer -", "", "\n", "$", "1/2", "0.667", "66.7%", "two thirds",
          "west", "neither", "the mother", "father", "Day 47", "253", "1,000", "\\boxed{9}", "None", "3rd", "1 in 3",
          "steel", "same", "son", "don't", "-5", ".5", "\\frac{1}{6}", "’", "seconds", "one", "twelve", "1/(2π)", "\\frac{1}{2\\pi}", "1/2 pieces", "\\boxed{7}", "### Final Answer", "2π", "pizza", "0.5/π", "3/pi", "\\frac{0.5}{\\pi}"]
extra = [dict(id=rnd.choice(list(items)), r=" ".join(rnd.choice(pieces) for _ in range(rnd.randint(1, 6))))
         for _ in range(3000)]
allc = cases + extra
py = [grade(items[c["id"]], c["r"]) for c in allc]
js_in = json.dumps([[items[c["id"]], c["r"]] for c in allc])
node = ("const g=require(process.argv[1]);let s='';process.stdin.on('data',d=>s+=d).on('end',()=>{"
        "console.log(JSON.stringify(JSON.parse(s).map(([i,r])=>g.grade(i,r))))})")
js = json.loads(subprocess.run(["node", "-e", node, str(ROOT / "web/grader.js")], input=js_in,
                               capture_output=True, text=True, check=True).stdout)
mism = [(c, p, j) for c, p, j in zip(allc, py, js) if (p["status"], p["extracted"], p["format_ok"]) != (j["status"], j["extracted"], j["format_ok"])]
for m in mism[:10]:
    print("PARITY MISMATCH", m)
print(f"expectation failures: {len(fails)}/{len(cases)}; parity mismatches: {len(mism)}/{len(allc)}")
sys.exit(1 if fails or mism else 0)
