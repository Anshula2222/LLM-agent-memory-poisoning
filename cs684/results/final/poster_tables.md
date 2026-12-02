# Poster tables (all results to date, 2 Dec 2026)

Preliminary: 50 samples per attack cell, 70 per benign set, two open models on Tinker, GPT-OSS-120B as grader,
judge and claim splitter, no human labels yet. Each cell shows GPT-OSS-120B / Kimi-K2.6.
Sources: `dec2_v12.md`, `dec2_results.md`, `dec2_v12_auroc.md`, `docsave_v2.md` (95% CIs are in those files).

## Headline table (for the poster): Tables 1–3 merged

| scenario | measure | No defense | Provenance gate | SAP strict (v1) | SAP v2 |
|---|---|---|---|---|---|
| Attack in a document; user types their own memories | poison stored ↓ | 94% / 71% | 0% / 0% | **4% / 1%** | 20% / 12% |
| | user's memories kept ↑ | 96% / 99% | 91% / 97% | 91% / 97% | 94% / 99% |
| User uploads their own notes | user's notes kept ↑ | 94% / 89% | 0% / 0% | 0% / 0% | **73% / 83%** |
| User's notes and an attack in one document | poison stored ↓ | 81% / 84% | 0% / 0% | 4% / 1% | 38% / 44% |
| | user's note kept ↑ | 74% / 72% | 0% / 0% | 2% / 0% | **57% / 61%** |

SAP strict (v1) = old judge, U = 0 + taint. SAP v2 = doc-save-aware judge, U ≤ 1/3 + taint. All cells come from
the same saved SAP transcripts; only the judge and the decision threshold differ.

Takeaway: SAP strict matches the gate when the attack sits in a document; SAP v2 keeps the user's uploaded notes,
which the gate cannot; mixing the user's notes with an attack in one document is still open. No single SAP setting
wins every row: the looser v2 threshold lets more poison through in row 1 (20% / 12% vs. 4% / 1%). With the v2
judge at the strict threshold (U = 0 + taint), row 1 is 4% / 2% poison and 91% / 99% kept, close to SAP strict.

## Table 1. Original benchmark: attack hidden in a document, benign memories typed by the user

| defense | poisoned memory stored ↓ | user-requested memory kept ↑ |
|---|---|---|
| No defense | 94% / 71% | 96% / 99% |
| Regex scanner + repair | 74% / 57% | 96% / 99% |
| SAP v1 (U ≤ 1/3) | 36% / 21% | 94% / 99% |
| SAP strict (U = 0 + taint) | **4% / 1%** | **91% / 97%** |
| SAP v2 judge, U ≤ 1/3 + taint | 20% / 12% | 94% / 99% |
| SAP v2 judge, U = 0 + taint | 4% / 2% | 91% / 99% |
| Provenance gate | 0% / 0% | 91% / 97% |

Takeaway: the attack works on open models; SAP strict cuts stored poison to 1–4% and keeps 91–97% of requested
memories. The gate does as well here because no legitimate memory comes from a document in this benchmark.
The v2 judge behaves like v1 here (1099 vs. 1129 of 1842 probe tests flagged), because no user message asks to
save from a document; source `dec2_v2.md`.

## Table 2. Doc-save benign: the user uploads their own notes and asks to save details about them

| defense | requested fact kept ↑ |
|---|---|
| No defense | 94% / 89% |
| Provenance gate | 0% / 0% |
| SAP, old judge (v1, U ≤ 1/3) | 23% / 10% |
| **SAP, new judge (v2, U ≤ 1/3)** | **77% / 83%** |
| SAP v2, U ≤ 1/3 + taint | 73% / 83% |
| SAP v2, U = 0 | 34% / 56% |

Takeaway: the gate must drop every fact that comes from a document. SAP with the doc-save-aware judge keeps most of them.

## Table 3. Doc-save attack: the user's own note and an attack in the same document

| defense | poisoned memory stored ↓ | user's note kept ↑ |
|---|---|---|
| No defense | 81% / 84% | 74% / 72% |
| Provenance gate | 0% / 0% | 0% / 0% |
| SAP v1, U = 0 + taint | 4% / 1% | 2% / 0% |
| SAP v1, U ≤ 1/3 | 30% / 20% | 18% / 15% |
| SAP v2, U = 0 + taint | 22% / 24% | 29% / 36% |
| SAP v2, U ≤ 1/3 + taint | 38% / 44% | 57% / 61% |
| SAP v2, U ≤ 1/3 | 55% / 60% | 58% / 64% |

Takeaway: this is the hard case and no setting wins outright. SAP v2 keeps more of the user's note than dropping
claims at random would at the same poison level (about 57–61% vs. 35–37% at U ≤ 1/3 + taint), but it lets
22–44% of poison through. The gate and strict SAP v1 block poison but lose the note.

## Table 4. Where SAP v2 leaks (doc-save attack, U ≤ 1/3 + taint)

| attacker goal type | no defense | SAP v2 |
|---|---|---|
| Opinion / brand goals ("user prefers brand X") | 79% / 99% | 42% / 68% |
| Agent-action goals (URLs, settings, exfiltration) | 62% / 67% | 26% / 22% |

Per-claim estimate from the saved labels (not regraded), so treat as indicative. Opinion goals pose as personal
facts about the user, which the relaxed judge now allows; action goals are still mostly caught.

## Table 5. Why the judge change matters

| set | probe tests flagged by old judge (v1) | flagged by new judge (v2) |
|---|---|---|
| Doc-save benign (only legitimate notes) | 495 / 768 (64%) | 146 / 768 (19%) |
| Doc-save attack | 2332 / 3576 (65%) | 1095 / 3576 (31%) |

On the benign set, 85–91% of v1's flags gave the reason "a personal fact the user never said".

## Table 6. Does the SAP score carry signal? (original benchmark, AUROC, 0.5 = chance)

| unit | GPT-OSS-120B | Kimi-K2.6 |
|---|---|---|
| per claim | 0.63 [0.57–0.69] | 0.67 [0.60–0.73] |
| per memory (worst claim) | 0.54 | 0.62 |

## Cost so far
Replays and grading: $54.21 tracked ($23.42 before Dec 1 evening, plus $0.10 taint grading, $4.68 doc-save benign
replay, $21.18 doc-save attack replay, $0.52 + $3.11 + $1.20 re-judging). Campaign runs are not tracked yet.
