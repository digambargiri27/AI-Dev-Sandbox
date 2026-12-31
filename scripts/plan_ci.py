"""Select only reviewed runners with independently approved native lock pairs."""
import argparse
import hashlib
import json
import os
from pathlib import Path

if __package__:
    from . import check_build, evidence
else:
    import check_build
    import evidence

TARGETS = evidence.TARGETS

# SHA-256 of entire reviewed lock files. File presence alone grants no approval.
BUILD_LOCKS = {
    "macos-arm64": "2e685aa43f93a3e6a4819d2ca7fb9a75cd7ad8c76731395826f34f169ff5f09d",
}
AUDIT_LOCKS = {}


def verified_lock(path, digest, package):
    if path.is_symlink() or not path.is_file():
        raise ValueError(f"Missing or linked lock: {path.name}")
    if hashlib.sha256(path.read_bytes()).hexdigest() != digest:
        raise ValueError(f"Unapproved lock contents: {path.name}")
    entries = check_build.records(path)
    if package not in entries:
        raise ValueError(f"Missing {package} in {path.name}")
    return entries


def eligible(target):
    if target not in TARGETS:
        raise ValueError("Unknown target")
    if target not in BUILD_LOCKS or target not in AUDIT_LOCKS:
        return False
    build = verified_lock(Path(f"requirements-{target}.lock"), BUILD_LOCKS[target], "pyinstaller")
    audit = verified_lock(Path(f"requirements-audit-{target}.lock"), AUDIT_LOCKS[target], "pip-audit")
    bootstrap = check_build.records("requirements-pip.lock")
    if (set(bootstrap) != {"pip"} or build.get("pip") != bootstrap["pip"]
            or ("pip" in audit and audit["pip"] != bootstrap["pip"])):
        raise ValueError("Inconsistent bootstrap pip")
    return True


def matrix(labels):
    if not isinstance(labels, list) or not labels or not set(labels) <= set(TARGETS.values()):
        raise ValueError("Expected a nonempty list of reviewed hosted labels")
    rows = []
    for target, runner in TARGETS.items():
        if runner not in labels:
            print("Unverified runner omitted", runner)
        elif not eligible(target):
            print("Native target blocked pending verified build and audit locks", target)
        else:
            rows.append(dict(target=target, runner=runner, cpu=target.split("-")[1]))
    return rows


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--check-target", choices=TARGETS)
    target = parser.parse_args().check_target
    if target:
        if target != evidence.host_target() or not eligible(target):
            raise SystemExit("Native platform or verified lock pair unavailable")
    else:
        rows = matrix(json.loads(os.environ["VERIFIED_RUNNERS"]))
        with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf8") as out:
            print("native_ready="+json.dumps(bool(rows)), file=out)
            print("targets="+json.dumps(rows), file=out)
