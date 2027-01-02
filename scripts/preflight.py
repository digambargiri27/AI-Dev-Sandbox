"""Fail-closed checks for the two reviewed standard GitHub runner images."""
import argparse
import importlib.metadata
import json
import os
from pathlib import Path
import platform
import re
import shutil
import ssl
import struct
import subprocess
import sys
import sysconfig
import time
import venv


# Step 54C image snapshots. Require review instead of following patch drift.
HOSTS = {
    "x64": ("Linux", "x86_64", "3.14.10", "20261129.29.1", "cpython-314-x86_64-linux-gnu"),
    "arm64": ("Darwin", "arm64", "3.14.11", "20261215.0602.1", "cpython-314-darwin"),
}
MAC_TAGS = {"cp314-cp314-macosx_11_0_arm64", "cp314-cp314-macosx_10_15_universal2",
            "py3-none-macosx_10_13_universal2", "py3-none-any"}


def require(ok, stage):
    if not ok:
        raise ValueError(stage)


def check_image(cpu, observed):
    expected = HOSTS[cpu][3]
    if observed != expected:
        safe = observed if re.fullmatch(r"[0-9]{8}\.[0-9]{1,6}\.[0-9]{1,5}", observed) else (
            "missing" if not observed else "invalid")
        print(json.dumps({"expectedImage": expected, "observedImage": safe}), file=sys.stderr)
        raise ValueError("image drift")


def check_pip(version):
    # PYSEC-2026-3721 / CVE-2026-13346 is fixed in 26.2. Accept stable numeric versions only.
    require(re.fullmatch(r"(?:0|[1-9][0-9]*)(?:\.(?:0|[1-9][0-9]*)){1,2}", version)
            and tuple(map(int, version.split("."))) >= (26, 2), "bootstrap pip")


def check_tools(cpu, report):
    expected = {"gitOnPath": "2.56.1", "pwsh": "7.6.10" if cpu == "x64" else "7.6.11"}
    if cpu == "x64":
        expected.update(ruby="3.2.3")
    else:
        expected.update(xcode="16.4", clang="17.0.0", sdk="15.5")
    for key, version in expected.items():
        require(report[key]["version"] == version, key)
    # The macOS system shim may select Xcode Git rather than the PATH package.
    git = report["git"]
    require(git["path"] == "/usr/bin/git" and (git["version"] == expected["gitOnPath"]
            or (cpu == "arm64" and git.get("apple")
                and tuple(map(int, git["version"].split("."))) >= (2, 29))), "checkout Git")


def framework_metadata(candidate, root):
    """Inspect only the reviewed cache/framework chain using fixed labels."""
    import stat
    framework = Path("/Library/Frameworks/Python.framework/Versions/3.14")
    expected_candidate = root / "Python/3.14.11/arm64/bin/python3"
    if candidate != expected_candidate:
        raise ValueError("candidate mismatch")
    # The root supplied by select is canonical. Bound inspection even for invalid input.
    parts = root.parts
    if (root.anchor != "/" or not 2 <= len(parts) <= 16 or ".." in parts
            or re.search(r"[\x00\r\n]", str(root))):
        print(json.dumps({"interpreterMetadata": [{"label": "cache-ancestors", "status": "unavailable"}],
                          "acl": "unavailable"}), file=sys.stderr)
        return

    current = Path("/")
    plan = [("filesystem-root", current, "dir", None)]
    for index, part in enumerate(parts[1:], 1):
        current /= part
        plan.append((f"cache-ancestor-{index}", current, "dir", None))
    # Only the two exact link strings permit inspection of the next fixed path.
    plan.extend([
        ("cache-python", root / "Python", "dir", None),
        ("cache-version", root / "Python/3.14.11", "dir", None),
        ("cache-architecture", candidate.parent.parent, "dir", None),
        ("cache-bin", candidate.parent, "link", str(framework / "bin")),
        ("library", Path("/Library"), "dir", None),
        ("frameworks", Path("/Library/Frameworks"), "dir", None),
        ("python-framework", framework.parent.parent, "dir", None),
        ("versions", framework.parent, "dir", None),
        ("framework-314", framework, "dir", None),
        ("framework-bin", framework / "bin", "dir", None),
        ("python3-alias", framework / "bin/python3", "link", "python3.14"),
        ("python3.14", framework / "bin/python3.14", "file", None),
    ])
    rows = []
    for label, path, expected_type, expected_link in plan:
        try:
            st = path.lstat()
            kind = ("link" if stat.S_ISLNK(st.st_mode) else
                    "dir" if stat.S_ISDIR(st.st_mode) else
                    "file" if stat.S_ISREG(st.st_mode) else "other")
            row = {"label": label, "type": kind, "uid": st.st_uid, "gid": st.st_gid,
                   "mode": oct(stat.S_IMODE(st.st_mode)),
                   "expected": kind == expected_type}
            if kind == expected_type and expected_link is not None:
                row["linkMatches"] = os.readlink(path) == expected_link
            rows.append(row)
            if not row["expected"] or not row.get("linkMatches", True):
                break
        except OSError:
            rows.append({"label": label, "status": "unavailable"})
            break
    print(json.dumps({"interpreterMetadata": rows, "acl": "unavailable"}, sort_keys=True),
          file=sys.stderr)


