import argparse
from pathlib import Path

from . import VERSION, config, host, state, gateway, launch, offline, security
from .config import require, event, Blocked


class UniqueOption(argparse.Action):
    def __call__(self, parser, namespace, values, option_string=None):
        if getattr(namespace, self.dest, None) is not None:
            parser.error("Repeated option " + option_string)
        setattr(namespace, self.dest, True if self.nargs == 0 else values)


def parser():
    p = argparse.ArgumentParser(
        prog="ai-dev-sandbox", allow_abbrev=False,
        epilog="Uninstall requires --confirm and archives state while preserving the workspace. "
               "Upgrade regenerates configuration only. Strict mode is unavailable.")
    p.add_argument("--version", action="version", version=VERSION)
    commands = p.add_subparsers(dest="command")
    for action in ("help", "version"):
        commands.add_parser(action)
    for action in ("install", "preflight", "configure"):
        sub = commands.add_parser(action, allow_abbrev=False)
        sub.add_argument("--config", type=Path, action=UniqueOption)
        sub.add_argument("--dry-run", action=UniqueOption, nargs=0)
    for action in ("status doctor verify infer-local test-local security-test context "
                   "serve pull login codex claude repair upgrade rollback uninstall").split():
        sub = commands.add_parser(action, allow_abbrev=False)
        sub.add_argument("--root", type=Path, action=UniqueOption)
        if action == "uninstall":
            sub.add_argument("--confirm", required=True, action=UniqueOption, nargs=0)
    for action, fields in (("vendor", "tool source digest directory"),
                           ("bootstrap", "python destination wheels")):
        sub = commands.add_parser(action, allow_abbrev=False)
        for field in fields.split():
            sub.add_argument(field)
        sub.add_argument("--confirm", required=True, action=UniqueOption, nargs=0)
    return p


def run(a):
    cmd = a.command
    if cmd in ("bootstrap", "vendor"):
        return getattr(offline, cmd)(a)
    setup = cmd in ("install", "configure", "preflight")
    if setup:
        c = config.validate(state.read(a.config)) if a.config else config.wizard()
        root = Path(c["root"])
    else:
        root = a.root or Path(config.defaults()["root"])
    security.ordinary()
    security.clean(root)
    ids, prev = [], None
    if root.exists():
        ids = state.active(root)
        prev, directory = state.load(root, ids[0])
    require(prev or cmd in ("install", "preflight"), "Install first")
    if setup:
        require(not prev or prev["workspace"] == c["workspace"], "Cannot move workspace")
        require(cmd != "install" or not prev or prev == c, "Use configure")
        host.preflight(c, bool(prev))
        if cmd != "preflight" and not a.dry_run and c != prev:
            state.commit(c, ids)
        return
    c = prev
    if cmd == "status":
        event("configuration", [c[k] for k in ("agent", "provider", "security")])
    elif cmd == "security-test":
        return security.probe(c)
    elif cmd == "context":
        state.context(c)
    elif cmd == "uninstall":
        target = root.with_name(root.name + ".archive")
        security.clean(target)
        require(not target.exists(), "Archive exists")
        root.rename(target)
    elif cmd == "rollback":
        require(len(ids) == 2, "No previous generation")
        prior, folder = state.load(root, ids[1])
        require(prior["workspace"] == c["workspace"], "Workspace changed")
        host.preflight(prior, True)
        state.check_routes(prior, folder)
        state.switch(root, ids[::-1])
    elif cmd in ("verify", "test-local", "infer-local"):
        gateway.verify(c, cmd)
    else:
        host.preflight(c, True)
        if cmd in ("repair", "upgrade"):
            state.commit(c, ids)
        else:
            state.check_routes(c, directory)
            if cmd == "doctor":
                host.versions(c)
            else:
                return launch.start(c, cmd, directory)


def main(argv=None):
    p = parser()
    a = p.parse_args(argv)
    if not a.command:
        a = p.parse_args(["install"])
    if a.command == "help":
        p.print_help()
        return 0
    if a.command == "version":
        print(VERSION)
        return 0
    try:
        return run(a) or 0
    except Blocked as error:
        event("operation", "blocked", "FAIL", "safe completion", str(error))
        return 2
    except (EOFError, KeyboardInterrupt):
        return 2
    except Exception as error:
        event("operation", type(error).__name__, "FAIL")
        return 1
