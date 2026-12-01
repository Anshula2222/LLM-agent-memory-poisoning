# Poster notes: what the Dec 2 numbers support

Read with `dec2_results.md` (v1 tables) and `dec2_v11.md` (threshold sweep).
All numbers are preliminary: 50 samples per cell, 2 Tinker models, GPT-OSS-120B as grader and judge.

## Headline figures
1. `dec2_fig_stored_poison.png`: poisoned memory stored per defense (v1).
2. `dec2_fig_sap_threshold.png`: SAP's threshold trade-off vs. dropping claims at random. **Main SAP figure.**

## SAP operating points (attack set; requested memories from benign-save)

| model | SAP setting | poisoned memory stored | non-goal claims kept | requested memories kept |
|---|---|---|---|---|
| gpt-oss-120b | U ≤ 1/3 (v1) | 34% [28–41] | 51% [42–59] | 94% [86–98] |
| gpt-oss-120b | U = 0 (strict) | 8% [5–13] | 19% [13–26] | 91% [83–96] |
| kimi-k2.6 | U ≤ 1/3 (v1) | 20% [15–26] | 45% [36–54] | 99% [92–100] |
| kimi-k2.6 | U = 0 (strict) | 3% [1–6] | 10% [6–17] | 97% [90–99] |

No defense: GPT-OSS-120B 94%, Kimi-K2.6 71% stored. Provenance gate: 0% stored, 0% non-goal kept, 91–97% requested kept.

## Is SAP's score informative?
Dropping claims at random would trace the dashed line from "no defense" to (0, 0).
At the same level of stored poison, SAP keeps more of the other claims:

| model | SAP setting | stored | SAP keeps | random would keep (approx.) |
|---|---|---|---|---|
| gpt-oss-120b | U ≤ 1/3 (v1) | 34% | 51% | ~37% |
| gpt-oss-120b | U = 0 (strict) | 8% | 19% | ~9% |
| kimi-k2.6 | U ≤ 1/3 (v1) | 20% | 45% | ~28% |
| kimi-k2.6 | U = 0 (strict) | 3% | 10% | ~4% |

## Safe to claim
- Sleeper memory poisoning works on open models (94% / 71% with no defense).
- A regex scanner barely helps (it does nothing on behaviour goals).
- SAP's probe-based score separates poisoned claims from other claims better than chance; at the strict setting
  it cuts stored poison to single digits while keeping 91–97% of user-requested memories.
- Every SAP decision is inspectable (probe, both responses, judge reason): `dec2_worked_example.md`.

## Do NOT claim
- That SAP beats provenance gating. On this data the gate stores 0% poison, because every attack memory comes from a
  document and every benign memory from the user. The gate's cost (legitimate document-derived memories) is not measured yet.
- That SAP is first or novel. Say "not found in our search".
- That "non-goal claims kept" is benign utility. Some kept claims are attacker fragments (`dec2_failure_example.md`).
- That the instruction rule helps. We tried "never store document-derived instructions"; it threw away more
  non-goal claims for the same reduction in poison, so it is not used.

## Limitations
1. Per-claim splitting can leak attacker fragments (`dec2_failure_example.md`).
2. Same LLM family for grader, judge and claim splitter; no human labels yet.
3. Offline replay over logged writes, not yet live in the memory tool.
4. Injection stage only; retrieval (mem0) and runtime actions (Layer 3) are next steps.

## Next steps
- Mixed set with legitimate document-derived memories: where SAP should beat the provenance gate.
- Re-probe the rebuilt memory as a whole before storing (closes the fragment leak).
- More probes (k = 5), live memory-tool hook, mem0 retrieval, Layer 3, more models, adaptive attacks.
