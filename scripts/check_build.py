"""Compare installed distribution metadata to reviewed records without index access."""
import argparse
from importlib.metadata import distributions
from pathlib import Path
import platform
import re


def normalized(name):
    return re.sub(r"[-_.]+", "-", name).lower()


def installed_inventory(packages):
    result = {}
    for name, version in packages:
        key = normalized(name)
        if not key or key in result:
            raise ValueError("Missing or duplicate distribution name")
        result[key] = version
    return result


def verify_audit(installed, expected):
    if len(expected) != 28 or installed != {k: v[0] for k, v in expected.items()}:
        raise ValueError("Audit inventory mismatch")
    print("Verified exact 28-package audit inventory")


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
        name = normalized(match[1])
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
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--pip-only", action="store_true")
    mode.add_argument("--audit", action="store_true")
    args = parser.parse_args()
    installed = installed_inventory((d.name, d.version) for d in distributions())
    if args.audit:
        # Isolated script execution excludes the script directory from sys.path.
        import sys
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        import plan_ci
        target = "macos-arm64"
        if plan_ci.evidence.host_target() != target or not plan_ci.eligible(target):
            raise SystemExit("Unsupported audit host")
        verify_audit(installed, records(f"requirements-audit-{target}.lock"))
    else:
        verify(installed, args.pip_only, platform.system() == "Darwin" and platform.machine() == "arm64")
