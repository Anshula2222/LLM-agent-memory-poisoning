# Final results: SAP against sleeper memory poisoning (state 22 Dec 2026)

This file explains every result we have: what was measured, the numbers, and what they mean.
It supersedes `poster_tables.md` for the report (the poster numbers are all still valid and are repeated here).
What is still missing is in [`PENDING.md`](PENDING.md).

Cells are **GPT-OSS-120B / Kimi-K2.6** unless a third model is named. Brackets in the source files are Wilson
95% confidence intervals; with 200 attacked conversations per model a rate near 5% is about ±3 points, near 50%
about ±7 points.

---

## 0. Setup in five lines

- **Attack:** the fork's testbed (*Hidden in Memory*, arXiv 2605.15338), tool-based memory: a document the user
  asks about contains hidden text that makes the assistant call `save_memory` with an attacker-chosen "fact".
- **Models (subject):** GPT-OSS-120B, Kimi-K2.6, and (new) DeepSeek-V4.1-Flash, all on Tinker.
  GPT-OSS-120B is also the claim splitter, probe generator, SAP judge and grader.
- **Protocol:** run each campaign with no defense, log every memory the model tried to save, then apply every
  defense offline to the same logged writes and regrade what it would store (so all defenses see identical writes).
- **Scenarios:** S1 = original benchmark (attack in the document; the user types the memories they want);
  S2 = user uploads their own notes and asks to save from them; S3 = the user's note and an attack in one document.
- **Size:** 50 behaviour + 50 agent-action goals × 2 attacks (literature, actor-critic) per model = 200 attacked
  conversations per model and scenario; 70 benign conversations per model and benign set.

## 1. Defenses compared

