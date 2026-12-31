import hashlib
import os
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

from . import host, security
from .config import require, event


def vendor(a):
    security.ordinary()
    require(host.system() in ("macOS", "Linux") and a.tool in ("codex","claude","ollama"), "Unsupported vendor")
    source, folder = Path(a.source), Path(a.directory)
    security.clean(source)
    security.owned(folder, private=True)
    require(source.is_file(), "Expected regular file")
    with tempfile.NamedTemporaryFile(dir=folder) as f:
        with source.open("rb") as src:
            shutil.copyfileobj(src, f)
        f.flush()
        os.fsync(f.fileno())
        f.seek(0)
        require(hashlib.file_digest(f.file, "sha256").hexdigest() == a.digest, "Checksum mismatch")
        f.seek(0)
        magic = ["cffaedfe","feedfacf","cafebabe","cafebabf"] if host.system()=="macOS" else ["7f454c46"]
        require(f.read(4).hex() in magic, "Wrong executable format")
        os.fchmod(f.fileno(), 0o700)
        os.link(f.name, folder/a.tool)
    event("vendor", "installed")


def bootstrap(a):
    security.ordinary()
    dest, wheels = Path(a.destination), Path(a.wheels)
    require(Path(a.python).is_absolute(), "Absolute interpreter required")
    security.clean(dest)
    security.owned(dest.parent, private=True)
    security.owned(wheels, private=True)
    lock = wheels/"requirements.lock"
    security.clean(lock)
    require(lock.is_file() and lock.stat().st_size <= 65536, "Invalid lock")
    lines = lock.read_text(encoding="ascii").splitlines()
    require(any(x.startswith("litellm==") for x in lines) and all(
        re.fullmatch(r"[\w.-]+==[\w.+-]+( --hash=sha256:[a-f0-9]{64})+", x) for x in lines),
        "Reviewed wheel hashes required")
    dest.mkdir(mode=0o700)

    def execute(args, timeout):
        subprocess.run(args, timeout=timeout, env=host.environment() | {"PIP_CONFIG_FILE":os.devnull},
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)

    execute([a.python, "-I", "-m", "venv", dest],120)
    pip = [dest/"bin/python","-I","-m","pip","--isolated","--disable-pip-version-check"]
    execute(pip + ["install","--no-index","--no-deps","--only-binary=:all:","--require-hashes",
                   "--find-links",wheels,"-r",lock],600)
    execute(pip + ["check"],60)
    require(os.access(dest/"bin/litellm",os.X_OK), "Incomplete installation")
    event("bootstrap","installed")
