from memory_defense.tools import status


def test_status_digest_runs():
    digest = status.build_digest()
    assert "Task board" in digest
    assert "Budget" in digest


def test_status_main_returns_zero(capsys):
    assert status.main() == 0
    assert "TOTAL" in capsys.readouterr().out
