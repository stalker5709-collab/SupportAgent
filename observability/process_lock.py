"""One pid file per long-running observability process."""
from __future__ import annotations

import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LOG_DIR = ROOT / "logs"


def pid_path(name: str) -> Path:
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    return LOG_DIR / f"{name}.pid"


def read_pid(name: str) -> int | None:
    path = pid_path(name)
    if not path.exists():
        return None
    text = path.read_text(encoding="utf-8").strip()
    if not text.isdigit():
        path.unlink(missing_ok=True)
        return None
    return int(text)


def alive(pid: int) -> bool:
    if pid <= 0:
        return False
    completed = subprocess.run(
        ["tasklist", "/FI", f"PID eq {pid}", "/NH"],
        capture_output=True,
        text=True,
        check=False,
    )
    return str(pid) in completed.stdout


def write_pid(name: str) -> None:
    import os
    pid_path(name).write_text(str(os.getpid()), encoding="utf-8")


def clear_pid(name: str) -> None:
    pid_path(name).unlink(missing_ok=True)


def stop(name: str) -> int:
    pid = read_pid(name)
    if pid is None:
        print(f"{name}: pid file is absent")
        return 0
    if not alive(pid):
        clear_pid(name)
        print(f"{name}: stale pid {pid} removed")
        return 0
    subprocess.run(["taskkill", "/PID", str(pid), "/T", "/F"], check=False)
    clear_pid(name)
    print(f"{name}: stopped pid {pid}")
    return 0


def refuse_if_running(name: str) -> bool:
    pid = read_pid(name)
    if pid is None:
        return False
    if not alive(pid):
        clear_pid(name)
        return False
    print(f"{name} is already running as pid {pid}. Stop it with --stop.")
    return True
