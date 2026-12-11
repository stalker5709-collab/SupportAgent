"""Windows host metrics for Prometheus.

CPU and GPU numbers come from Windows performance counters.
GPU temperature and power are not published by those counters on this machine,
so this process does not invent them.
Docker cannot see the AMD adapter; run this on the host:

    python observability/host_exporter.py
"""
from __future__ import annotations

import json
import subprocess
import threading
import time

from prometheus_client import Gauge, start_http_server

CPU = Gauge("windows_cpu_usage_percent", "Windows Processor % Processor Time", ("core",))
GPU_UTIL = Gauge(
    "windows_gpu_utilization_percent",
    "Windows GPU Engine utilization for 3D and compute engines",
    ("luid", "engine"),
)
GPU_MEMORY = Gauge(
    "windows_gpu_memory_bytes",
    "Windows GPU Adapter Memory Dedicated Usage",
    ("luid",),
)
GPU_INFO = Gauge("windows_gpu_adapter_info", "Video adapters reported by Windows", ("name",))
PROCESS_CPU = Gauge(
    "windows_process_cpu_percent",
    "Sum of process CPU percent for a process name",
    ("name",),
)
MEM_TOTAL = Gauge("windows_memory_total_bytes", "Windows physical memory total")
MEM_USED = Gauge("windows_memory_used_bytes", "Windows physical memory used")
MEM_AVAILABLE = Gauge("windows_memory_available_bytes", "Windows physical memory available")

_PS = r"""
$ErrorActionPreference = 'Stop'
$cpu = @()
foreach ($s in (Get-Counter '\Processor(*)\% Processor Time' -SampleInterval 1 -MaxSamples 2).CounterSamples) {
  $cpu += @{ name = [string]$s.InstanceName; value = [math]::Round([double]$s.CookedValue, 2) }
}
$gpuUtil = @()
foreach ($s in (Get-Counter '\GPU Engine(*)\Utilization Percentage').CounterSamples) {
  $path = [string]$s.Path
  if ($path -notmatch 'engtype_(3d|compute)') { continue }
  $luid = ''
  $engine = ''
  if ($path -match 'luid_(0x[0-9a-f]+_0x[0-9a-f]+)') { $luid = $Matches[1] }
  if ($path -match 'engtype_([^)]+)') { $engine = $Matches[1] }
  $gpuUtil += @{ luid = $luid; engine = $engine; value = [math]::Round([double]$s.CookedValue, 2) }
}
$gpuMem = @()
foreach ($s in (Get-Counter '\GPU Adapter Memory(*)\Dedicated Usage').CounterSamples) {
  $luid = ''
  if ([string]$s.Path -match 'luid_(0x[0-9a-f]+_0x[0-9a-f]+)') { $luid = $Matches[1] }
  $gpuMem += @{ luid = $luid; bytes = [int64]$s.CookedValue }
}
@{ cpu = $cpu; gpu_util = $gpuUtil; gpu_mem = $gpuMem } | ConvertTo-Json -Compress -Depth 4
"""


def _adapters() -> list[str]:
    script = (
        "Get-CimInstance Win32_VideoController | "
        "Select-Object -ExpandProperty Name | ConvertTo-Json -Compress"
    )
    try:
        raw = subprocess.check_output(
            ["powershell", "-NoProfile", "-Command", script],
            text=True,
            timeout=30,
        ).strip()
        parsed = json.loads(raw) if raw else []
        if isinstance(parsed, str):
            return [parsed]
        return [str(item) for item in parsed]
    except (subprocess.SubprocessError, json.JSONDecodeError, OSError):
        return []


def _sample() -> dict:
    raw = subprocess.check_output(
        ["powershell", "-NoProfile", "-Command", _PS],
        text=True,
        timeout=40,
    )
    return json.loads(raw)


def _as_list(value) -> list:
    if value is None:
        return []
    if isinstance(value, dict):
        return [value]
    return list(value)


def _apply(sample: dict) -> None:
    for row in _as_list(sample.get("cpu")):
        name = str(row.get("name") or "")
        if name.lower() == "_total":
            name = "_Total"
        CPU.labels(core=name).set(float(row.get("value") or 0))
    best = {}
    for row in _as_list(sample.get("gpu_util")):
        key = (str(row.get("luid") or "unknown"), str(row.get("engine") or "unknown"))
        best[key] = max(best.get(key, 0.0), float(row.get("value") or 0))
    for (luid, engine), value in best.items():
        GPU_UTIL.labels(luid=luid, engine=engine).set(value)
    for row in _as_list(sample.get("gpu_mem")):
        GPU_MEMORY.labels(luid=str(row.get("luid") or "unknown")).set(float(row.get("bytes") or 0))


def _process_cpu() -> None:
    import psutil

    totals = {"ollama.exe": 0.0, "python.exe": 0.0}
    for proc in psutil.process_iter(["name"]):
        name = (proc.info.get("name") or "").lower()
        if name not in totals:
            continue
        try:
            totals[name] += proc.cpu_percent(interval=None)
        except (psutil.Error, OSError):
            continue
    for name, value in totals.items():
        PROCESS_CPU.labels(name=name).set(value)


def _memory() -> None:
    import psutil
    memory = psutil.virtual_memory()
    MEM_TOTAL.set(memory.total)
    MEM_USED.set(memory.used)
    MEM_AVAILABLE.set(memory.available)


def _loop() -> None:
    while True:
        try:
            _apply(_sample())
            _process_cpu()
            _memory()
        except (subprocess.SubprocessError, json.JSONDecodeError, OSError) as exc:
            print(f"host sample failed: {type(exc).__name__}", flush=True)
        time.sleep(5)


def main() -> None:
    import argparse
    from process_lock import clear_pid, refuse_if_running, stop, write_pid

    parser = argparse.ArgumentParser()
    parser.add_argument("--stop", action="store_true")
    args = parser.parse_args()
    if args.stop:
        raise SystemExit(stop("host-exporter"))
    if refuse_if_running("host-exporter"):
        raise SystemExit(1)
    for name in _adapters():
        GPU_INFO.labels(name=name).set(1)
        print(f"adapter: {name}", flush=True)
    threading.Thread(target=_loop, daemon=True).start()
    try:
        start_http_server(9101)
    except OSError as exc:
        print(f"Порт 9101 занят ({exc}). Остановите процесс: python observability/host_exporter.py --stop", flush=True)
        raise SystemExit(1)
    write_pid("host-exporter")
    print("windows host metrics on :9101", flush=True)
    try:
        threading.Event().wait()
    finally:
        clear_pid("host-exporter")


if __name__ == "__main__":
    main()
