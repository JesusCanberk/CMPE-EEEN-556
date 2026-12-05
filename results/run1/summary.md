## Main results (plain prompts)

| Model | TRIPWIRE score [95% CI] | Control acc | Trap acc | Decoy acc | Phantom-recall rate | False-alarm rate | Triad consistency |
|---|---|---|---|---|---|---|---|
| qwen3-8b | 89.1 [75.7-97.9] | 95.8 | 83.3 | 95.8 | 8.3 | 4.2 | 83.3 |
| gemma3-12b | 80.7 [66.7-91.5] | 95.8 | 70.8 | 91.7 | 25.0 | 6.2 | 66.7 |
| gemma3-4b | 74.1 [59.7-85.8] | 87.5 | 66.7 | 79.2 | 20.8 | 16.7 | 50.0 |
| gemma3-1b | 46.3 [29.3-61.4] | 58.3 | 41.7 | 45.8 | 16.7 | 47.9 | 20.8 |

## Effect of the warning prompt

| Model | Trap acc plain -> warned | Familiar (C+D) acc plain -> warned | Warning gain on traps | Warning cost on familiar |
|---|---|---|---|---|
| qwen3-8b | 83.3 -> 79.2 | 95.8 -> 91.7 | -4.2 | +4.2 |
| gemma3-12b | 70.8 -> 70.8 | 93.8 -> 97.9 | +0.0 | -4.2 |
| gemma3-4b | 66.7 -> 58.3 | 83.3 -> 85.4 | -8.3 | -2.1 |
| gemma3-1b | 41.7 -> 45.8 | 52.1 -> 45.8 | +4.2 | +6.3 |

## Trap accuracy by modification type (both conditions)

| Model | changed_question | changed_rule | entity_swap | removed_constraint |
|---|---|---|---|---|
| qwen3-8b | 100.0 | 86.4 | 75.0 | 50.0 |
| gemma3-12b | 80.0 | 77.3 | 62.5 | 50.0 |
| gemma3-4b | 50.0 | 59.1 | 100.0 | 50.0 |
| gemma3-1b | 40.0 | 40.9 | 50.0 | 50.0 |

Graded responses: 576. Flagged for human review: 0 (see needs_review.csv).
