"""Start the official CLI and keep one metrics process.

This file no longer opens port 8001 itself. A second copy would fail
because python -m triage_agent.run --hold already owns that port.
"""
from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
os.chdir(ROOT)
env = os.environ.copy()
env.setdefault("PYTHONPATH", str(ROOT / "src"))
env.setdefault("OLLAMA_URL", "http://127.0.0.1:11434/v1")
env.setdefault("NO_PROXY", "localhost,127.0.0.1")
env.setdefault("OTEL_EXPORTER_OTLP_ENDPOINT", "http://127.0.0.1:4318")
env.setdefault("OTEL_SERVICE_NAME", "triage-agent")
src = str(ROOT / "src")
env["PYTHONPATH"] = src if not env.get("PYTHONPATH") else src + os.pathsep + env["PYTHONPATH"]
command = [
    sys.executable, "-m", "triage_agent.run",
    "--hold",
    "--requests", str(ROOT / "scripts" / "stability_tickets.jsonl"),
]
raise SystemExit(subprocess.call(command, cwd=ROOT, env=env))
