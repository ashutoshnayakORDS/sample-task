"""Run an untrusted submission once and emit one machine-readable result."""
from __future__ import annotations

import argparse
import importlib.util
import json
import os
import signal
from pathlib import Path


def _timeout(_signum, _frame):
    raise TimeoutError("time limit exceeded")

def _load_solver(path: str):
    spec = importlib.util.spec_from_file_location("candidate_solver", path)
    if spec is None or spec.loader is None:
        raise ImportError(f"cannot load solver: {path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    solve = getattr(module, "solve", None)
    if not callable(solve):
        raise AttributeError("solver must define solve(instances, time_limit_sec)")
    return solve


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--solver", default="/app/submission/solve.py")
    parser.add_argument("--instance", type=Path)
    parser.add_argument("--instance-json")
    parser.add_argument("--instance-stdin", action="store_true")
    parser.add_argument("--status-fd", type=int)
    args = parser.parse_args()
    sources = [bool(args.instance), bool(args.instance_json), args.instance_stdin]
    if sum(sources) != 1:
        raise SystemExit("provide exactly one instance source")
    if args.instance:
        payload = args.instance.read_text()
    elif args.instance_json:
        payload = args.instance_json
    else:
        payload = input()
    instance = json.loads(payload)
    # The verifier supplies the published limit in the instance. Keep this
    # worker independent from validation so candidate code cannot alter it.
    try:
        solve = _load_solver(args.solver)
        limit = float(instance.get("time_out_sec", instance.get("time_limit_sec", 120.0)))
        if args.status_fd is not None:
            os.write(args.status_fd, b"R")
        signal.signal(signal.SIGALRM, _timeout)
        signal.setitimer(signal.ITIMER_REAL, limit)
        try:
            solution = solve(instance, limit)
        finally:
            signal.setitimer(signal.ITIMER_REAL, 0)
            if args.status_fd is not None:
                os.write(args.status_fd, b"D")
        # Serialization belongs inside the failure boundary as well.
        output = json.dumps({"ok": True, "solution": solution}, allow_nan=False)
    except BaseException as exc:
        output = json.dumps({"ok": False, "error": f"solver failed: {type(exc).__name__}", "solution": None})
    print(output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
