"""Build once per native host, from the distribution root."""
import os
import platform
from pathlib import Path
import subprocess
import sys

from importlib.metadata import version


def build_environment():
    root = Path.cwd()
    env = os.environ.copy()
    configured = env.get("PYINSTALLER_CONFIG_DIR") or ".build-cache/pyinstaller"
    cache = root / configured
    if not cache.is_relative_to(root) or ".." in cache.parts:
        raise SystemExit("Choose a project-local PyInstaller cache")
    for directory in (root/"build", root/".build-cache"/"tmp", cache):
        current = root
        for part in directory.relative_to(root).parts:
            current /= part
            if current.is_symlink() or current.is_junction():
                raise SystemExit("Linked build directories are unsupported")
        directory.mkdir(parents=True, exist_ok=True)
    temp = str(root/".build-cache"/"tmp")
    env.update(PYINSTALLER_CONFIG_DIR=str(cache), TMPDIR=temp, TEMP=temp, TMP=temp)
    return env


def build(build_only=False):
    if sys.version_info[:2] != (3,14):
        raise SystemExit("Build with Python 3.14")
    if __package__:
        from .check_build import verify
    else:
        from check_build import verify
    verify({"pip": version("pip")}, pip_only=True)
    env = build_environment()
    pin = Path("requirements-build.txt").read_text().splitlines()[-1]
    if "PyInstaller==" + version("pyinstaller") != pin:
        raise SystemExit("Check build requirements")
    arch = {"amd64":"x64", "x86_64":"x64", "arm64":"arm64", "aarch64":"arm64"}[platform.machine().lower()]
    system = {"Windows":"windows", "Linux":"linux", "Darwin":"macos"}[platform.system()]
    name = f"ai-dev-sandbox-{system}-{arch}"
    path = Path("build/native")/(name + (".exe" if os.name == "nt" else ""))
    if path.exists():
        raise SystemExit("Preserve previous binary before rebuilding")
    subprocess.run([sys.executable,"-m","PyInstaller","--onefile","--console","--noupx",
                    "--paths",".","--specpath","build","--workpath","build/work",
                    "--distpath",str(path.parent),"--name",name,
                    "--add-data",str(Path("templates").resolve())+":templates",
                    "scripts/installer.py"],env=env, check=True)
    if not build_only:
        subprocess.run([sys.executable, "scripts/smoke.py", path], env=env, check=True)


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--build-only", action="store_true")
    build(parser.parse_args().build_only)
