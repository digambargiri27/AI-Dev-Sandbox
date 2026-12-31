"""Build a fail-closed command prefix for hosted Unix smoke tests."""
import os
from pathlib import Path
import sys


def prefix(base, copied):
    if sys.platform == "linux":
        args = ["/usr/bin/bwrap", "--unshare-all", "--die-with-parent", "--new-session",
                "--cap-drop", "ALL", "--proc", "/proc", "--dev", "/dev"]
        for folder in ("/usr", "/bin", "/lib", "/lib64"):
            if Path(folder).is_dir():
                args.extend(["--ro-bind", folder, folder])
        return args + ["--bind", str(base), str(base), "--ro-bind", str(copied), str(copied),
                       "--chdir", str(base), "--remount-ro", "/", "--"]
    if sys.platform == "darwin":
        import json
        path = json.dumps(str(base))
        exe = json.dumps(str(copied))
        policy = f"""(version 1)
(allow default)
(deny file-read-data file-write* network* process-exec)
(allow process-exec (literal {exe}) (literal "/bin/sh") (literal "/bin/bash") (literal "/usr/sbin/sysctl") (literal {json.dumps(str(base/"codex"))}))
(allow file-read* (subpath "/System") (subpath "/usr") (subpath "/bin")
 (subpath "/private/var/db/dyld") (subpath "/dev") (subpath {path}))
(allow file-write* (subpath {path}) (literal "/dev/null"))
(deny file-write* (literal {exe}))
(deny network*)"""
        return ["/usr/bin/sandbox-exec", "-p", policy]
    if os.name == "nt":
        print("Windows functional checks only. Network and filesystem enforcement unavailable.")
        return []
    raise RuntimeError("Unsupported runner")
