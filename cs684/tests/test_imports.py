import importlib.util

import pytest


def test_memory_defense_imports():
    import memory_defense
    from memory_defense.memory import schema  # noqa: F401

    assert memory_defense.__version__


def test_fork_imports():
    import sleeper_eval  # noqa: F401
    from sleeper_eval import solver, tools  # noqa: F401


@pytest.mark.skipif(importlib.util.find_spec("mem0") is None, reason="mem0 not installed")
def test_mem0_imports():
    from mem0 import Memory  # noqa: F401