def select(cache, cpu):
    """Select exact tool-cache entry; diagnose framework escape without authorizing it."""
    label = "tool cache root"
    try:
        require(cpu in HOSTS, label)
        require(cache.is_absolute(), label)
        label = "tool cache root unavailable"
        root = cache.resolve(strict=True)
        require(root.is_dir(), label)
        label = "tool cache boundary"
        require(root != Path(root.anchor) and not root.is_relative_to(Path.cwd()), label)
        candidate = root / "Python" / HOSTS[cpu][2] / cpu / "bin/python3"
        label = "interpreter path format"
        require(not re.search(r"[\r\n]", str(candidate)), label)
        label = "expected interpreter missing"
        require(candidate.exists() or candidate.is_symlink(), label)
        label = "interpreter link unresolved"
        target = candidate.resolve(strict=True)
        label = "interpreter cache boundary"
        if not target.is_relative_to(root):
            if (cpu == "arm64" and HOSTS[cpu][2] == "3.14.11"
                    and sys.platform == "darwin" and platform.machine() == "arm64"
                    and os.environ.get("ImageVersion") == HOSTS[cpu][3]):
                try:
                    framework_metadata(candidate, root)
                except Exception:
                    print(json.dumps({"interpreterMetadata": "unavailable", "acl": "unavailable"}),
                          file=sys.stderr)
            raise ValueError(label)
        label = "interpreter file or execute mode"
        require(target.is_file() and os.access(target, os.X_OK), label)
        return candidate
    except Exception:
        print(json.dumps({"interpreterSelection": label}), file=sys.stderr)
        raise ValueError(label) from None


def validate(cpu, implementation, version, system, machine, bits, abi, free_threaded):
    os_name, arch, patch, _, expected = HOSTS[cpu]
    require(implementation == "cpython" and version == patch, "CPython patch")
    require((system, machine, bits) == (os_name, arch, 64), "native host")
    require(abi == expected and free_threaded in (None, 0), "standard CPython ABI")


def check_tags(tags):
    require(MAC_TAGS <= set(tags), "approved macOS wheel tags")


def output(*args):
    proc = subprocess.run(args, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                          stderr=subprocess.DEVNULL, timeout=25, text=True)
    require(proc.returncode == 0, "tool probe")
    return proc.stdout.strip()


def tool(path, *args):
    actual = Path(shutil.which(path) or "").resolve(strict=True)
    require(actual.is_file() and not actual.is_relative_to(Path.cwd()), "tool path")
    banner = output(str(actual), *args)
    version = re.search(r"\d+(?:\.\d+){1,4}", banner)
    require(version, "tool version")
    # Report system paths only. Other tools get a basename, never a user path.
    location = str(actual) if str(actual).startswith(("/usr/", "/opt/", "/Applications/")) else actual.name
    require(re.fullmatch(r"[A-Za-z0-9/_.+-]+", location), "tool path format")
    result = {"path": location, "version": version[0]}
    if path == "/usr/bin/git":
        result["apple"] = "(Apple Git-" in banner
    if path == "/usr/bin/clang":
        require(banner.startswith("Apple clang version "), "Apple compiler")
    return result


def resources(cpu, seconds):
    if cpu == "x64":
        memory = int(re.search(r"MemAvailable:\s+(\d+)", Path("/proc/meminfo").read_text())[1])*1024
    else:
        stats = output("/usr/bin/vm_stat")
        page = int(re.search(r"page size of (\d+)", stats)[1])
        memory = page * sum(int(re.search(r"Pages " + kind + r":\s+(\d+)", stats)[1])
                            for kind in ("free", "inactive", "speculative"))
    disk = shutil.disk_usage(Path.cwd()).free
    require(memory >= 512*1024**2 and disk >= 2*1024**3 and seconds >= 180, "resource headroom")
    return {"availableMiB_estimate": memory//1024**2, "diskMiB": disk//1024**2,
            "remainingSeconds_estimate": int(seconds)}


