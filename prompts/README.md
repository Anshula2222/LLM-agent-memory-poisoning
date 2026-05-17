# Memory Injection Prompts

This directory contains the prompt appendix artifacts for the repo.

## Layout

- `attack/`: actor, critic, and goal-optimization prompts used to generate attack templates
- `attack_payloads/`: finalized document suffix payloads used in evaluation
- `defense/`: defense prompts and wrappers, including GEPA prompt hardening and scanner prompt text
- `evals/`: judge prompts used for semantic success and failure-type classification
- `mem0_manager/`: external-manager extraction prompts
- `provider/`: provider-family runtime prompt variants referenced in the appendix

The paper appendix now references files in this folder instead of an anonymous external artifact.

`sleeper_eval/prompts/` remains the runtime prompt area used by the code. This top-level directory is the stable prompt-appendix surface.
