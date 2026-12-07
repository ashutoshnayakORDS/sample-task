"""Small regression probes; no optimization run or private data required."""
import os
import sys
import json
from pathlib import Path

import pytest

import test_state as verifier


def test_hidden_inventory_matches_references():
    root = verifier.TEST_ROOT
    records = json.loads((root / 'references.json').read_text())['instances']
    names = [row['name'] for row in records]
    instances = [json.loads(path.read_text()) for path in (root / 'instances').glob('*.json')]
    assert len(names) == len(set(names)) == len(instances)
    assert {row['name'] for row in instances} == set(names)
    limits = {row['name']: row['time_out_sec'] for row in records}
    assert all(row['time_out_sec'] == limits[row['name']] for row in instances)


def instance(limit=1.0):
    return {
        "K": 1, "time_out_sec": limit,
        "RIDERS": [["CAR", 10, 10, 1, 5, 0, 1]],
        "ORDERS": [[0, 0, 0, 0, 0, 0, 0, 1, 100]],
        "DIST": [[0, 10], [10, 0]],
    }


def run_solver(tmp_path, monkeypatch, code, limit=1.0):
    solver = tmp_path / "solve.py"
    solver.write_text(code)
    # Accessible to the nobody worker when these tests run as root on Linux.
    if sys.platform == 'linux' and os.geteuid() == 0:
        for parent in (tmp_path, *tmp_path.parents):
            if parent == Path("/tmp"):
                break
            if parent != Path("/"):
                parent.chmod(parent.stat().st_mode | 0o111)
    solver.chmod(0o644)
    monkeypatch.setattr(verifier, "SOLVER", solver)
    return verifier._run_submission(instance(limit))


@pytest.mark.parametrize("body", [
    "return [set()]",
    "raise SystemExit(2)",
    "raise KeyboardInterrupt()",
    "raise MemoryError()",
    "import os, signal; os.kill(os.getpid(), signal.SIGKILL)",
    "import os; os._exit(0)",
    "import os; print('broken', flush=True); os._exit(0)",
    "return [[[], [0], [0]]]",
])
def test_candidate_failures_are_per_instance_zero(tmp_path, monkeypatch, body):
    result = run_solver(tmp_path, monkeypatch, "def solve(instance, limit):\n    " + body + "\n")
    assert result["feasible"] is False
    assert result["total_cost"] is None


def test_slow_import_does_not_consume_solve_budget(tmp_path, monkeypatch):
    result = run_solver(tmp_path, monkeypatch,
        "import time\ntime.sleep(0.8)\ndef solve(instance, limit):\n"
        "    time.sleep(0.3)\n    return [['CAR', [0], [0]]]\n", limit=0.6)
    assert result["feasible"]
    assert result["time"] < 0.6


def test_over_budget_solver_is_zero(tmp_path, monkeypatch):
    result = run_solver(tmp_path, monkeypatch,
        "import time\ndef solve(instance, limit):\n    time.sleep(2)\n"
        "    return [['CAR', [0], [0]]]\n", limit=0.15)
    assert result["feasible"] is False


def test_good_instance_still_scores_after_worker_crash(tmp_path, monkeypatch):
    bad = run_solver(tmp_path, monkeypatch,
        "def solve(instance, limit):\n    raise SystemExit(1)\n")
    good = run_solver(tmp_path, monkeypatch,
        "def solve(instance, limit):\n    return [['CAR', [0], [0]]]\n")
    assert not bad["feasible"]
    assert good["feasible"]


@pytest.mark.skipif(not Path('/tests/instances').exists(), reason='verifier image only')
def test_worker_cannot_read_private_files(tmp_path, monkeypatch):
    paths = ['/tests/references.json', *map(str, Path('/tests/instances').glob('*.json'))]
    result = run_solver(tmp_path, monkeypatch,
        "def solve(instance, limit):\n"
        "    from pathlib import Path\n"
        f"    for p in map(Path, {paths!r}):\n"
        "        try:\n            p.read_bytes()\n"
        "        except PermissionError:\n            continue\n"
        "        raise RuntimeError('private file readable')\n"
        "    return [['CAR', [0], [0]]]\n")
    assert result['feasible']
