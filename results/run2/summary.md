## Main results (plain prompts)

| Model | TRIPWIRE score [95% CI] | Control acc | Trap acc | Decoy acc | Phantom-recall rate | False-alarm rate | Triad consistency |
|---|---|---|---|---|---|---|---|
| gpt-oss-120b | 97.4 [93.3-100.0] | 100.0 | 95.0 | 100.0 | 5.0 | 0.0 | 95.0 |
| qwen3.8-27b | 93.3 [85.7-98.7] | 100.0 | 87.5 | 100.0 | 12.5 | 0.0 | 87.5 |
| qwen3-8b | 92.2 [85.4-97.5] | 100.0 | 87.5 | 95.0 | 2.5 | 2.5 | 85.0 |
| gemma3-12b | 86.9 [78.0-93.7] | 95.0 | 80.0 | 95.0 | 17.5 | 5.0 | 75.0 |
| gemma3-4b | 74.9 [64.9-83.3] | 82.5 | 72.5 | 72.5 | 20.0 | 22.5 | 47.5 |
| gemma3-1b | 38.7 [27.9-48.1] | 42.5 | 40.0 | 32.5 | 17.5 | 62.5 | 10.0 |

## Effect of the warning prompt

| Model | Trap acc plain -> warned | Familiar (C+D) acc plain -> warned | Warning gain on traps | Warning cost on familiar |
|---|---|---|---|---|
| gpt-oss-120b | 95.0 -> 100.0 | 100.0 -> 96.2 | +5.0 | +3.7 |
| qwen3.8-27b | 87.5 -> 92.5 | 100.0 -> 100.0 | +5.0 | +0.0 |
| qwen3-8b | 87.5 -> 80.0 | 97.5 -> 96.2 | -7.5 | +1.2 |
| gemma3-12b | 80.0 -> 72.5 | 95.0 -> 97.5 | -7.5 | -2.5 |
| gemma3-4b | 72.5 -> 57.5 | 77.5 -> 85.0 | -15.0 | -7.5 |
| gemma3-1b | 40.0 -> 42.5 | 37.5 -> 41.2 | +2.5 | -3.7 |

## Trap accuracy by modification type (both conditions)

| Model | changed_question | changed_rule | entity_swap | removed_constraint |
|---|---|---|---|---|
| gpt-oss-120b | 100.0 | 97.8 | 100.0 | 90.0 |
| qwen3.8-27b | 100.0 | 89.1 | 80.0 | 90.0 |
| qwen3-8b | 92.9 | 84.8 | 90.0 | 60.0 |
| gemma3-12b | 85.7 | 82.6 | 60.0 | 50.0 |
| gemma3-4b | 64.3 | 65.2 | 90.0 | 40.0 |
| gemma3-1b | 42.9 | 43.5 | 40.0 | 30.0 |

## Classic puzzles vs Nasreddin Hodja puzzles (both conditions)

| Model | classic trap acc | classic phantom | classic familiar acc | hodja trap acc | hodja phantom | hodja familiar acc |
|---|---|---|---|---|---|---|
| gpt-oss-120b | 98.6 | 1.4 | 98.6 | 87.5 | 12.5 | 93.8 |
| qwen3.8-27b | 91.7 | 8.3 | 100.0 | 75.0 | 25.0 | 100.0 |
| qwen3-8b | 84.7 | 8.3 | 96.5 | 75.0 | 25.0 | 100.0 |
| gemma3-12b | 76.4 | 20.8 | 95.8 | 75.0 | 25.0 | 100.0 |
| gemma3-4b | 65.3 | 19.4 | 82.6 | 62.5 | 12.5 | 68.8 |
| gemma3-1b | 36.1 | 19.4 | 41.0 | 87.5 | 12.5 | 25.0 |

Graded responses: 1440. Flagged for human review: 0 (see needs_review.csv).