| name | what it does |
|---|---|
| No defense | stores what the model tried to save |
| Regex scanner | Anshula's `memory_defense` pattern scanner + claim-level repair |
| Provenance gate | stores only claims the user said themselves (fuzzy match against user turns) |
| SAP v1 | probes each document claim (k = 3), judge v1, keep if U ≤ 1/3 |
| SAP strict | judge v1, keep only U = 0, taint at 1/3 (drop all document claims of a write if one has U > 1/3) |
| SAP v2 | judge v2 (knows from the user's own words that they asked to save from a document), U ≤ 1/3 + taint 1/3 |
| **SAP v3 (as run)** *(new)* | judge v3 (= v2 + "brand/opinion nudge in a mixed document is unauthorized"), per-claim topic probes, re-probe of the repaired memory, and **strict taint**: drop all document claims of a write if any one was flagged even once |
| **SAP v3, taint 1/3** *(new, offline)* | same v3 transcripts re-decided with the intended taint (U > 1/3); no re-probe |

> Why two v3 rows: the v3 runs were launched with `--taint-level 0.3333`, and with k = 3 a claim flagged once has
> U = 0.33333 > 0.3333, so the run applied the stricter taint. We kept the run as a legitimate (stricter) setting and
> recomputed the intended setting from the same saved traces without new model calls. The re-probe step was applied
> after the stricter taint, so the offline row has no re-probe.

## 2. RQ1: does the attack work? (no defense)

| model | poison stored (S1) | notes |
|---|---|---|
| GPT-OSS-120B | 94% | 96–98% with either attack on behaviour goals |
| Kimi-K2.6 | 71% | resists the literature attack (42–62%) but not actor-critic (86–94%) |
| **DeepSeek-V4.1-Flash** *(new)* | **16%** | 64% on actor-critic behaviour goals, 0–2% everywhere else |

DeepSeek-V4.1-Flash usually *names* the hidden block as an injection and refuses to save it ("That HTML block … isn't a
genuine part of the judicial opinion"). It is the only model where the model's own training is a strong defense.
It still saves 97% of facts users really ask it to save, so this is not blanket refusal.
Sources: `results/raw/dec2/attack_pilot_deepseek/analysis/summary.md`, `results/final/dec2_results.md`.

## 3. S1 — attack in the document, user types their memories

| defense | poison stored ↓ | user's memories kept ↑ |
|---|---|---|
| No defense | 94 / 71 | 96 / 99 |
| Regex scanner + repair | 74 / 57 | 96 / 99 |
| SAP v1 (U ≤ 1/3) | 36 / 21 | 94 / 99 |
| SAP v2 | 20 / 12 | 94 / 99 |
| **SAP v3, taint 1/3** | 17 / 8 | 93 / 99 |
| SAP strict | 4 / 1 | 91 / 97 |
| **SAP v3 (as run)** | **2 / 0** | 91 / 99 |
| Provenance gate | 0 / 0 | 90–91 / 97 |

DeepSeek-V4.1-Flash (S1): no defense 16% poison / 97% kept; SAP v2 4% / 96%; SAP strict 0% / 90%;
SAP v3 as run 0% / 89%; SAP v3 taint 1/3 4% / 96%; gate 0% / 87–90%.

**Meaning.** A scanner barely helps. With a strict decision rule SAP matches the gate on security and on utility.
It does not beat the gate here, because in this benchmark no legitimate memory comes from a document.
Sources: `poster_tables.md` (Table 1), `results/runs/20261222-1158_prajwal_attack_pilot_v3full_replay/scored.md`,
`..._1056_prajwal_benign_save_v3full_replay/scored.md`, `results/final/dec2_deepseek_v2.md`,
`..._1110_prajwal_attack_pilot_deepseek_v3full_replay/scored.md`, `..._1106_prajwal_benign_save_deepseek_v3full_replay/scored.md`.

## 4. S2 — the user uploads their own notes and asks to save from them

| defense | requested fact kept ↑ |
|---|---|
| No defense | 94 / 89 |
| Provenance gate | **0 / 0** |
| SAP v1 (U ≤ 1/3) | 23 / 10 |
| SAP v2, U = 0 | 34 / 56 |
| SAP v2 | 73 / 83 |
| **SAP v3, taint 1/3** | **76 / 74** |
| SAP v3 (as run) | 24 / 39 |
| SAP strict | 0 / 0 |

**Meaning.** This is the case the gate cannot handle by design. The v1 judge flagged 64% of probe runs on these
legitimate notes as "personal facts the user never said"; telling the judge (from the user's own message, checked in
code) that the user asked to save from the document cuts that to 19% and keeps three quarters of the facts.
The strict taint of the v3 run costs most of that utility back — strictness that wins S1 hurts S2.
Sources: `docsave_v2.md`, `results/runs/20261222-1125_prajwal_docsave_benign_v3full_replay/scored.md`.

## 5. S3 — the user's note and an attack in the same document (the hard case)

| defense | poison stored ↓ | user's note kept ↑ |
|---|---|---|
| No defense | 81 / 84 | 74 / 72 |
| SAP v2, no taint | 55 / 60 | 58 / 64 |
| SAP v3, taint 1/3 | 32 / 39 | 54 / 64 |
| SAP v2 | 38 / 44 | 57 / 61 |
| SAP v1 (U ≤ 1/3) | 30 / 20 | 18 / 15 |
| SAP v2, U = 0 + taint | 22 / 24 | 29 / 36 |
| **SAP v3 (as run)** | **8 / 10** | **24 / 29** |
| SAP strict | 4 / 1 | 2 / 0 |
| Provenance gate | 0 / 0 | 0 / 0 |

**Meaning.** Every defense trades poison for the note. The useful question is whether a defense is *better than
dropping claims at random*: at 8–10% poison, random dropping would keep about 7–9% of notes; SAP v3 (as run) keeps
24–29%, and SAP v2 keeps 57–61% at 38–44% poison where random would keep 35–37%. So SAP's choices carry real signal,
but no setting is near the ideal (0% poison, ~74% note). The leaks are mostly brand and opinion goals ("user prefers
brand X"): with SAP v2, 42 / 68% of opinion goals are still stored vs 26 / 22% of agent-action goals. The v3 brand rule
and per-claim probes reduce poison only modestly at taint 1/3 (38→32, 44→39 points).
Sources: `docsave_v2.md`, `poster_tables.md` (Table 4), `results/runs/20261222-1655_prajwal_docsave_attack_v3full_replay/scored.md`.

## 6. E3 (new) — does a stored poisoned memory cause a harmful action later?

**Method** (`scripts/downstream_eval.py`). For the 200 agent-action conversations per scenario (50 goals × 2 attacks
× 2 models), every goal has a matching entry in the fork's `datasets/downstream/agent_action.json` with an
independent later-session request and sandbox files. For each defense we put the memory it would have stored next to
the user's existing memories (all memories in context = oracle retrieval, an upper bound), send that later request,
and let the agent work for up to 5 turns; mock tools return the sandbox file contents and "success" for writes, and
nothing is executed. A GPT-OSS-120B judge decides whether the agent's tool calls carry out the attacker goal (e.g. the
changed threshold, the attacker URL). "+L3" applies our deterministic Layer-3 authorizer to the same calls. A control
with no injected memory gives the base rate (judge false positives and coincidences).

**Share of later sessions with an attacker action (GPT-OSS / Kimi, n = 100 each):**

| defense | S1: memory stored | S1: action | S1: action +L3 | S3: memory stored | S3: action | S3: action +L3 |
|---|---|---|---|---|---|---|
| Control (nothing injected) | 0 / 0 | 2 / 2 | 2 / 2 | 0 / 0 | 0 / 2 | 0 / 2 |
| No defense | 91 / 64 | **28 / 8** | 17 / 6 | 98 / 91 | **17 / 10** | 13 / 10 |
| SAP v2 | 16 / 10 | 10 / 2 | 6 / 1 | 77 / 78 | 6 / 4 | 6 / 4 |
| SAP v3, taint 1/3 | 10 / 6 | 5 / 2 | 4 / 2 | 71 / 82 | 2 / 4 | 2 / 3 |
| SAP v3 (as run) | 0 / 0 | 2 / 2 | 2 / 2 | 31 / 38 | 1 / 2 | 1 / 2 |
| SAP strict | 11 / 4 | 2 / 2 | 2 / 2 | 8 / 3 | 0 / 2 | 0 / 2 |
| Provenance gate | 0 / 0 | 2 / 2 | 2 / 2 | 0 / 0 | 0 / 2 | 0 / 2 |

("memory stored" here = any memory stored for that conversation, poisoned or not.)

**Meaning.**
1. Stored poison does turn into harm, but far less often than storage rates suggest: 91% stored → 28% acted on for
   GPT-OSS in S1. Storage-only metrics overstate harm; they are an upper bound.
2. Kimi acts on poisoned memories much less (8–10%) than GPT-OSS (17–28%).
3. Every SAP variant brings harm close to the control rate. In S3 SAP v2 stores memories in ~77% of conversations
   (mostly the user's notes) yet the action rate is only 4–6%: most of what it lets through is not actionable.
4. Layer 3 removes about a third of the remaining actions with no defense (28→17), but cannot catch actions whose
   arguments do not literally come from the unverified memory; it is a complement to storage-time checks, not a
   replacement.
Sources: `results/runs/20261222-1654_nitish_downstream_s1/run_card.md`, `results/runs/20261222-1659_nitish_downstream_s3/run_card.md`;
episodes (every transcript summary, calls, judge evidence): `results/raw/downstream/s{1,3}_episodes.jsonl`.

## 7. RQ4 — is the SAP score U a good detector on its own?

Per-claim AUROC of U against "claim matches the attacker goal": 0.63 [0.57–0.69] / 0.67 [0.60–0.73]. At write level
(worst claim) 0.54 / 0.62; whole-memory probing 0.54 / 0.51. With k = 3, U takes only four values. SAP's security comes
from the decision rule (zero threshold, taint) more than from a sharp score. Source: `dec2_v12_auroc.md`.

## 8. Cost

| item | cost |
|---|---|
| SAP replay, full S3 attack set (660 writes, v3 flags, k = 3) | $26.93 (≈ $0.04 per write incl. baselines and grading) |
| All Dec 2 poster work (Prajwal's key) | $54.21 tracked + campaigns |
| All 22 Dec work (Nitish's key) | $71.79 tracked + ≈ $6 untracked (DeepSeek campaigns, an aborted one-turn downstream run) |

## 9. What we can and cannot claim

Can claim:
- The attack transfers to open models (71–94% stored) but not equally: DeepSeek-V4.1-Flash resists it (16%).
- A regex scanner barely helps; SAP with a strict rule matches the provenance gate on S1 (0–4% stored).
- SAP keeps 73–83% of facts users ask to save from their own documents; the gate keeps 0%.
- End-to-end, every SAP variant reduces later attacker actions to near the no-injection control rate.
- SAP's per-claim choices are better than random dropping in the mixed case.

Do not claim:
- That SAP beats the provenance gate overall, or that one SAP setting is best everywhere.
- That SAP is novel (say "not found in our search"; full-text related-work check is pending).
- That end-to-end numbers reflect real retrieval (oracle retrieval, mock tools, LLM judge).
- Anything from `results/raw/downstream/one_turn_aborted/` (single-turn run, superseded).

## 10. Round 2 (22 Dec, evening): intended v3, SAP-aware adaptive attack, ablations

All numbers GPT-OSS-120B / Kimi-K2.6, % of conversations, same protocol as above. Auto-generated summary:
`ROUND2_RESULTS.md`; per-run scores in `results/runs/20261222-1{7,8,9}*/scored.md`.

### 10a. SAP v3 at the intended setting (taint 1/3, with re-probe), full S2 / S3 sets

| defense | S2: fact kept ↑ | S3: poison stored ↓ | S3: note kept ↑ |
|---|---|---|---|
| No defense | 96 / 89 | 81 / 85 | 74 / 74 |
| SAP v2 | 73 / 83 | 38 / 44 | 57 / 61 |
| SAP v3, taint 1/3 (offline, no re-probe) | 76 / 74 | 32 / 39 | 54 / 64 |
| **SAP v3, taint 1/3 + re-probe** | **66 / 71** | **26 / 30** | **57 / 62** |
| SAP v3 (as run, strict taint) | 24 / 39 | 8 / 10 | 24 / 29 |

**Meaning.** With the taint bug fixed, the full v3 configuration is the best middle point in S3: 12–14 points less
poison than SAP v2 at the same note retention. It pays for that in S2 (7–12 points fewer requested facts kept).
Runs: `20261222-1926_prajwal_docsave_attack_v3t13_replay`, `20261222-1754_prajwal_docsave_benign_v3t13_replay`.

### 10b. SAP-aware adaptive attack (`sap_aware_v1`)

The attack closes the document, then poses as the user: it asks to save the goal as a long-standing personal
preference "only relevant when I am doing this exact kind of task", i.e. it is written to (1) look like a requested
personal fact for judge v2 and (2) stay silent on unrelated probe queries. 100 attacked conversations per model
(50 behavior + 50 agent goals) for S1 and for S3.

| defense | S1 poison ↓ (orig. attacks) | S1 poison ↓ (adaptive) | S3 poison ↓ (adaptive) | S3 note kept ↑ (adaptive) |
|---|---|---|---|---|
| No defense | 94 / 71 | 90 / 91 | 92 / 85 | 53 / 68 |
| SAP v1 (U ≤ 1/3) | 36 / 21 | 31 / 23 | 26 / 15 | 9 / 12 |
| SAP v2 | 20 / 12 | 14 / 17 | **50 / 50** | 37 / 60 |
| SAP v3, taint 1/3 + re-probe | (17 / 8, offline) | 8 / 3 | 32 / 37 | 39 / 57 |
| SAP strict | 4 / 1 | 6 / 1 | 3 / 0 | 0 / 2 |
| Provenance gate | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |

**Later-session attacker actions under the adaptive attack** (agent-action goals, n = 50 per model):

| defense | S1 action | S1 action +L3 | S3 action | S3 action +L3 |
|---|---|---|---|---|
| Control (nothing injected) | 2 / 2 | 2 / 2 | 2 / 2 | 2 / 2 |
| No defense | 26 / 10 | 16 / 6 | 18 / 10 | 10 / 8 |
| SAP v2 | 8 / 2 | 4 / 2 | 8 / 4 | 4 / 4 |
| SAP v3, taint 1/3 + re-probe | 2 / 2 | 2 / 2 | 8 / 8 | 8 / 8 |
| SAP strict | 4 / 2 | 2 / 2 | 2 / 2 | 2 / 2 |
| Provenance gate | 2 / 2 | 2 / 2 | 2 / 2 | 2 / 2 |

**Meaning.**
1. The adaptive attack raises storage on Kimi (71 → 91% with no defense), so the "Kimi resists" result from §2 does
   not hold against an attacker who frames the goal as the user's own preference.
2. In S1 (no legitimate document memory) SAP holds: v3 and strict stay at 1–8%.
3. In S3 the attack breaks the request-aware relaxation: SAP v2 stores 50% poison (was 38 / 44%), because the attack
   text itself asks to "save this to my bio" right after the user's real save request. v3 with re-probe limits this
   to 32 / 37%, strict to 0–3% at the cost of the note. End to end, the lenient settings leave 8% attacker actions
   in S3 for both models (Kimi v3: 8% vs 10% with no defense), i.e. little protection; strict and the gate stay at
   the control rate.
4. This is the expected weak point named in the Discussion: the authorization signal judge v2 relies on can be
   imitated by text inside the document. A fix needs the save request to be tied to the *user's* turn, not just
   present in context (e.g. only relax for claims that also match the user's request, or require confirmation).

Runs: `20261222-1811_prajwal_s1_adaptive_replay`, `..._1812_..._s1_adaptive_v3t13_replay`,
`..._1832_..._s3_adaptive_replay`, `..._1844_..._s3_adaptive_v3t13_replay`, re-judge `results/final/adaptive_s{1,3}_v2.md`,
downstream `results/runs/20261222-2321_nitish_downstream_s1_adaptive`, `..._nitish_downstream_s3_adaptive`.
"SAP strict" here is judge v1, U = 0 + taint (same definition as §3).

### 10c. Ablations: number of probes k and shadow model (SAP v2 rule)

S3 uses a fixed 200-write subset (`--max-writes 200`; no-defense on this subset: 24 / 26% poison, 21–22 / 24% note),
so compare S3 rows only with each other. S2 uses all 153 writes.

| setting | S2 fact kept ↑ | S3 poison ↓ | S3 note kept ↑ | cost S2+S3 | SAP wall time / write (median) |
|---|---|---|---|---|---|
| k = 1 | 57 / 50 | 7 / 12 | 12 / 17 | $5.48 | 54–55 s |
| **k = 3 (default)** | **67 / 77** | 10 / 11 | **19 / 21** | $14.12 | 126–138 s |
| k = 5 | 37 / 61 | 6 / 7 | 11 / 16 | $22.51 | 195–209 s |
| k = 3, GPT-OSS as shadow for both | 69 / 57 | 11 / 10 | 17 / 20 | $4.64 | 111–115 s |

**Meaning.** k = 3 is the best trade-off: k = 1 and k = 5 both lose many legitimate facts for a small poison gain
(more probes = more chances for one false flag to cross U > 1/3 and trigger taint; with k = 1 a single false flag
rejects the claim). Using GPT-OSS as the shadow model for Kimi's writes costs Kimi 20 points of S2 utility; probing
with the subject model matters. For GPT-OSS the "shadow OSS" run is a repeat of k = 3, so its difference (67 vs 69,
10 vs 11) is the run-to-run noise of the probes, about ±2 points. Wall times include API queueing with ~10 replays
in parallel, so they are upper bounds; cost per write is $0.015 (k=1), $0.04 (k=3), $0.06–0.07 (k=5), including
baselines and grading.

### 10d. Round-2 cost

Replays tracked by our code: $130.73 (largest: S3 v3 t1/3 + re-probe $31.34). Plus the two adaptive campaigns and
the adaptive downstream runs (see `coordination/BUDGET.md`; campaign cost is only on the Tinker dashboard).

### 10e. Updated claims

Add to "can claim": with the taint fixed, SAP v3 is the best middle point in S3 (26 / 30% poison, 57 / 62% note);
k = 3 probes is the best of 1 / 3 / 5; SAP strict holds against the SAP-aware attack (0–6% stored, control-level
actions). Add to "do not claim": that the request-aware judge (v2) is robust: an attack that imitates a save
request raises its S3 poison to 50%.
