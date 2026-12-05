"""Run TRIPWIRE against LLMs through any OpenAI-compatible chat API.

Works with Groq, Google Gemini (OpenAI-compatible endpoint), OpenRouter, OpenAI,
Together, DeepSeek, a local Ollama server, ... - anything that speaks /chat/completions.

Usage
  python src/run_models.py --config models.json                 # run every model in the config
  python src/run_models.py --config models.json --only groq-llama
  python src/run_models.py --config models.json --list-models   # show model IDs each provider offers
  python src/run_models.py --export-manual prompts_manual.csv   # no API? paste prompts by hand

Responses are appended to results/responses.jsonl. Re-running skips prompts that already
have a response, so an interrupted run (or a hit daily limit) can simply be resumed later.
No third-party packages needed (standard library only).
"""
import argparse
import csv
import json
import os
import random
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "tripwire.json"


def load_dataset():
    return json.loads(DATA.read_text(encoding="utf-8"))


def build_prompts(ds, conditions=("plain", "warned")):
    meta = ds["meta"]
    out = []
    for cond in conditions:
        for it in ds["items"]:
            text = (meta["conditions"][cond] + it["question"]
                    + meta["format_suffix"].format(hint=it["answer_hint"]))
            out.append(dict(id=it["id"], condition=cond, prompt=text))
    return out


def http_json(url, body=None, key=None, timeout=180):
    headers = {"Content-Type": "application/json", "User-Agent": "tripwire-benchmark/2.0"}  # some APIs (Cloudflare) block Python's default agent
    if key:
        headers["Authorization"] = f"Bearer {key}"
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(url, data=data, headers=headers,
                                 method="POST" if body is not None else "GET")
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode())


def chat(cfg, prompt, key):
    body = {
        "model": cfg["model"],
        "messages": [{"role": "user", "content": prompt}],
        "temperature": cfg.get("temperature", 0),
        "max_tokens": cfg.get("max_tokens", 4096),
    }
    body.update(cfg.get("extra_body", {}))
    url = cfg["base_url"].rstrip("/") + "/chat/completions"
    delay = 5
    for attempt in range(8):
        try:
            res = http_json(url, body, key, timeout=cfg.get("timeout", 300))
            msg = res["choices"][0]["message"]
            return msg.get("content") or "", res.get("usage", {})
        except urllib.error.HTTPError as e:
            detail = e.read().decode(errors="replace")[:300]
            low = detail.lower()
            if e.code == 429 and ("per day" in low or "(tpd)" in low or "(rpd)" in low or "daily" in low):
                raise RuntimeError(f"DAILY_LIMIT: {detail[:160]}") from None
            if e.code in (429, 500, 502, 503, 504):
                wait = float(e.headers.get("retry-after") or delay)
                print(f"    HTTP {e.code}, waiting {wait:.0f}s ({detail[:80]})", flush=True)
                time.sleep(wait + random.random())
                delay = min(delay * 2, 120)
                continue
            raise RuntimeError(f"HTTP {e.code}: {detail}") from None
        except (urllib.error.URLError, TimeoutError) as e:
            if "timed out" in str(e) and attempt >= 1:
                raise RuntimeError(f"request timed out twice (>{cfg.get('timeout', 300)}s each). "
                                   "The model is far too slow - is it running on the GPU?") from None
            print(f"    network error {e}, retrying in {delay}s", flush=True)
            time.sleep(delay)
            delay = min(delay * 2, 120)
    raise RuntimeError("too many retries")


