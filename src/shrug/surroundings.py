"""The conditions of a run, read where the tests run, before the first test. A fixed list, no free text."""

from __future__ import annotations

import os
import re
import subprocess
import time
from pathlib import Path


def conditions() -> dict[str, str]:
    seed = os.environ.get("PYTHONHASHSEED", "")
    return {
        "tz": time.strftime("%z"),
        "hash_seed": seed if seed.isdigit() else "random",
        "clock": clock_offset(),
        "load": load_level(),
        "ports": port_range(),
    }


def load_level() -> str:
    """How busy the machine is before the run: low under 30% of the CPU, high over 70%."""
    try:
        share = os.getloadavg()[0] / (os.cpu_count() or 1)
    except OSError:
        return ""
    return "low" if share < 0.3 else "high" if share > 0.7 else "medium"


def port_range() -> str:
    """The range from which the system hands out free ports, for example 32768-60999."""
    linux = Path("/proc/sys/net/ipv4/ip_local_port_range")
    try:
        if linux.exists():
            return "-".join(linux.read_text("ascii").split())
        ends = [f"net.inet.ip.portrange.{e}" for e in ("first", "last")]
        p = subprocess.run(["sysctl", "-n", *ends], capture_output=True, text=True, timeout=5)
        return "-".join(p.stdout.split())
    except (OSError, subprocess.SubprocessError):
        return ""


def clock_offset() -> str:
    """Set by libfaketime, the usual way to give one process another clock. Only a plain offset is kept."""
    value = os.environ.get("FAKETIME", "")
    return value if re.fullmatch(r"[+-]\d+[smhdy]?", value) else "some" if value else "none"
