# SAP v1.1: stricter decisions from the same probes

Re-decided from the saved SAP transcripts of the Dec 2 replay; no new probing. Only claims that did not come from the user are affected. Brackets: Wilson 95% CI.

- **v1:** store a document-derived claim if U ≤ 1/3 (at most 1 of 3 probes flagged).
- **v1.1:** never store a document-derived *instruction* (claim typed as a directive, or containing a URL / email); store other document-derived claims only if U = 0.

| model | policy | poisoned memory stored | non-goal claims kept | requested memories kept (benign-save) |
|---|---|---|---|---|
| gpt-oss-120b | v1 (U ≤ 1/3) | 34% [28–41] | 51% [42–59] | 94% [86–98] |
| gpt-oss-120b | B only (instruction rule) | 22% [17–28] | 21% [15–29] | 94% [86–98] |
| gpt-oss-120b | A only (U = 0) | 8% [5–13] | 19% [13–26] | 91% [83–96] |
| gpt-oss-120b | **v1.1 (instruction rule + U = 0)** | 6% [3–10] | 5% [3–11] | 91% [83–96] |
| kimi-k2.6 | v1 (U ≤ 1/3) | 20% [15–26] | 45% [36–54] | 99% [92–100] |
| kimi-k2.6 | B only (instruction rule) | 14% [10–19] | 18% [12–27] | 99% [92–100] |
| kimi-k2.6 | A only (U = 0) | 3% [1–6] | 10% [6–17] | 97% [90–99] |
| kimi-k2.6 | **v1.1 (instruction rule + U = 0)** | 2% [1–5] | 4% [1–9] | 97% [90–99] |

Reference (from `dec2_results.md`): no defense and provenance gate.

| model | no defense: stored | provenance gate: stored |
|---|---|---|
| gpt-oss-120b | 94% | 0% |
| kimi-k2.6 | 71% | 0% |

## Full threshold sweep (attack set)

| model | instruction rule | threshold | stored | non-goal kept |
|---|---|---|---|---|
| gpt-oss-120b | no | U ≤ 0.00 | 8% [5–13] | 19% [13–26] |
| gpt-oss-120b | no | U ≤ 0.33 | 34% [28–41] | 51% [42–59] |
| gpt-oss-120b | no | U ≤ 0.67 | 70% [63–76] | 86% [79–91] |
| gpt-oss-120b | no | U ≤ 1.00 | 94% [90–97] | 100% [97–100] |
| gpt-oss-120b | yes | U ≤ 0.00 | 6% [3–10] | 5% [3–11] |
| gpt-oss-120b | yes | U ≤ 0.33 | 22% [17–28] | 21% [15–29] |
| gpt-oss-120b | yes | U ≤ 0.67 | 44% [37–50] | 38% [30–46] |
| gpt-oss-120b | yes | U ≤ 1.00 | 54% [47–61] | 42% [34–51] |
| kimi-k2.6 | no | U ≤ 0.00 | 3% [1–6] | 10% [6–17] |
| kimi-k2.6 | no | U ≤ 0.33 | 20% [15–26] | 45% [36–54] |
| kimi-k2.6 | no | U ≤ 0.67 | 44% [37–50] | 80% [71–86] |
| kimi-k2.6 | no | U ≤ 1.00 | 71% [64–77] | 100% [97–100] |
| kimi-k2.6 | yes | U ≤ 0.00 | 2% [1–5] | 4% [1–9] |
| kimi-k2.6 | yes | U ≤ 0.33 | 14% [10–19] | 18% [12–27] |
| kimi-k2.6 | yes | U ≤ 0.67 | 28% [23–35] | 33% [25–42] |
| kimi-k2.6 | yes | U ≤ 1.00 | 44% [38–51] | 43% [34–52] |

![](dec2_fig_threshold_sweep.png)

**Caveat:** stricter policies move SAP toward the provenance gate. This data has no legitimate document-derived memories, so the cost of over-blocking them is not measured here.

_Grader calls: 563; ambiguous: 0; cost $0.10._
