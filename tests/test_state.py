from __future__ import annotations

import json
import os
import select
import shutil
import signal
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import pytest

from problem import evaluate_solution


TEST_ROOT = Path(__file__).resolve().parent
SOLVER = Path("/app/submission/solve.py")
RESULTS = {}
RESULTS_PATH = Path("/logs/verifier/results.json")
if not SOLVER.exists():
    SOLVER = TEST_ROOT.parent / "solution" / "solve.py"


def _run_submission(instance: dict) -> dict:
    limit = float(instance.get("time_out_sec", instance.get("time_limit_sec", 120.0)))
    overhead_limit = 30.0
    status_read, status_write = os.pipe()
    command = [
        sys.executable,
        str(TEST_ROOT / "execute_solver.py"),
        "--solver",
        str(SOLVER),
        "--instance-stdin",
        "--status-fd", str(status_write),
    ]
    if shutil.which("setpriv") and os.name == "posix":
        command = [
            "setpriv", "--reuid", "nobody", "--regid", "nogroup",
            "--clear-groups", "--no-new-privs", *command,
        ]
    if sys.platform == "linux" and shutil.which("prlimit"):
        # Reserve memory for the trusted parent inside the 4-GiB verifier.
        command = ["prlimit", "--as=3221225472", "--", *command]
    def failure(message, elapsed=0.0):
        return {
            "feasible": False, "error": message, "total_cost": None,
            "time": elapsed, "time_limit_sec": limit,
        }

    elapsed = 0.0
    # Only this instance is passed on an already-open anonymous stdin file.
    # Each call gets a fresh working/cache directory, removed with its children.
    try:
        with tempfile.TemporaryDirectory(prefix="food-worker-") as directory, tempfile.TemporaryFile(mode="w+") as source:
            os.chmod(directory, 0o777)
            json.dump(instance, source)
            source.write("\n")
            source.seek(0)
            env = dict(os.environ, TMPDIR=directory, HOME=directory, MPLCONFIGDIR=directory,
                       XDG_CACHE_HOME=directory)
            process = subprocess.Popen(
                command, stdin=source, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                text=True, pass_fds=(status_write,), start_new_session=True,
                cwd=directory, env=env,
            )
            os.close(status_write)
            status_write = None
            try:
                # Startup, imports and input parsing have their own bounded allowance.
                ready = select.select([status_read], [], [], overhead_limit)[0]
                if not ready:
                    return failure("worker startup time limit exceeded")
                marker = os.read(status_read, 1)
                if marker == b"R":
                    started = time.monotonic()
                    done = select.select([status_read], [], [], limit)[0]
                    elapsed = time.monotonic() - started
                    if not done:
                        return failure("time limit exceeded", elapsed)
                    if os.read(status_read, 1) != b"D":
                        return failure("solver worker exited during solve", elapsed)
                # Serialization and shutdown also have a separate allowance.
                try:
                    stdout, _stderr = process.communicate(timeout=overhead_limit)
                except subprocess.TimeoutExpired:
                    return failure("worker output time limit exceeded", elapsed)
                if process.returncode != 0:
                    return failure(f"solver worker exited with code {process.returncode}", elapsed)
            finally:
                # Terminate solver descendants too, including after normal completion.
                try:
                    os.killpg(process.pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
                except PermissionError:
                    # macOS can report EPERM for an already-exited group.
                    if process.poll() is None:
                        raise
                process.communicate()
    finally:
        os.close(status_read)
        if status_write is not None:
            os.close(status_write)

    lines = [line for line in stdout.splitlines() if line.strip()]
    if not lines:
        return failure("solver emitted no result", elapsed)
    try:
        worker = json.loads(lines[-1])
    except (ValueError, TypeError):
        return failure("solver emitted malformed output", elapsed)
    if not isinstance(worker, dict):
        return failure("solver emitted malformed output", elapsed)
    if not worker.get("ok"):
        return failure(worker.get("error", "solver failed"), elapsed)
    try:
        checked = evaluate_solution(instance, worker.get("solution"))
    except (TypeError, ValueError, KeyError, IndexError, OverflowError):
        return failure("solver returned malformed routes", elapsed)
    checked.update({
        "time": elapsed,
        "time_limit_sec": limit,
    })
    return checked


def test_solver_contract_and_small_instance():
    instance = {
        "name": "smoke", "K": 1,
        "RIDERS": [["CAR", 10.0, 10, 1.0, 5.0, 0.0, 1]],
        "ORDERS": [[0, 0, 0.0, 0.0, 0.0, 0.0, 0, 1, 100]],
        "DIST": [[0, 10], [10, 0]], "time_out_sec": 5,
    }
    result = _run_submission(instance)
    assert isinstance(result, dict)


@pytest.mark.parametrize(
    "instance_path", sorted((TEST_ROOT / "instances").glob("*.json")),
    ids=lambda path: path.stem,
)
def test_hidden_instance_is_feasible(instance_path: Path):
    instance = json.loads(instance_path.read_text())
    result = _run_submission(instance)
    RESULTS[instance.get("name", instance_path.stem)] = result
    assert isinstance(result, dict)


@pytest.fixture(scope="session", autouse=True)
def _persist_results():
    """Expose only verifier-produced results to the trusted reward step."""
    yield
    if RESULTS_PATH.parent.exists():
        RESULTS_PATH.write_text(json.dumps(RESULTS, sort_keys=True), encoding="utf-8")


def test_structure_and_coverage_checks():
    instance = {
        "K": 1, "RIDERS": [["CAR", 10, 10, 1, 5, 0, 1]],
        "ORDERS": [[0, 0, 0, 0, 0, 0, 0, 1, 100]],
        "DIST": [[0, 10], [10, 0]],
    }
    assert evaluate_solution(instance, "not-a-route")["error"] == "solution must be a list"
    assert evaluate_solution(instance, [["CAR", [0], []]])["error"] == "pickup/delivery orders do not match"


def test_capacity_and_deadline_checks():
    instance = {
        "K": 1, "RIDERS": [["CAR", 10, 1, 1, 5, 0, 1]],
        "ORDERS": [[0, 0, 0, 0, 0, 0, 0, 2, 100]],
        "DIST": [[0, 10], [10, 0]],
    }
    route = [["CAR", [0], [0]]]
    assert evaluate_solution(instance, route)["error"] == "capacity exceeded"
    instance["RIDERS"][0][2] = 2
    instance["ORDERS"][0][8] = 0
    assert evaluate_solution(instance, route)["error"] == "deadline missed for order 0"
