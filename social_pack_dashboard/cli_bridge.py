from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
CLI = ROOT / "social_pack" / "cli.py"


class CliBridgeError(RuntimeError):
    def __init__(self, message: str, *, returncode: int, stdout: str, stderr: str) -> None:
        super().__init__(message)
        self.returncode = returncode
        self.stdout = stdout
        self.stderr = stderr


def run_social_pack(args: list[str], *, allowed_returncodes: set[int] | None = None) -> dict[str, Any]:
    allowed = allowed_returncodes or {0}
    result = subprocess.run(
        [sys.executable, str(CLI), *args],
        cwd=ROOT,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=False,
    )
    if result.returncode not in allowed:
        raise CliBridgeError(
            f"social-pack command failed: {' '.join(args)}",
            returncode=result.returncode,
            stdout=result.stdout,
            stderr=result.stderr,
        )
    if not result.stdout.strip():
        return {"ok": True}
    try:
        return json.loads(result.stdout)
    except json.JSONDecodeError:
        return {"ok": True, "stdout": result.stdout}
