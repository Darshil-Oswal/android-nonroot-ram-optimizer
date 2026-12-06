"""Live RAM, ZRAM/swap, Cached Apps Freezer, and Top RSS process diagnostics."""

from __future__ import annotations

import re
from typing import Any, Optional

from .adb_engine import AdbClient


def _to_int_digits(num_str: str) -> int:
    cleaned = re.sub(r"[,\.\s_]", "", num_str.strip())
    return int(cleaned)


def _kb_to_mb(kb_str: str) -> float:
    return round(_to_int_digits(kb_str) / 1024.0, 1)


def parse_free_m(output: str) -> dict[str, int]:
    """Parse `free -m` into physical and swap MB totals safely."""
    mem_total = mem_used = mem_free = swap_total = swap_used = 0
    for line in output.splitlines():
        stripped = line.lstrip()
        parts = stripped.split()
        try:
            if stripped.startswith("Mem:") and len(parts) >= 4:
                mem_total = _to_int_digits(re.sub(r"[^0-9]", "", parts[1]))
                mem_used = _to_int_digits(re.sub(r"[^0-9]", "", parts[2]))
                mem_free = _to_int_digits(re.sub(r"[^0-9]", "", parts[3]))
            elif stripped.startswith("Swap:") and len(parts) >= 3:
                swap_total = _to_int_digits(re.sub(r"[^0-9]", "", parts[1]))
                swap_used = _to_int_digits(re.sub(r"[^0-9]", "", parts[2]))
        except ValueError:
            continue
    return {
        "mem_total_mb": mem_total,
        "mem_used_mb": mem_used,
        "linux_free_mb": mem_free,
        "swap_total_mb": swap_total,
        "swap_used_mb": swap_used,
    }


def parse_meminfo(output: str, top_n: int = 30) -> dict[str, Any]:
    """Parse `dumpsys meminfo` totals and top RSS processes across locale separators."""
    summary: dict[str, Any] = {
        "total_ram_mb": None,
        "free_ram_mb": None,
        "used_ram_mb": None,
        "used_pss_mb": None,
        "kernel_mb": None,
        "lost_ram_mb": None,
        "zram_physical_mb": None,
        "zram_swap_mb": None,
        "top_processes": [],
    }

    in_rss = False
    num_pat = r"([\d,\.]+)"
    for line in output.splitlines():
        stripped = line.strip()
        if stripped.startswith("Total RSS by process:"):
            in_rss = True
            continue
        if in_rss:
            if not stripped:
                if summary["top_processes"]:
                    in_rss = False
                continue
            m = re.match(rf"^{num_pat}K:\s+([^\s]+)\s+\(pid\s+(\d+)", stripped)
            if m and len(summary["top_processes"]) < top_n:
                summary["top_processes"].append(
                    {
                        "process": m.group(2),
                        "pid": int(m.group(3)),
                        "rss_mb": _kb_to_mb(m.group(1)),
                    }
                )
            elif not m:
                in_rss = False

        if m_tot := re.match(rf"^Total RAM:\s+{num_pat}K", stripped):
            summary["total_ram_mb"] = _kb_to_mb(m_tot.group(1))
        elif m_free := re.match(rf"^Free RAM:\s+{num_pat}K", stripped):
            summary["free_ram_mb"] = _kb_to_mb(m_free.group(1))
        elif m_used := re.match(
            rf"^Used RAM:\s+{num_pat}K\s+\({num_pat}K used pss\s+\+\s+{num_pat}K kernel\)", stripped
        ):
            summary["used_ram_mb"] = _kb_to_mb(m_used.group(1))
            summary["used_pss_mb"] = _kb_to_mb(m_used.group(2))
            summary["kernel_mb"] = _kb_to_mb(m_used.group(3))
        elif m_lost := re.match(rf"^Lost RAM:\s+{num_pat}K", stripped):
            summary["lost_ram_mb"] = _kb_to_mb(m_lost.group(1))
        elif m_zram := re.match(rf"^ZRAM:\s+{num_pat}K physical used for\s+{num_pat}K in swap", stripped):
            summary["zram_physical_mb"] = _kb_to_mb(m_zram.group(1))
            summary["zram_swap_mb"] = _kb_to_mb(m_zram.group(2))

    return summary


def parse_freezer_state(activity_output: str) -> dict[str, Any]:
    use_freezer = None
    apps_frozen = None
    for line in activity_output.splitlines():
        s = line.strip()
        if s.startswith("use_freezer="):
            use_freezer = s.split("=", 1)[1].strip() == "true"
        elif s.startswith("Apps frozen:"):
            try:
                apps_frozen = int(s.split(":", 1)[1].strip())
            except ValueError:
                pass
    return {"use_freezer": use_freezer, "apps_frozen": apps_frozen}


def collect_diagnostics(adb: AdbClient, serial: Optional[str] = None) -> dict[str, Any]:
    free_res = adb.shell(["free", "-m"], serial=serial)
    mem_res = adb.shell(["dumpsys", "meminfo"], serial=serial, timeout=30)
    settings_res = adb.shell(["dumpsys", "activity", "settings"], serial=serial, timeout=20)
    oom_res = adb.shell(["dumpsys", "activity", "oom"], serial=serial, timeout=20)

    combined_act = f"{settings_res.stdout}\n{oom_res.stdout}"
    if "use_freezer=" not in combined_act:
        full_act = adb.shell(["dumpsys", "activity"], serial=serial, timeout=30)
        combined_act = full_act.stdout

    data = parse_free_m(free_res.stdout)
    data.update(parse_meminfo(mem_res.stdout))
    data.update(parse_freezer_state(combined_act))
    return data
