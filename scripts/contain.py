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


def mac_controls(base, copied, env, policy):
    """Use the existing synthetic agent slot, without changing the executable allowlist."""
    import socket
    import tempfile
    if sys.platform != "darwin" or policy != prefix(base, copied):
        raise RuntimeError("Unexpected probe policy")
    probe = base / "codex"
    payload = base / "payload.dylib"
    extracted = base / "tmp/extracted.dylib"
    source = Path(__file__).with_name("macos_probe.c").resolve(strict=True)
    with tempfile.TemporaryDirectory(prefix="controls-", dir=base.parent) as tmp:
        outside = Path(tmp)
        canary = outside / "protected"
        canary.write_bytes(b"synthetic")
        if not os.access("/usr/bin/true", os.X_OK) or not os.access(canary, os.R_OK | os.W_OK):
            raise RuntimeError("Invalid negative control")
        library = outside / "fixture.c"
        library.write_text("int fixture_symbol(void) { return 1; }\n")
        tool_env = dict(env, TMPDIR=tmp, HOME=tmp)
        try:
            for args in ([source, "-o", probe], ["-dynamiclib", library, "-o", payload]):
                result = bounded(["/usr/bin/clang", "-arch", "arm64", *args],
                                 env=tool_env, cwd=outside, timeout=40)
                if result.returncode:
                    raise RuntimeError("Synthetic control compilation failed")
            # Only the synthetic positive control runs without the candidate profile.
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as listener:
                listener.settimeout(2)
                listener.bind(("127.0.0.1", 0))
                listener.listen(1)
                port = str(listener.getsockname()[1])
                positive = bounded([str(probe), "--positive", port], cwd=base, env=env, timeout=5)
                if positive.returncode or positive.stdout != b"connected\n" or positive.stderr:
                    raise RuntimeError("Loopback positive control unavailable")
                connection, peer = listener.accept()
                with connection:
                    connection.settimeout(2)
                    if peer[0] != "127.0.0.1" or connection.recv(1) != b"X":
                        raise RuntimeError("Loopback positive control mismatch")
                result = bounded([*policy, str(probe), str(canary), str(copied), port],
                                 cwd=base, env=env, timeout=15)
            if (result.returncode or result.stdout != b"controls passed\n" or result.stderr
                    or canary.read_bytes() != b"synthetic" or not extracted.is_file()
                    or extracted.is_symlink() or extracted.read_bytes() != payload.read_bytes()):
                raise RuntimeError(f"Blocked macOS controls, exit {result.returncode}")
            print("Sandbox fixture I/O, protected access, bind/connect denial, exec, temporary loading and IPC passed")
        finally:
            probe.unlink(missing_ok=True)
            payload.unlink(missing_ok=True)
            extracted.unlink(missing_ok=True)


def _exited(pid):
    # Observe without reaping. The child reserves its PID/PGID until the final wait.
    info = os.waitid(os.P_PID, pid, os.WEXITED | os.WNOHANG | os.WNOWAIT)
    return info is not None and info.si_pid == pid


def _collect(proc, timeout, cancelled):
    import selectors
    import time
    deadline = time.monotonic() + timeout
    streams = [bytearray(), bytearray()]
    with selectors.DefaultSelector() as selector:
        for pipe, buf in zip((proc.stdout, proc.stderr), streams):
            selector.register(pipe, selectors.EVENT_READ, buf)
        while True:
            if cancelled:
                raise RuntimeError("Qualification interrupted")
            if time.monotonic() >= deadline:
                raise RuntimeError("Qualification process timed out")
            done = _exited(proc.pid)
            if not selector.get_map():
                if done:
                    return tuple(map(bytes, streams))
                time.sleep(0.02)
                continue
            events = selector.select(0.1)
            if done and not events:
                raise RuntimeError("Unexpected descendant retained a pipe")
            for key, _ in events:
                data = os.read(key.fd, 65536)
                if not data:
                    selector.unregister(key.fileobj)
                key.data.extend(data)
                if len(key.data) > 1024 * 1024:
                    raise RuntimeError("Qualification output limit exceeded")


def _finish(proc, failed):
    import signal
    import time
    # Single owner, no poll(), communicate(), external reaper or signalling after wait().
    if proc.returncode is not None or proc.pid <= 1:
        raise RuntimeError("Lost qualification process ownership")
    try:
        if failed and not _exited(proc.pid):
            os.killpg(proc.pid, signal.SIGTERM)
            until = time.monotonic() + 0.5
            while not _exited(proc.pid) and time.monotonic() < until:
                time.sleep(0.02)
        # Also sweep same-group workers that closed all pipes on a normal exit.
        _exited(proc.pid)
        os.killpg(proc.pid, signal.SIGKILL)
    except ProcessLookupError:
        pass
    finally:
        proc.stdout.close()
        proc.stderr.close()
        proc.wait(timeout=5)


def bounded(command, *, cwd, env, timeout, stdin=b""):
    import signal
    import subprocess
    import tempfile
    if os.name != "posix":
        return subprocess.run(command, cwd=cwd, env=env, timeout=timeout,
                              input=stdin, capture_output=True)
    # Single-threaded harness. Defer interrupts through spawn and final group cleanup.
    if signal.getsignal(signal.SIGCHLD) != signal.SIG_DFL or not all(
            hasattr(os, name) for name in ("waitid", "WNOWAIT", "P_PID", "killpg")):
        raise RuntimeError("Cannot supervise child safely")
    cancelled = []
    handlers = {}
    try:
        for sig in (signal.SIGINT, signal.SIGTERM, signal.SIGHUP):
            handlers[sig] = signal.signal(sig, lambda signum, frame: cancelled.append(signum))
        with tempfile.TemporaryFile(dir=cwd) as source:
            source.write(stdin)
            source.seek(0)
            proc = subprocess.Popen(command, cwd=cwd, env=env, start_new_session=True,
                                    stdin=source, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
            failed = True
            try:
                stdout, stderr = _collect(proc, timeout, cancelled)
                failed = False
            finally:
                _finish(proc, failed)
        if cancelled:
            raise RuntimeError("Qualification interrupted")
        return subprocess.CompletedProcess(command, proc.returncode, stdout, stderr)
    finally:
        for sig, handler in handlers.items():
            signal.signal(sig, handler)
