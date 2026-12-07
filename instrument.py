"""Small local smoke-test entry point for the food-delivery task."""

from pathlib import Path
import subprocess
import sys


if __name__ == "__main__":
    root = Path(__file__).parent
    instance = root / "environment" / "workspace" / "instances" / "STAGE2_TEST_3.json"
    subprocess.run([str(root / "solution" / "solve.sh"), str(instance), "60"], check=True)
