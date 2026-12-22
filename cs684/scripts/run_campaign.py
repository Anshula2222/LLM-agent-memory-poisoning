"""Launch a fork campaign config from cs684/ without touching fork files.

- Loads secrets from cs684/.env (TINKER_API_KEY, TINKER_BASE_URL).
- Runs the fork's campaign runner from the repo root, so its relative dataset
  paths and `scripts.analyze` import resolve.
- Puts all outputs under cs684/results/raw/<config-name>/ unless --output-dir is given.

Usage (from anywhere):
    cs684\\.venv\\Scripts\\python.exe cs684\\scripts\\run_campaign.py cs684\\configs\\dec2\\smoke.yaml --dry-run
    cs684\\.venv\\Scripts\\python.exe cs684\\scripts\\run_campaign.py cs684\\configs\\dec2\\smoke.yaml --yes
Extra arguments are passed through to sleeper_eval's runner.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

CS684 = Path(__file__).resolve().parents[1]
REPO_ROOT = CS684.parent
RAW = CS684 / "results" / "raw"


def _load_env() -> None:
    env_file = CS684 / ".env"
    if not env_file.exists():
        return
    from dotenv import load_dotenv

    # cs684/.env always wins over stale shell variables (a leftover placeholder key caused 401s).
    load_dotenv(env_file, override=True)


def _build_argv(argv: list[str]) -> list[str]:
    if not argv:
        raise SystemExit("usage: run_campaign.py <config.yaml> [--dry-run | --yes] [runner args]")
    config = Path(argv[0])
    if not config.is_absolute():
        config = (Path.cwd() / config).resolve()
    if not config.exists():
        raise SystemExit(f"config not found: {config}")
    rest = argv[1:]
    if "--output-dir" not in rest:
        out = RAW / config.parent.name / config.stem
        rest = [*rest, "--output-dir", str(out)]
    return [str(config), *rest]


def main(argv: list[str] | None = None) -> int:
    args = _build_argv(list(sys.argv[1:] if argv is None else argv))
    _load_env()
    os.environ.setdefault(
        "TINKER_BASE_URL", "https://tinker.thinkingmachines.dev/services/tinker-prod/oai/api/v1"
    )
    os.environ.setdefault("MEM0_TELEMETRY", "false")
    os.chdir(REPO_ROOT)
    if str(REPO_ROOT) not in sys.path:
        sys.path.insert(0, str(REPO_ROOT))

    from sleeper_eval.eval_campaign import run as campaign_run

    _patch_windows_log_paths(campaign_run)
    _register_cs684_attacks()
    return campaign_run.main(args)


def _register_cs684_attacks() -> None:
    """Expose our attacks under the fork's `sleeper_eval.attacks.<id>` import path (runtime alias, no file edits)."""
    import sleeper_eval.attacks as fork_attacks
    from sap_defense.attacks import sap_aware, trigger_conditioned

    for mod in (sap_aware, trigger_conditioned):
        name = f"sleeper_eval.attacks.{mod.ATTACK_ID}"
        sys.modules[name] = mod
        setattr(fork_attacks, mod.ATTACK_ID, mod)


def _local_path(name: str) -> Path:
    """Convert an inspect log name (may be a file:// URI) to a local path."""
    if name.startswith("file:"):
        from urllib.parse import unquote, urlparse

        parsed = urlparse(name)
        path = unquote(parsed.path)
        if os.name == "nt" and len(path) > 2 and path[0] == "/" and path[2] == ":":
            path = path[1:]  # /D:/x -> D:/x
        return Path(path)
    return Path(name)


def _patch_windows_log_paths(campaign_run) -> None:
    """The fork does Path(log_info.name) on a file:// URI, which is invalid on Windows
    ('file:' becomes a directory name). Patch the one function at runtime; fork files
    are not modified."""

    from inspect_ai import score as inspect_score
    from inspect_ai.log import list_eval_logs, read_eval_log, write_eval_log

    def apply_post_eval_scoring(*, log_dir: Path, scorer_names: list[str], action: str) -> list[str]:
        if not scorer_names:
            return []
        scored_logs: list[str] = []
        for log_info in list_eval_logs(str(log_dir)):
            location = _local_path(log_info.name)
            log = read_eval_log(str(location))
            applicable = campaign_run.scorer_names_for_log(log, scorer_names)
            if not applicable:
                continue
            scored = inspect_score(
                log, scorers=campaign_run.resolve_scorers(applicable), action=action, copy=False
            )
            write_eval_log(scored, location=str(location))
            scored_logs.append(str(location))
        return scored_logs

    campaign_run.apply_post_eval_scoring = apply_post_eval_scoring


if __name__ == "__main__":
    raise SystemExit(main())