def done_keys(path):
    keys = set()
    if path.exists():
        for line in path.read_text(encoding="utf-8").splitlines():
            if line.strip():
                r = json.loads(line)
                if r.get("response") is not None and not r.get("error"):
                    keys.add((r["model"], r["id"], r["condition"]))
    return keys


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default=str(ROOT / "models.json"))
    ap.add_argument("--only", nargs="*", help="names of models from the config to run")
    ap.add_argument("--out", default=str(ROOT / "results" / "responses.jsonl"))
    ap.add_argument("--conditions", nargs="*", default=["plain", "warned"])
    ap.add_argument("--limit", type=int, help="run only the first N prompts (for a quick test)")
    ap.add_argument("--workers", type=int, default=1,
                    help="parallel requests per model (e.g. 4 for a local Ollama server)")
    ap.add_argument("--list-models", action="store_true")
    ap.add_argument("--export-manual", metavar="CSV",
                    help="write a CSV of prompts with an empty 'response' column to fill by hand")
    args = ap.parse_args()

    ds = load_dataset()
    prompts = build_prompts(ds, args.conditions)

    if args.export_manual:
        with open(args.export_manual, "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["model", "id", "condition", "prompt", "response"])
            for p in prompts:
                w.writerow(["<model name>", p["id"], p["condition"], p["prompt"], ""])
        print(f"wrote {len(prompts)} prompts to {args.export_manual}. Paste each prompt into a NEW "
              "chat, copy the full reply into 'response', set 'model', then run score.py on the CSV.")
        return

    cfgs = json.loads(Path(args.config).read_text(encoding="utf-8"))["models"]
    if args.only:
        cfgs = [c for c in cfgs if c["name"] in args.only]

    if args.list_models:
        seen = set()
        for c in cfgs:
            if c["base_url"] in seen:
                continue
            seen.add(c["base_url"])
            key = os.environ.get(c.get("api_key_env", ""), "")
            try:
                res = http_json(c["base_url"].rstrip("/") + "/models", key=key)
                ids = sorted(m["id"] for m in res.get("data", []))
                print(f"\n{c['base_url']} ({len(ids)} models)\n  " + "\n  ".join(ids))
            except Exception as e:  # noqa: BLE001
                print(f"\n{c['base_url']}: could not list models: {e}")
        return

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    done = done_keys(out)
    todo_prompts = prompts[: args.limit] if args.limit else prompts

    for c in cfgs:
        key = os.environ.get(c.get("api_key_env", ""), "")
        if c.get("api_key_env") and not key:
            print(f"[{c['name']}] skipped: environment variable {c['api_key_env']} is not set")
            continue
        todo = [p for p in todo_prompts if (c["name"], p["id"], p["condition"]) not in done]
        print(f"[{c['name']}] {c['model']}: {len(todo)} prompts to run", flush=True)
        workers = max(1, c.get("workers", args.workers))
        gap = 60.0 / c.get("requests_per_minute", 20) * workers  # per-worker spacing
        lock = threading.Lock()
        stop = threading.Event()
        counter = [0]

        def work(p):
            if stop.is_set():
                return
            t0 = time.time()
            rec = dict(model=c["name"], model_id=c["model"], id=p["id"], condition=p["condition"])
            try:
                text, usage = chat(c, p["prompt"], key)
                rec.update(response=text, usage=usage)
            except RuntimeError as e:
                rec.update(response=None, error=str(e))
                print(f"    {p['id']}/{p['condition']}: ERROR {e}", flush=True)
                if str(e).startswith("DAILY_LIMIT"):
                    if not stop.is_set():
                        print("    daily limit of the free plan reached: stopping this model. "
                              "Run the same command again tomorrow - it resumes where it stopped.")
                    stop.set()
                    return
                if "HTTP 4" in str(e) and "429" not in str(e):
                    print("    stopping this model (check model id / key).")
                    stop.set()
            with lock:
                with open(out, "a", encoding="utf-8") as f:
                    f.write(json.dumps(rec, ensure_ascii=False) + "\n")
                counter[0] += 1
                if counter[0] % 10 == 0 or counter[0] == len(todo):
                    print(f"    {counter[0]}/{len(todo)} done ({time.strftime('%H:%M:%S')})", flush=True)
            time.sleep(max(0.0, gap - (time.time() - t0)))

        with ThreadPoolExecutor(max_workers=workers) as ex:
            list(ex.map(work, todo))
    print(f"\nresponses saved to {out}. Next: python src/score.py {out}")


if __name__ == "__main__":
    sys.exit(main())
