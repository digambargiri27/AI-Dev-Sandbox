"""Exercise a source CLI or a copied standalone executable in synthetic state."""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import tomllib

if __package__:
    from . import contain, evidence
else:
    import contain, evidence


def check(ok, label):
    if not ok:
        raise RuntimeError(label)


def environment(base):
    home, cache, temp = (base/n for n in ("home", "cache", "tmp"))
    for folder in (home, cache, temp):
        folder.mkdir(mode=0o700)
    env = dict(HOME=str(home), PATH="/usr/bin:/bin", TMPDIR=str(temp), TEMP=str(temp),
               TMP=str(temp), XDG_CACHE_HOME=str(cache), LC_ALL="C")
    if os.name == "nt":
        system = os.environ["SystemRoot"]
        env.update(SystemRoot=system, USERPROFILE=str(home), APPDATA=str(cache),
                   LOCALAPPDATA=str(cache), PATH=str(Path(system)/"System32"))
    return env


def invoke(command, cwd, env, answers):
    result = contain.bounded(command, cwd=cwd, env=env, timeout=30, stdin=answers.encode())
    return subprocess.CompletedProcess(command, result.returncode,
                                       result.stdout.decode(), result.stderr.decode())


def smoke(binary=None, restricted=False, phase="all", approved=None):
    with tempfile.TemporaryDirectory(prefix="fixture-", dir=Path.cwd()) as tmp:
        base = Path(tmp)
        env = environment(base)
        if binary:
            copied = base/binary.name
            shutil.copy2(binary, copied)
            check(evidence.digest(copied) == evidence.digest(binary), "Copy mismatch")
            policy = contain.prefix(base, copied) if restricted else []
            if restricted and sys.platform == "darwin":
                check(approved and approved["target"] == "macos-arm64", "Unapproved native target")
                contain.mac_controls(base, copied, env, policy)
                check(evidence.inspect(copied, "macos-arm64") == approved, "Unverified smoke copy")
            command = policy + [str(copied)]
            cwd = base
        else:
            command = [sys.executable, "-B", "-m", "ai_dev_sandbox"]
            cwd = Path.cwd()

        def run(*args, expected=0, answers=""):
            check(args and args[0], "Explicit command required")
            if restricted:
                check(approved and evidence.digest(copied) == approved["sha256"], "Smoke copy changed")
            result = invoke(command + list(args), cwd, env, answers)
            if restricted:
                check(evidence.digest(copied) == approved["sha256"], "Smoke copy changed")
                check(not any((base/"tmp").iterdir()), "Extraction residue")
            check(result.returncode == expected, f"{args[0]} returned {result.returncode}")
            if args[0] in ("--help", "--version"):
                check(not result.stderr, "Startup diagnostic")
                for item in ("tmp", "home", "cache"):
                    check(not any((base/item).iterdir()), "Startup residue")
                allowed = {"tmp", "cache", "home"}
                if binary:
                    allowed.add(copied.name)
                check(set(os.listdir(base)) == allowed, "Unexpected startup files")
            if not answers:
                check(tmp not in result.stdout + result.stderr, "Fixture path leaked")
            return result.stdout

        if phase in ("all", "help"):
            check("install" in run("--help"), "Missing install help")
        if phase in ("all", "version"):
            version = tomllib.loads(Path("pyproject.toml").read_text())["project"]["version"]
            check(run("--version").strip() == version, "Wrong version")
        if phase in ("version", "help"):
            return
        root, work = base/"state", base/"workspace"
        fixture = base/"codex"
        fixture.write_text("#!/bin/sh\necho 'fixture 1.2.3'\n", encoding="ascii")
        fixture.chmod(0o700)
        config = dict(root=str(root), workspace=str(work), agent="codex", name="Synthetic",
                      paths={"codex":str(fixture)}, security="strict")
        source = base/"settings.json"
        source.write_text(json.dumps(config))
        opts = ["--config",str(source)]
        denied = run("install", *opts, expected=2)
        unsupported = "Unsupported ownership or isolation controls"
        reason = unsupported if os.name == "nt" else "Strict isolation unavailable"
        check(reason in denied, "Unexpected rejection reason")
        check(not root.exists() and not work.exists(), "Strict wrote state")
        config["security"] = "standard"
        source.write_text(json.dumps(config))
        if os.name == "nt":
            check(unsupported in run("install", *opts, expected=2), "Wrong Windows rejection")
            check(not root.exists() and not work.exists(), "Windows wrote state")
            return
        answers = ["Synthetic",str(root),"no",str(work),"no","standard","codex",str(fixture)] + [""]*6
        run("install","--dry-run",answers="\n".join(answers)+"\n")
        run("install", *opts, "--dry-run")
        check(not root.exists() and not work.exists(), "Dry run wrote state")
        run("install", *opts)
        installed = ["--root",str(root)]
        run("status", *installed)
        original = (root/"current").read_bytes()
        source.write_text(json.dumps(config | {"name": "Changed"}))
        run("configure", *opts)
        check((root/"current").read_bytes() != original, "Configure did not activate")
        run("rollback", *installed)
        check(json.loads((root/"current").read_bytes())[0] == json.loads(original)[0], "Rollback failed")
        run("upgrade", *installed)
        run("repair", *installed)
        check("1.2.3" in run("doctor", *installed), "Missing version")
        run("context", *installed)
        names = {f"{n}.md" for n in "AGENTS CLAUDE DECISIONS ARCHITECTURE PROJECT_STATUS TASKS".split()}
        check(set(os.listdir(work)) == names, "Missing templates")
        for note in work.iterdir():
            check("Synthetic" in note.read_text(), "Template substitution failed")
        run("uninstall", *installed, "--confirm", "--dry-run", expected=2)
        check(root.exists(), "Invalid uninstall changed state")
        run("uninstall", *installed, "--confirm")
        check((base/"state.archive").is_dir() and work.is_dir(), "Archive failed")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("binary", nargs="?", type=Path)
    parser.add_argument("--hosted", choices=evidence.TARGETS)
    args = parser.parse_args()
    if args.hosted and not args.binary:
        parser.error("Hosted tests require an executable")
    if args.binary:
        info = evidence.inspect(args.binary, args.hosted or evidence.host_target())
        if args.hosted:
            evidence.verify_manifest(args.binary)
            recorded = json.loads((args.binary.parent/"artifact.json").read_text())
            check(info == recorded, "Artifact changed before smoke")
    for phase in ("help", "version", "functional"):
        smoke(args.binary, bool(args.hosted), phase, info if args.hosted else None)
        print(phase, "passed")
    if args.binary:
        check(evidence.digest(args.binary) == info["sha256"], "Artifact changed during smoke")
