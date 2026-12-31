"""Review an explicit public source candidate without copying history or local build state."""
import hashlib
from pathlib import Path
import shutil
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]


def review():
    names = (ROOT/"publication-files.txt").read_text().splitlines()
    if not names or names != sorted(set(names)):
        raise SystemExit("Review publication file list")
    with tempfile.TemporaryDirectory(prefix="fixture-", dir=ROOT) as tmp:
        base = Path(tmp)
        stage = base/"candidate"
        stage.mkdir()
        env = dict(PATH="/usr/bin:/bin", HOME=tmp, TMPDIR=tmp, LANG="en_US.UTF-8")
        for name in names:
            path = Path(name)
            if path.is_absolute() or ".." in path.parts or not path.parts or path.as_posix() != name:
                raise SystemExit("Invalid candidate path")
            excluded = {".build-cache", ".audit", ".venv", "security-audit", ".security-audit",
                        "wheelhouse", "__pycache__", "build", "site", "dist", ".git"}
            if excluded.intersection(part.casefold() for part in path.parts) or name.lower().endswith(".whl"):
                raise SystemExit("Local build or audit material rejected")
            src = ROOT
            for part in path.parts:
                src /= part
                if src.is_symlink() or src.is_junction():
                    raise SystemExit("Linked candidate rejected")
            if not src.is_file() or src.stat().st_size >= 8_000_000:
                raise SystemExit("Unexpected candidate type or size")
            dest = stage/path
            dest.parent.mkdir(exist_ok=True, parents=True)
            shutil.copyfile(src,dest)

        def run(script, *args):
            subprocess.run(["ruby","--disable-gems","scripts/"+script+".rb",*args],
                           cwd=stage, env=env, check=True, timeout=90)

        run("scan")
        run("build", "--check")
        run("site")
        run("package")
        run("scan")
        dist = stage/"dist"
        for line in (dist/"SHA256SUMS").read_text().splitlines():
            sha, filename = line.split("  ")
            file = dist/filename
            if not file.resolve().is_relative_to(dist.resolve()) or hashlib.sha256(file.read_bytes()).hexdigest() != sha:
                raise SystemExit("Preview checksum mismatch")
        print("Preview checksums verified. Scope excludes native artifacts and Git history.")


if __name__ == "__main__":
    review()
