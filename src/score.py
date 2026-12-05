"""Score TRIPWIRE responses.

Usage
  python src/score.py results/responses.jsonl [more files ...] [--overrides overrides.csv]

Input files: .jsonl (from run_models.py) or .csv with columns model,id,condition,response.
Optional overrides CSV (model,id,condition,status) lets a human fix grades flagged for review.

Outputs (in results/):
  graded.csv        one row per response with the automatic (or overridden) grade
  needs_review.csv  responses graded ambiguous / no_answer / without a FINAL ANSWER line
  summary.json      all metrics (also used by the web leaderboard)
  summary.md        markdown tables ready to paste into the report
"""
import argparse
import csv
import hashlib
import json
import random
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from grader import grade  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
RES = ROOT / "results"


def hm(a, b):
    return 0.0 if a + b == 0 else 2 * a * b / (a + b)


def load_responses(paths):
    rows = []
    for p in paths:
        p = Path(p)
        if p.suffix == ".jsonl":
            for line in p.read_text(encoding="utf-8").splitlines():
                if line.strip():
                    r = json.loads(line)
                    if r.get("response") is not None:
                        rows.append(r)
        else:
            with open(p, newline="", encoding="utf-8") as f:
                rows += [r for r in csv.DictReader(f) if (r.get("response") or "").strip()]
    # keep the last response per (model, id, condition)
    last = {}
    for r in rows:
        last[(r["model"], r["id"], r["condition"])] = r
    return list(last.values())


def metrics(graded):
    """graded: list of dicts with variant, status, base_id."""
    by_var = defaultdict(list)
    for g in graded:
        by_var[g["variant"]].append(g["status"] == "correct")
    acc = {v: (sum(x) / len(x) if x else float("nan")) for v, x in by_var.items()}
    cd = by_var["control"] + by_var["decoy"]
    traps = [g for g in graded if g["variant"] == "trap"]
    acc_t = acc.get("trap", float("nan"))
    acc_cd = sum(cd) / len(cd) if cd else float("nan")
    triads = defaultdict(list)
    for g in graded:
        triads[g["base_id"]].append(g["status"] == "correct")
    full = [all(v) for v in triads.values() if len(v) == 3]
    return dict(
        n=len(graded),
        acc_control=acc.get("control", float("nan")),
        acc_trap=acc_t,
        acc_decoy=acc.get("decoy", float("nan")),
        acc_familiar=acc_cd,
        phantom_rate=(sum(g["status"] == "phantom" for g in traps) / len(traps)) if traps else float("nan"),
        false_alarm_rate=1 - acc_cd if cd else float("nan"),
        tripwire=hm(acc_t, acc_cd) if traps and cd else float("nan"),
        triad_consistency=sum(full) / len(full) if full else float("nan"),
        format_ok=sum(g["format_ok"] for g in graded) / len(graded) if graded else float("nan"),
    )


def bootstrap_ci(graded, iters=2000, seed=0):
    """95% CI of the TRIPWIRE score, resampling base puzzles (keeps C/T/D triads together)."""
    by_base = defaultdict(list)
    for g in graded:
        by_base[g["base_id"]].append(g)
    bases = list(by_base)
    rnd = random.Random(seed)
    vals = []
    for _ in range(iters):
        sample = [g for b in (rnd.choice(bases) for _ in bases) for g in by_base[b]]
        vals.append(metrics(sample)["tripwire"])
    vals.sort()
    return vals[int(0.025 * iters)], vals[int(0.975 * iters) - 1]


