import os
import platform
import shutil
import socket
import subprocess
from pathlib import Path

from .config import TOOLS, event, require


def system():
    name = platform.system()
    if name == "Linux":
        release = platform.release().lower()
        if "wsl2" in release:
            return "WSL2"
        if "microsoft" in release or "WSL_INTEROP" in os.environ or "WSL_DISTRO_NAME" in os.environ:
            return "WSL unknown"
    return {"Darwin": "macOS"}.get(name, name)


def hardware(parent):
    info = dict(system=system(), architecture=platform.machine(), cpus=os.cpu_count(),
                free_disk_gib=shutil.disk_usage(parent).free >> 30, ram_gib=None)
    try:
        if system() == "macOS":
            info["ram_gib"] = int(subprocess.check_output(
                ["/usr/sbin/sysctl", "-n", "hw.memsize"], timeout=3, env={},
                stderr=subprocess.DEVNULL)) >> 30
        elif "SC_PHYS_PAGES" in os.sysconf_names:
            info["ram_gib"] = os.sysconf("SC_PHYS_PAGES") * os.sysconf("SC_PAGE_SIZE") >> 30
    except (OSError, ValueError, AttributeError, subprocess.SubprocessError):
        pass
    return info


def needed(c):
    tools = [] if c["agent"] == "codex" else ["litellm"]
    return tools + [t for t in ("codex", "claude") if c["agent"] in (t, "both")]


def binary(c, tool):
    candidates = [Path(c["paths"][tool])] if tool in c["paths"] else [
        Path(d)/tool for d in os.get_exec_path() if Path(d).is_absolute()]
    return next((p for p in candidates if p.is_file() and os.access(p, os.X_OK)), None)


def environment():
    return dict(PATH=os.pathsep.join(d for d in os.get_exec_path() if Path(d).is_absolute()),
                HOME=str(Path.home()), TERM="xterm-256color")


def versions(c):
    for t in needed(c):
        import re
        try:
            result = subprocess.run([binary(c,t), "--version"], env=environment(),
                                    capture_output=True, timeout=5, check=True)
            match = re.search(rb"\d+\.\d+(?:\.\d+)?", result.stdout[:4096])
        except (OSError, subprocess.SubprocessError):
            match = None
        event(t, match[0].decode() if match else "unknown", "PASS" if match else "WARNING")


def port_available(port):
    with socket.socket() as sock:
        try:
            sock.bind(("127.0.0.1", port))
        except OSError:
            require(False, "Gateway port unavailable")


def preflight(c, installed):
    from .security import policy, owned, clean
    policy(c)
    for k in ("root", "workspace"):
        path = Path(c[k])
        clean(path)
        exists = path.exists()
        require(exists == (installed or (k == "workspace" and c["reuse"])), "Check directory reuse")
        owned(path if exists else path.parent)
    metrics = hardware(Path(c["workspace"]).parent)
    event("hardware", metrics, "WARNING" if metrics.get("free_disk_gib", 0) < 10 else "PASS")
    for tool in TOOLS:
        found = bool(binary(c, tool))
        event(tool, found, "PASS" if found else "FAIL" if tool in needed(c) else "SKIPPED")
        require(found or tool not in needed(c), "Missing required tool")
    for item in "AGENTS.md CLAUDE.md .env .venv .claude .codex".split():
        if (Path(c["workspace"])/item).exists():
            event(item, "existing entry", "WARNING")
    for key in "HTTPS_PROXY HTTP_PROXY ALL_PROXY VIRTUAL_ENV OPENROUTER_API_KEY NVIDIA_API_KEY".split():
        if key in os.environ:
            event(key, "present", "WARNING")
    if not installed and c["agent"] != "codex":
        port_available(c["gateway"])
    event("preflight", "ready")
