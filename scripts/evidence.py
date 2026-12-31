"""Offline native artifact checks and build-environment inventory."""
import hashlib
import importlib.metadata
import json
import platform
import re
import sys
import tomllib
from pathlib import Path

TARGETS = {
    "macos-arm64": "macos-15", "macos-x64": "macos-15-intel",
    "linux-arm64": "ubuntu-24.04-arm", "linux-x64": "ubuntu-24.04",
    "windows-arm64": "windows-11-arm", "windows-x64": "windows-2025",
}


def host_target():
    system = {"Darwin": "macos", "Linux": "linux", "Windows": "windows"}[platform.system()]
    arch = {"amd64": "x64", "x86_64": "x64", "arm64": "arm64", "aarch64": "arm64"}
    return system + "-" + arch[platform.machine().lower()]


def architecture(path):
    with path.open("rb") as f:
        h = f.read(64)
        if len(h) == 64:
            if h[:4] == bytes.fromhex("cffaedfe") and int.from_bytes(h[12:16], "little") == 2:
                cpu = int.from_bytes(h[4:8], "little")
                return {0x1000007: "macos-x64", 0x100000c: "macos-arm64"}[cpu]
            if h[:7] == b"\x7fELF\x02\x01\x01" and h[16:18] in (b"\x02\0", b"\x03\0"):
                return {62: "linux-x64", 183: "linux-arm64"}[int.from_bytes(h[18:20], "little")]
            if h[:2] == b"MZ":
                f.seek(int.from_bytes(h[60:64], "little"))
                pe = f.read(26)
                if pe[:4] == b"PE\0\0" and pe[24:] == b"\x0b\x02":
                    return {0x8664: "windows-x64", 0xaa64: "windows-arm64"}[int.from_bytes(pe[4:6], "little")]
    raise ValueError("Unsupported executable format")


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def inspect(path, target):
    if target != host_target() or path.is_symlink() or architecture(path) != target:
        raise ValueError("Runner or executable mismatch")
    info = dict(filename=path.name, target=target, bytes=path.stat().st_size, sha256=digest(path))
    print(json.dumps(info))
    return info


def verify_manifest(path):
    names = [path.name, "build-requirements.txt", "sbom.json", "artifact.json"]
    expected = [f"{digest(path.parent/name)}  {name}" for name in names]
    if (path.parent/"SHA256SUMS").read_text(encoding="utf8").splitlines() != expected:
        raise ValueError("Checksum manifest mismatch")


def inventory(path, info):
    project = tomllib.loads(Path("pyproject.toml").read_text())["project"]
    packages = sorted((d.metadata["Name"], d.version) for d in importlib.metadata.distributions())
    if any(not re.fullmatch(r"[A-Za-z0-9_.+-]+", field) for pair in packages for field in pair):
        raise ValueError("Unexpected package metadata")
    packages_file = path.parent/"build-requirements.txt"
    packages_file.write_text("".join(f"{n}=={v}\n" for n,v in packages), encoding="utf8")
    components = [dict(type="library", name=n, version=v, purl=f"pkg:pypi/{n.lower().replace('_','-')}@{v}")
                  for n,v in packages]
    components.append(dict(type="application", name="CPython", version=platform.python_version()))
    app = dict(type="application", name=project["name"], version=project["version"],
               hashes=[dict(alg="SHA-256", content=info["sha256"])])
    bom = dict(bomFormat="CycloneDX", specVersion="1.5", version=1,
               metadata=dict(component=app), components=components)
    files = [path, packages_file]
    for name, data in (("sbom.json", bom), ("artifact.json", info)):
        output = path.parent/name
        output.write_text(json.dumps(data, indent=2)+"\n", encoding="utf8")
        files.append(output)
    manifest = path.parent/"SHA256SUMS"
    manifest.write_text("".join(f"{digest(p)}  {p.name}\n" for p in files), encoding="utf8", newline="\n")
    if digest(path) != info["sha256"]:
        raise ValueError("Executable changed")
    verify_manifest(path)
    print(manifest.read_text(), end="")


if __name__ == "__main__":
    if len(sys.argv) != 3 or sys.argv[1] not in TARGETS or sys.argv[2] != host_target():
        raise SystemExit("Expected target and native runner architecture")
    target = sys.argv[1]
    if target != host_target():
        raise SystemExit("Unexpected platform")
    binary = Path("build/native")/("ai-dev-sandbox-"+target+(".exe" if sys.platform=="win32" else ""))
    inventory(binary, inspect(binary, target))
