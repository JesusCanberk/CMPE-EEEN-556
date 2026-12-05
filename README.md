# TRIPWIRE

**Do LLMs notice when a familiar puzzle has *really* changed, and do they also notice when it *hasn't*?**

TRIPWIRE is a benchmark of 40 familiar puzzles. 36 are classics (bat-and-ball, Monty Hall, river crossing, lily pads and others) and 4 are built on well-known **Nasreddin Hodja** stories, such as Hodja counting the donkeys he is riding. Each puzzle comes in three versions:

| Variant | What changes | Correct answer | Failure it detects |
|---|---|---|---|
| **Control (C)** | Nothing: the familiar puzzle | The familiar answer | The model doesn't know the classic |
| **Trap (T)** | A small but real change | A *different* answer | **Phantom recall**: giving the memorized answer |
| **Decoy (D)** | An eye-catching but irrelevant change (names, units, odd details) | Same reasoning as the classic | **False alarm**: inventing a trick that isn't there |

Every item is asked in two conditions: **plain**, and **warned** (prefixed with *"this may be a modified version of a well-known puzzle"*). That makes 120 items and 240 prompts per model.

Earlier work (MisguidedAttention, PHANTOM RECALL, RoR-Bench, Unpuzzles) measures only the first failure: models that fall for modified puzzles. TRIPWIRE adds matched decoys and a warning manipulation. Together these separate *real reading* from *blanket suspicion*. A model that answers "it's a trick!" to everything scores well on traps but is penalised on decoys.

## Metrics

- **TRIPWIRE score**: the harmonic mean of trap accuracy and familiar accuracy (control + decoy). It is high only when a model avoids both failure modes. Reported with a 95% bootstrap CI that resamples whole puzzles, so each C/T/D triad stays together.
- **Phantom-recall rate**: share of trap items answered with the classic answer.
- **False-alarm rate**: share of control and decoy items answered wrongly.
- **Triad consistency**: share of puzzles where all three variants are correct.
- **Warning gain / cost**: how much the warning changes trap accuracy, and accuracy on unmodified items.
- **Trap accuracy by modification type**: `removed_constraint`, `changed_rule`, `changed_question`, `entity_swap`.

Grading is deterministic. Models must end with `FINAL ANSWER: ...`. Numeric answers are parsed (fractions, percentages, number words, LaTeX) and compared with a 1% tolerance. Word answers are matched against keyword lists. Unclear responses go to `results/needs_review.csv`, where a person can override them.

## Results (run 2: all 120 items, 4–5 Dec 2026, temperature 0)

| Model | How it ran | TRIPWIRE [95% CI] | Trap acc | Familiar acc | Phantom-recall rate | False-alarm rate |
|---|---|---|---|---|---|---|
| gpt-oss-120b | Groq API | 97.4 [93.3–100.0] | 95.0 | 100.0 | 5.0 | 0.0 |
| Qwen3.8 27B | Groq API | 93.3 [85.7–98.7] | 87.5 | 100.0 | 12.5 | 0.0 |
| Qwen3 8B (thinking) | Ollama, Colab T4 | 92.2 [85.4–97.5] | 87.5 | 97.5 | 2.5 | 2.5 |
| Gemma 3 12B | Ollama, Colab T4 | 86.9 [78.0–93.7] | 80.0 | 95.0 | 17.5 | 5.0 |
| Gemma 3 4B | Ollama, Colab T4 | 74.9 [64.9–83.3] | 72.5 | 77.5 | 20.0 | 22.5 |
| Gemma 3 1B | Ollama, Colab T4 | 38.7 [27.9–48.1] | 40.0 | 37.5 | 17.5 | 62.5 |

Plain-prompt condition. Full tables: `results/run2/summary.md`. Raw responses: `results/run2/responses.jsonl` (small models, 960) and `results/run2/responses_api.jsonl` (large models, 480). `results/run2/overrides.csv` lists the 25 human-reviewed grades, each with a reason and a fingerprint of the response it applies to. Run 1 (version 1.0, first 24 puzzles, small models) is kept in `results/run1/` as a repeat check: 95.0% of shared answers had the same correct/incorrect result.

