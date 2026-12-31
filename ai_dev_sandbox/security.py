import os
from pathlib import Path

from . import host
from .config import require, event


def ordinary():
    require(host.system() in ("macOS","Linux","WSL2"), "Unsupported ownership or isolation controls")
    require(os.getuid() == os.geteuid() != 0, "Ordinary user required")


def policy(c):
    ordinary()
    require(c["security"] == "standard", "Strict isolation unavailable")
    require(not c["account"], "Account provisioning unavailable")


def clean(path):
    require(path.is_absolute() and path.name and ".." not in path.parts, "Absolute path required")
    for p in [*reversed(path.parents),path]:
        require(not p.is_symlink(), "Symlink in managed path")


def owned(path, private=False):
    clean(path)
    info = path.stat()
    require(path.is_dir() and info.st_uid == os.getuid() and os.access(path,os.W_OK)
            and not info.st_mode & (0o077 if private else 0o022), "Check directory ownership and permissions")


def probe(c):
    import subprocess
    from tempfile import TemporaryDirectory

    ordinary()
    owned(Path(c["workspace"]))
    owned(Path(c["root"]), private=True)
    event(host.system(), "Agent containment unverified", "UNSUPPORTED")
    if host.system() != "Linux" or not os.access("/usr/bin/bwrap", os.X_OK):
        return 3
    with TemporaryDirectory(dir=c["root"]) as outside, TemporaryDirectory(dir=c["workspace"]) as work:
        for name in ("mock","canary","unlisted"):
            (Path(outside)/name).write_text("synthetic")
        (Path(work)/"link").symlink_to("/outside/canary")
        args = "/usr/bin/bwrap --unshare-all --die-with-parent --new-session --cap-drop ALL --clearenv --proc /proc --dev /dev".split()
        for folder in ("/usr","/bin","/lib","/lib64"):
            if Path(folder).is_dir():
                args.extend(["--ro-bind",folder,folder])
        script = """
        cd /work
        echo ok >test
        test "$(cat test)" = ok
        rm test
        for item in /outside/mock /outside/canary /outside/unlisted link; do
            if ( : < "$item" ); then exit 1; fi
        done
        if ( : > /outside/write ); then exit 1; fi
        test "$(id -u)" != 0
        grep -Eq '^NoNewPrivs:[[:space:]]+1$' /proc/self/status
        test "$(readlink /proc/self/ns/net)" != "$1"
        awk 'NR>2 && $1!="lo:" {exit 1} END {if(NR<3) exit 1}' /proc/net/dev
        """
        args.extend(["--bind",work,"/work","--ro-bind",outside,"/outside","--tmpfs","/outside",
                     "--remount-ro","/outside","/bin/sh","-ec",script,"probe",os.readlink("/proc/self/ns/net")])
        result = subprocess.run(args, env={}, timeout=15, capture_output=True)
        require(result.returncode == 0 and os.listdir(work)==["link"] and not (Path(outside)/"write").exists(),
                "Namespace fixture failed")
        event("Linux namespace fixture","synthetic process only")
    return 3
