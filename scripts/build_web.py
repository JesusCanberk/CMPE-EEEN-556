"""Builds docs/index.html (the hostable benchmark site) from web/template.html,
web/grader.js, data/tripwire.json and (if present) results/summary.json.
Run again after scoring new models to refresh the leaderboard."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
summary_path = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "results" / "summary.json"


def js(obj):
    return json.dumps(obj, ensure_ascii=False).replace("</", "<\\/")


ds = json.loads((ROOT / "data" / "tripwire.json").read_text(encoding="utf-8"))
res = json.loads(summary_path.read_text()) if summary_path.exists() else {"models": {}}
html = (ROOT / "web" / "template.html").read_text(encoding="utf-8")
html = (html.replace("/*__GRADER__*/", (ROOT / "web" / "grader.js").read_text(encoding="utf-8"))
            .replace("/*__DATASET__*/", js(ds))
            .replace("/*__RESULTS__*/", js(res)))
out = ROOT / "docs" / "index.html"
out.parent.mkdir(exist_ok=True)
out.write_text(html, encoding="utf-8")
print(f"wrote {out} ({len(html) // 1024} KB, {len(res.get('models', {}))} models on leaderboard)")