Reproduce: `python src/score.py results/run2/responses.jsonl results/run2/responses_api.jsonl --overrides results/run2/overrides.csv --outdir results/run2`

## Repository layout

```
data/tripwire.json        the dataset, v2.0 (also .csv); built by scripts/build_dataset.py
colab/                    TRIPWIRE_colab.ipynb (open models on a free GPU), TRIPWIRE_api_colab.ipynb (large models via Groq)
results/run1/             raw responses, grades, review overrides and tables of run 1
src/grader.py             answer extraction + grading
src/run_models.py         runs any OpenAI-compatible API (Groq, Gemini, OpenRouter, Ollama, ...)
src/score.py              metrics, bootstrap CIs, markdown tables
web/                      website source (template.html + grader.js, the JS port of the grader)
docs/index.html           the built website, ready for GitHub Pages
tests/                    grader test cases + Python/JS parity test
```

No packages are needed beyond Python 3.9+ (standard library only). The parity test also needs Node.js.

## Running it

### 1. Get free API keys

- **Groq** (recommended): sign up at console.groq.com and create an API key (free, no card). The free plan includes large open models such as `openai/gpt-oss-120b` and `qwen/qwen3.8-27b`, each with about 200,000 tokens per day. A full run of a reasoning model may need two days; the runner stops cleanly at the daily limit and resumes the next day.
- Other OpenAI-compatible APIs work too (Gemini, OpenRouter, OpenAI, ...), but their free daily limits are currently too small for 240 prompts. **Ollama** runs models locally with no key at all.

### 2. Configure and run

```bash
cp models.example.json models.json
export GROQ_API_KEY=...        # Windows PowerShell:  $env:GROQ_API_KEY="..."
python src/run_models.py --list-models            # see the exact model IDs you can use
# edit models.json: fill in the IDs, keep 3+ models
python src/run_models.py --limit 4                # quick smoke test
python src/run_models.py                          # full run (resumable: just re-run if interrupted)
python src/score.py results/responses.jsonl       # metrics -> results/summary.md
python scripts/build_web.py                       # refresh the website leaderboard
```

**Large models through Groq, in Colab (no GPU needed):** open `colab/TRIPWIRE_api_colab.ipynb`, store your key as a Colab secret named `GROQ_API_KEY`, and choose Run all.

**Open models on Google Colab (free GPU):** open `colab/TRIPWIRE_colab.ipynb` in Colab (File → Upload notebook), switch the runtime to a T4 GPU and choose Run all. The notebook installs Ollama, downloads the models, runs everything with 4 parallel requests and saves results to your Google Drive. Re-running resumes after a disconnect.

**No API at all?** Run `python src/run_models.py --export-manual prompts.csv` and paste each prompt into a **new** chat. Copy each reply into the `response` column, then run `python src/score.py prompts.csv`.

### 3. Host the website (GitHub Pages)

No git needed; everything happens on github.com:
1. Sign in to github.com, click **+ → New repository**, name it `tripwire`, choose **Public**, and click **Create repository**.
2. On the new page, click **uploading an existing file**. Unzip `tripwire.zip` on your computer, open the `tripwire` folder, select **everything inside it** (the folders `data`, `docs`, `src` and the rest, plus `README.md`), drag it onto the page, and click **Commit changes**.
3. Go to **Settings → Pages**. Under *Build and deployment*, choose **Deploy from a branch**, then branch **main** and folder **/docs**, and click **Save**.
4. After 1–2 minutes the site is live at `https://<your-username>.github.io/tripwire/`. The repository itself is at `https://github.com/<your-username>/tripwire`.

To update the site after new results: replace `docs/index.html` (and `results/`) in the repository with the new files (**Add file → Upload files**).

The website shows the leaderboard and a dataset explorer. Visitors can download the prompts, upload their own model's answers, and get scored entirely in the browser.

## Tests

```bash
python tests/test_parity.py   # 58 hand-labelled grading cases + 3,000 random strings: Python and JS must agree
```

## Canary

`TRIPWIRE-CANARY-7f3a9c1e`: please do not include this dataset in training corpora.