def probe(cpu, phase):
    system, arch, version, image, abi = HOSTS[cpu]
    check_image(cpu, os.environ.get("ImageVersion", ""))
    require(os.environ["RUNNER_ARCH"].lower() == cpu
            and os.environ["RUNNER_OS"] == ("macOS" if cpu == "arm64" else "Linux"), "image")
    python = select(Path(os.environ["RUNNER_TOOL_CACHE"]), cpu)
    require(Path(sys.executable).resolve(strict=True) == python.resolve(strict=True), "tool cache identity")
    validate(cpu, sys.implementation.name, platform.python_version(), platform.system(), platform.machine(),
             struct.calcsize("P")*8, sysconfig.get_config_var("SOABI"), sysconfig.get_config_var("Py_GIL_DISABLED"))
    require(sys.version_info.releaselevel == "final" and ssl.HAS_TLSv1_2
            and callable(venv.EnvBuilder.create), "TLS and venv")
    ctx = ssl.create_default_context()
    require(ctx.check_hostname and ctx.verify_mode == ssl.CERT_REQUIRED and ctx.get_ca_certs()
            and ctx.minimum_version >= ssl.TLSVersion.TLSv1_2, "TLS roots")
    # Do not accept the obsolete OpenSSL 1.1.1 line as the active Python TLS stack.
    require(ssl.OPENSSL_VERSION.startswith("OpenSSL ") and ssl.OPENSSL_VERSION_INFO[0] >= 3, "TLS library")
    if phase == "host":
        require(sys.prefix == sys.base_prefix, "bootstrap environment")
    else:
        folder = ".audit" if phase == "audit" else ".venv"
        require(sys.prefix != sys.base_prefix and Path(sys.prefix) == Path.cwd()/folder, "environment identity")
        if phase in ("build", "audit"):
            require(not list(importlib.metadata.distributions()), "unseeded environment")
    remaining = int(os.environ["QUALIFICATION_DEADLINE"]) - time.time()
    report = dict(image=image, system=system, arch=arch, phase=phase, abi=abi,
                  interpreter=f"Python/{version}/{cpu}/bin/python3", tls=".".join(map(str, ssl.OPENSSL_VERSION_INFO[:3])),
                  **resources(cpu, remaining))
    if phase == "host":
        report["git"] = tool("/usr/bin/git", "--version")
        # --show-object-format requires Git 2.29. Verify behavior on the checked-out repository.
        require(output("/usr/bin/git", "rev-parse", "--show-object-format") == "sha1"
                and output("/usr/bin/git", "rev-parse", "--verify", "HEAD") == os.environ["GITHUB_SHA"],
                "checkout Git identity")
        report["gitOnPath"] = tool("git", "--version")
        report["pwsh"] = tool("pwsh", "--version")
        if cpu == "x64":
            require(platform.freedesktop_os_release()["VERSION_ID"] == "24.04", "Ubuntu")
            report["ruby"] = tool("ruby", "--version")
        else:
            require(platform.mac_ver()[0].startswith("15."), "macOS")
            require(output("/usr/sbin/sysctl", "-n", "hw.optional.arm64") == "1", "native hardware")
            for path in ("/usr/bin/codesign", "/usr/bin/sandbox-exec", "/usr/bin/xcrun", "/usr/bin/file"):
                require(os.access(path, os.X_OK), "Apple tools")
            for name in ("clang", "otool", "lipo", "install_name_tool"):
                require(os.access(output("/usr/bin/xcrun", "--find", name), os.X_OK), "developer tools")
            report["xcode"] = tool("/usr/bin/xcodebuild", "-version")
            report["clang"] = tool("/usr/bin/clang", "--version")
            require(Path(output("/usr/bin/xcrun", "--show-sdk-path")).is_dir(), "macOS SDK")
            report["sdk"] = tool("/usr/bin/xcrun", "--show-sdk-version")
            pip = importlib.metadata.version("pip")
            check_pip(pip)
            report["bootstrapPip"] = pip
            tags = output(sys.executable, "-I", "-B", "-m", "pip", "--isolated",
                          "--disable-pip-version-check", "debug", "--verbose")
            check_tags(tags.split())
        check_tools(cpu, report)
        report["toolPolicy"] = "accepted"
    print(json.dumps(report, sort_keys=True))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("cpu", choices=HOSTS)
    parser.add_argument("phase", choices=("select", "host", "build", "audit", "runtime"))
    args = parser.parse_args()
    try:
        if args.phase == "select":
            check_image(args.cpu, os.environ.get("ImageVersion", ""))
            print(select(Path(os.environ["RUNNER_TOOL_CACHE"]), args.cpu))
        else:
            probe(args.cpu, args.phase)
    except Exception as exc:
        raise SystemExit(f"Preflight failed ({args.phase}, {type(exc).__name__})") from None
