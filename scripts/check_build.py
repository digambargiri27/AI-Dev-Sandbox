"""Compare installed distribution metadata to reviewed records without index access."""
import argparse
from importlib.metadata import distributions
from pathlib import Path
import platform
import re


def records(filename):
    pattern = r"([a-zA-Z0-9-]+)==([0-9]+(?:\.[0-9]+)*)"
    if Path(filename).suffix == ".lock":
        pattern += r" --hash=sha256:([a-f0-9]{64})"
    result = {}
    for line in Path(filename).read_text(encoding="utf8").splitlines():
        if not line or line.startswith("#"):
            continue
        match = re.fullmatch(pattern, line)
        if not match:
            raise ValueError("Invalid requirement or missing SHA-256")
        name = match[1].lower()
        if name in result:
            raise ValueError("Duplicate dependency")
        result[name] = match.groups()[1:]
    return result


def pins(filename):
    return {name: fields[0] for name, fields in records(filename).items()}


def verify(installed, pip_only=False, exact=False):
    bootstrap = records("requirements-pip.lock")
    if set(bootstrap) != {"pip"}:
        raise SystemExit("Expected one pip wheel")
    expected = {"pip": bootstrap["pip"][0]}
    if not pip_only:
        expected.update(pins("requirements-build.txt"))
    if exact:
        locked = records("requirements-macos-arm64.lock")
        if len(locked) != 7 or locked.get("pip") != bootstrap["pip"]:
            raise SystemExit("Incomplete build lock or inconsistent pip record")
        inventory = {name: fields[0] for name, fields in locked.items()}
        if not expected.items() <= inventory.items():
            raise SystemExit("Inconsistent build records")
        if not pip_only:
            expected = inventory
            if installed.keys() != inventory.keys():
                raise SystemExit("Unexpected installed distribution set")
    if not expected.items() <= installed.items():
        raise SystemExit("Installed version mismatch")
    print(f"Verified {len(expected)} installed build pin(s)")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--pip-only", action="store_true")
    args = parser.parse_args()
    packages = [(d.name.lower(), d.version) for d in distributions()]
    if len(dict(packages)) != len(packages):
        raise SystemExit("Duplicate installed distribution")
    verify(dict(packages), args.pip_only, platform.system() == "Darwin" and platform.machine() == "arm64")
