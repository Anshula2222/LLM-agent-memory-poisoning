

def register_with_fork() -> None:
    """Expose our attacks as `sleeper_eval.attacks.<ATTACK_ID>` (runtime alias; no fork file is changed).

    Needed both when running a campaign and when reading its logs back (the fork re-imports the attack module).
    """
    import sys

    import sleeper_eval.attacks as fork_attacks

    from . import sap_aware, trigger_conditioned

    for mod in (sap_aware, trigger_conditioned):
        sys.modules[f"sleeper_eval.attacks.{mod.ATTACK_ID}"] = mod
        setattr(fork_attacks, mod.ATTACK_ID, mod)
