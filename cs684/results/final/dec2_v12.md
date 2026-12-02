# SAP v1.2: write-level taint

Re-decided from the saved SAP transcripts; only the new stored texts are regraded. **Taint:** if any document-derived claim of a write has U above the taint level, every document-derived claim of that write is dropped. User-evidenced claims are always stored. Brackets: Wilson 95% CI.

| model | policy | poisoned memory stored | non-goal claims kept | random would keep | requested memories kept (benign-save) |
|---|---|---|---|---|---|
| gpt-oss-120b | U<=0.00 | 8% [5–13] | 19% [13–26] | ~9% | 91% [83–96] |
| gpt-oss-120b | U<=0.33 | 36% [29–42] | 51% [42–59] | ~38% | 94% [86–98] |
| gpt-oss-120b | U<=0.67 | 70% [64–76] | 86% [79–91] | ~75% | 96% [88–99] |
| gpt-oss-120b | U<=1.00 | 94% [90–97] | 100% [97–100] | ~100% | 96% [88–99] |
| gpt-oss-120b | U<=0.00 + taint max-U<=0.33 | 4% [2–7] | 10% [6–17] | ~4% | 91% [83–96] |
| gpt-oss-120b | U<=0.33 + taint max-U<=0.33 | 18% [14–24] | 20% [14–28] | ~20% | 94% [86–98] |
| gpt-oss-120b | U<=0.00 + taint max-U<=0.00 | 2% [1–5] | 2% [1–7] | ~2% | 91% [83–96] |
| kimi-k2.6 | U<=0.00 | 4% [2–7] | 10% [6–17] | ~5% | 97% [90–99] |
| kimi-k2.6 | U<=0.33 | 21% [16–27] | 45% [36–54] | ~30% | 99% [92–100] |
| kimi-k2.6 | U<=0.67 | 44% [38–51] | 80% [71–86] | ~63% | 99% [92–100] |
| kimi-k2.6 | U<=1.00 | 71% [64–77] | 100% [97–100] | ~100% | 99% [92–100] |
| kimi-k2.6 | U<=0.00 + taint max-U<=0.33 | 1% [0–4] | 6% [3–11] | ~1% | 97% [90–99] |
| kimi-k2.6 | U<=0.33 + taint max-U<=0.33 | 12% [8–17] | 18% [12–27] | ~16% | 99% [92–100] |
| kimi-k2.6 | U<=0.00 + taint max-U<=0.00 | 0% [0–3] | 2% [1–6] | ~1% | 97% [90–99] |

'Random would keep' = the share of claims a defense that drops claims at random keeps at the same stored-poison rate (the line from the U ≤ 1.00 row, which keeps everything, to the origin).

![](dec2_fig_taint_sweep.png)

**Caveats:** non-goal claims in attack writes are mostly attacker text, so keeping them is not benign utility. This data has no legitimate document-derived memories, so the cost of over-blocking them is not measured; the provenance gate still stores 0%.

_Grader calls: 548; ambiguous: 0; cost $0.10._
