"""Exercise actual Linux namespace controls without granting privileges."""
from pathlib import Path
import os
import sys
import tempfile
from ai_dev_sandbox.security import probe

if __name__ == "__main__":
    if sys.platform != "linux" or not os.access("/usr/bin/bwrap", os.X_OK):
        raise SystemExit("Linux bubblewrap unavailable")
    with tempfile.TemporaryDirectory(dir=Path.cwd()) as folder:
        root, work = Path(folder)/"root", Path(folder)/"work"
        for p in (root, work):
            p.mkdir(mode=0o700)
        result = probe(dict(root=root, workspace=work))
        if result != 3 or any(root.iterdir()) or any(work.iterdir()):
            raise SystemExit("Unexpected certification or residue")