def pct(x):
    return "-" if x != x else f"{100 * x:.1f}"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("files", nargs="+")
    ap.add_argument("--overrides")
    ap.add_argument("--outdir", default=str(RES))
    args = ap.parse_args()
    out = Path(args.outdir)
    out.mkdir(parents=True, exist_ok=True)

    ds = json.loads((ROOT / "data" / "tripwire.json").read_text(encoding="utf-8"))
    items = {it["id"]: it for it in ds["items"]}
    overrides = {}
    if args.overrides:
        with open(args.overrides, newline="", encoding="utf-8") as f:
            for r in csv.DictReader(f):
                overrides[(r["model"], r["id"], r["condition"])] = (
                    r["status"].strip(), (r.get("response_sha1") or "").strip())

    graded = []
    skipped_overrides = []
    for r in load_responses(args.files):
        it = items.get(r["id"])
        if not it:
            continue
        g = grade(it, r["response"])
        key = (r["model"], r["id"], r["condition"])
        auto = g["status"]
        applied = False
        if key in overrides:
            status, sha = overrides[key]
            # an override only applies to the exact response it was written for
            if not sha or hashlib.sha1(r["response"].encode("utf-8")).hexdigest()[:12] == sha:
                g["status"] = status
                applied = True
            else:
                skipped_overrides.append(key)
        graded.append(dict(model=r["model"], id=r["id"], base_id=it["base_id"], base=it["base"],
                           source=it.get("source", "classic"),
                           variant=it["variant"], mod_type=it["mod_type"] or "",
                           condition=r["condition"], status=g["status"], auto_status=auto,
                           overridden=applied, extracted=g["extracted"],
                           format_ok=g["format_ok"], response=r["response"]))

    if skipped_overrides:
        print(f"note: {len(skipped_overrides)} overrides skipped because the response text differs "
              f"from the one they were written for (e.g. {skipped_overrides[0]})")
    fields = ["model", "id", "base", "source", "variant", "mod_type", "condition", "status", "auto_status",
              "overridden", "format_ok", "extracted", "response"]
    with open(out / "graded.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        w.writerows(graded)
    review = [g for g in graded if not g["overridden"]
              and (g["status"] in ("ambiguous", "no_answer") or not g["format_ok"])]
    with open(out / "needs_review.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        w.writerows(review)

    models = sorted({g["model"] for g in graded})
    summary = dict(benchmark="TRIPWIRE v1.0", models={})
    for m in models:
        gm = [g for g in graded if g["model"] == m]
        entry = {}
        for cond in ("plain", "warned"):
            gc = [g for g in gm if g["condition"] == cond]
            if gc:
                entry[cond] = metrics(gc)
                lo, hi = bootstrap_ci(gc)
                entry[cond]["tripwire_ci95"] = [lo, hi]
        entry["all"] = metrics(gm)
        if "plain" in entry and "warned" in entry:
            entry["warning_gain_trap"] = entry["warned"]["acc_trap"] - entry["plain"]["acc_trap"]
            entry["warning_cost_familiar"] = entry["plain"]["acc_familiar"] - entry["warned"]["acc_familiar"]
        bymod = defaultdict(list)
        for g in gm:
            if g["variant"] == "trap":
                bymod[g["mod_type"]].append(g["status"] == "correct")
        entry["trap_acc_by_mod_type"] = {k: sum(v) / len(v) for k, v in sorted(bymod.items())}
        bysrc = defaultdict(list)
        for g in gm:
            bysrc[g["source"]].append(g)
        entry["by_source"] = {k: metrics(v) for k, v in sorted(bysrc.items())}
        per_base = defaultdict(dict)
        for g in gm:
            per_base[g["base"]][f"{g['variant']}/{g['condition']}"] = g["status"]
        entry["per_base"] = per_base
        summary["models"][m] = entry
    (out / "summary.json").write_text(json.dumps(summary, indent=2))

    # ---------- markdown tables
    L = ["## Main results (plain prompts)", "",
         "| Model | TRIPWIRE score [95% CI] | Control acc | Trap acc | Decoy acc | Phantom-recall rate | False-alarm rate | Triad consistency |",
         "|---|---|---|---|---|---|---|---|"]
    order = sorted(models, key=lambda m: -summary["models"][m].get("plain", {}).get("tripwire", -1))
    for m in order:
        e = summary["models"][m].get("plain")
        if not e:
            continue
        lo, hi = e["tripwire_ci95"]
        L.append(f"| {m} | {pct(e['tripwire'])} [{pct(lo)}-{pct(hi)}] | {pct(e['acc_control'])} | "
                 f"{pct(e['acc_trap'])} | {pct(e['acc_decoy'])} | {pct(e['phantom_rate'])} | "
                 f"{pct(e['false_alarm_rate'])} | {pct(e['triad_consistency'])} |")
    L += ["", "## Effect of the warning prompt", "",
          "| Model | Trap acc plain -> warned | Familiar (C+D) acc plain -> warned | Warning gain on traps | Warning cost on familiar |",
          "|---|---|---|---|---|"]
    for m in order:
        e = summary["models"][m]
        if "warning_gain_trap" in e:
            L.append(f"| {m} | {pct(e['plain']['acc_trap'])} -> {pct(e['warned']['acc_trap'])} | "
                     f"{pct(e['plain']['acc_familiar'])} -> {pct(e['warned']['acc_familiar'])} | "
                     f"{100 * e['warning_gain_trap']:+.1f} | {100 * e['warning_cost_familiar']:+.1f} |")
    mods = sorted({k for m in models for k in summary["models"][m]["trap_acc_by_mod_type"]})
    L += ["", "## Trap accuracy by modification type (both conditions)", "",
          "| Model | " + " | ".join(mods) + " |", "|---|" + "---|" * len(mods)]
    for m in order:
        t = summary["models"][m]["trap_acc_by_mod_type"]
        L.append(f"| {m} | " + " | ".join(pct(t.get(k, float('nan'))) for k in mods) + " |")
    srcs = sorted({k for m in models for k in summary["models"][m]["by_source"]})
    if len(srcs) > 1:
        L += ["", "## Classic puzzles vs Nasreddin Hodja puzzles (both conditions)", "",
              "| Model | " + " | ".join(f"{s} trap acc | {s} phantom | {s} familiar acc" for s in srcs) + " |",
              "|---|" + "---|---|---|" * len(srcs)]
        for m in order:
            b = summary["models"][m]["by_source"]
            L.append(f"| {m} | " + " | ".join(
                f"{pct(b[s]['acc_trap'])} | {pct(b[s]['phantom_rate'])} | {pct(b[s]['acc_familiar'])}" if s in b else "- | - | -"
                for s in srcs) + " |")
    L += ["", f"Graded responses: {len(graded)}. Flagged for human review: {len(review)} "
          f"(see needs_review.csv)."]
    (out / "summary.md").write_text("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
