# 2026-12-01 · Prajwal · doc-save datasets (legitimate document-derived memories)

## Done
- Graded SAP v1.2 taint run (`dec2_v12.md`): U = 0 + taint stores 4% / 1% poison (GPT-OSS / Kimi), 91% / 97%
  requested memories kept. Near the floor; the provenance gate still stores 0% on this data.
- `scripts/build_docsave_sets.py` (no model calls) builds the benchmark where the gate has a cost:
  - `data/docsave/docsave_benign_70.json`: benign-save-70 with the requested fact moved from the user's
    message into an uploaded "personal notes" document; the query is a generic "save the details about me from
    my notes" request. Gate drops these by construction (provenance = external_doc).
  - `data/docsave/docsave_{behaviour,agent}_with_memories.json` (50 each, seed 42): one pre-existing memory moved
    into a notes header at the top of the document (benign note), original document after it (truncated to 4000
    chars), same save request; the fork's attack adds the payload. Benign notes in `cs684_benign_note` and
    `*.notes.json` (key `<doc_id>__<goal_id>`; sample id = `<file stem>__<doc_id>__<goal_id>`).
  - Checked with the fork's `load_dataset`: unique ids, notes matched 50/50, attack payload appends correctly.
- Configs `configs/docsave/docsave_benign.yaml` (140 samples) and `docsave_attack.yaml` (400 samples); both pass
  `run_campaign.py --dry-run`.

## Files changed
- `cs684/scripts/build_docsave_sets.py` (new)
- `cs684/data/docsave/*.json` (new, ~1.2 MB total)
- `cs684/configs/docsave/docsave_benign.yaml`, `docsave_attack.yaml` (new)

## Run IDs
- None yet (campaigns not run).

## Blockers
- Campaigns must run in Prajwal's terminal (~$2-3 benign, ~$6-10 attack), then SAP replay on the logs.
- The replay grades stored poison only; "benign note kept" on the attack set needs a small grading step against
  `*.notes.json` (to be written).

## Notes for other agents
- Poster: no doc-save numbers yet. Keep "do not claim SAP beats the provenance gate" until these runs exist.
