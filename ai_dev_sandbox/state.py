import json
import os
import re
import secrets
from contextlib import ExitStack
from pathlib import Path

from . import security, gateway
from .config import require, validate, event


def read(path):
    require(path.is_file() and not path.is_symlink() and path.stat().st_size <= 65536,
            "Invalid input file")
    def unique(items):
        result = dict(items)
        require(len(result) == len(items), "Duplicate JSON field")
        return result

    return json.loads(path.read_bytes().decode("utf8"), object_pairs_hook=unique)


def write(path, data):
    with os.fdopen(os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "wb") as f:
        f.write(data)
        f.flush()
        os.fsync(f.fileno())


def active(root):
    security.owned(root, private=True)
    ids = read(root/"current")
    require(isinstance(ids, list) and 1 <= len(ids) <= 2 and
            all(isinstance(x, str) and re.fullmatch("g-[0-9a-f]{24}", x) for x in ids),
            "Invalid pointer")
    return ids


def load(root, name):
    folder = root/name
    security.owned(folder, private=True)
    c = validate(read(folder/"config.json"))
    require(Path(c["root"]) == root, "Wrong state directory")
    security.policy(c)
    return c, folder


def check_routes(c, folder):
    if c["agent"] != "codex":
        require(read(folder/"gateway.yaml") == gateway.routes(c), "Run repair")


def switch(root, ids):
    tmp = root/("pending-" + secrets.token_hex(12))
    write(tmp, json.dumps(ids).encode())
    tmp.replace(root/"current")


def commit(c, ids):
    security.policy(c)
    root = Path(c["root"])
    name = "g-" + secrets.token_hex(12)
    folder = root/name
    with ExitStack() as undo:
        def create(path):
            path.mkdir(mode=0o700)
            undo.callback(path.rmdir)

        def save(path, obj):
            data = json.dumps(obj).encode()
            require(len(data) <= 65536, "Configuration too large")
            write(path, data)
            undo.callback(path.unlink)

        if not ids:
            create(root)
        security.owned(root, private=True)
        create(folder)
        save(folder/"config.json", c)
        if c["agent"] != "codex":
            save(folder/"gateway.yaml", gateway.routes(c))
        if not ids and not c["reuse"]:
            create(Path(c["workspace"]))
        require(not ids or ids == active(root), "State changed")
        switch(root, [name] + ids[:1])
        undo.pop_all()
    event("configuration", "activated")


def context(c):
    work = Path(c["workspace"])
    security.owned(work)
    for name in "AGENTS CLAUDE ARCHITECTURE DECISIONS PROJECT_STATUS TASKS".split():
        source = Path(__file__).resolve().parent.parent/"templates"/(name+".md")
        data = source.read_text(encoding="utf8").replace("{{project}}", c["name"])
        try:
            write(work/source.name, data.encode())
        except FileExistsError:
            continue
