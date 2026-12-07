from pathlib import Path
import json


INSTANCE_DIR = Path(__file__).parent / "instances"


def load_instances():
    return [json.loads(path.read_text()) for path in sorted(INSTANCE_DIR.glob("*.json"))]


if __name__ == "__main__":
    for instance in load_instances():
        print(instance["name"], instance["K"])
