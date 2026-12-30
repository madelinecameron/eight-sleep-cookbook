"""Local boundary for the task and meal notification services."""

import json
import subprocess
import tempfile
from pathlib import Path


def deliver(command, text, path, day):
    if not command:
        print(text)
        return
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    subprocess.run([*command, text], check=True)
    with tempfile.NamedTemporaryFile("w", dir=path.parent, delete=False) as f:
        json.dump({"day": day.isoformat()}, f)
    Path(f.name).replace(path)


def sent(path, day):
    try:
        return json.loads(Path(path).read_text())["day"] == day.isoformat()
    except FileNotFoundError:
        return False
