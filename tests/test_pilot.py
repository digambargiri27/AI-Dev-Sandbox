"""Offline contracts for the gated pilot. No Apple tools or sandbox launched."""
import contextlib
import io
import json
import os
from pathlib import Path
import stat
import struct
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import Mock, call, patch

from scripts import check_build, contain, evidence, plan_ci, preflight, smoke


class Pilot(unittest.TestCase):
    def setUp(self):
        self.base = Path(self.enterContext(tempfile.TemporaryDirectory(dir=Path.cwd())))

    def test_image_drift_diagnostics(self):
        for cpu, (_, _, _, version, _) in preflight.HOSTS.items():
            preflight.check_image(cpu, version)
            for observed, safe in (("20270102.1234.1", "20270102.1234.1"),
                                   ("", "missing"), ("private\n::warning::", "invalid")):
                with contextlib.redirect_stderr(io.StringIO()) as log, self.assertRaises(ValueError):
                    preflight.check_image(cpu, observed)
                import json
                self.assertEqual(json.loads(log.getvalue()), {"expectedImage": version, "observedImage": safe})

    def test_host_pip_advisory(self):
        for good in ("26.2", "26.2.0", "26.3.1"):
            preflight.check_pip(good)
        for bad in ("", "25.3", "26.1.2", "26.1.99", "26.2rc1", "26.2.0.dev1", "26.2+local"):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                preflight.check_pip(bad)

    def test_tool_acceptance(self):
        for cpu, tools in (("arm64", dict(xcode="16.4", clang="17.0.0", sdk="15.5", pwsh="7.6.11")),
                           ("x64", dict(ruby="3.2.3", pwsh="7.6.10"))):
            report = {key: {"version": value} for key, value in tools.items()}
            report.update(git={"path": "/usr/bin/git", "version": "2.56.1"},
                          gitOnPath={"version": "2.56.1"})
            preflight.check_tools(cpu, report)
            for key in report:
                with self.subTest(key=key), self.assertRaises(ValueError):
                    preflight.check_tools(cpu, report | {key: report[key] | {"version": "0.0"}})
            report["git"].update(apple=True, version="2.29")
            if cpu == "arm64":
                preflight.check_tools(cpu, report)
            else:
                with self.assertRaises(ValueError):
                    preflight.check_tools(cpu, report)
            report["git"]["path"] = "unexpected"
            with self.assertRaises(ValueError):
                preflight.check_tools(cpu, report)

    def test_interpreter_profiles(self):
        for cpu, values in preflight.HOSTS.items():
            system, arch, version, _, abi = values
            valid = [cpu, "cpython", version, system, arch, 64, abi, 0]
            preflight.validate(*valid)
            for idx, bad in [(1, "pypy"), (2, "3.14.0"), (3, "Windows"), (4, "i386"),
                             (5, 32), (6, abi.replace("314", "314t")), (7, 1)]:
                mutated = valid.copy()
                mutated[idx] = bad
                with self.subTest(cpu=cpu, mutation=idx), self.assertRaises(ValueError):
                    preflight.validate(*mutated)
        preflight.check_tags(preflight.MAC_TAGS)
        with self.assertRaises(ValueError):
            preflight.check_tags({"cp314-cp314-macosx_15_0_x86_64", "py3-none-any"})

    @unittest.skipIf(os.name == "nt", "Unix pilot only")
    def test_cache_boundary(self):
        cache = self.base / "cache"
        work = self.base / "work"
        work.mkdir()
        with contextlib.chdir(work):
            for cpu, suffix in [("x64", "3.14.10/x64"), ("arm64", "3.14.11/arm64")]:
                tool = cache / "Python" / suffix / "bin/python3"
                cache.mkdir(exist_ok=True)
                tool.parent.mkdir(parents=True)
                with contextlib.redirect_stderr(io.StringIO()) as err, self.assertRaises(ValueError):
                    preflight.select(cache, cpu)
                self.assertIn("expected interpreter missing", err.getvalue())
                tool.touch(mode=0o700)
                self.assertEqual(preflight.select(cache, cpu), tool)
                tool.unlink()
                outside = work / cpu
                outside.touch(mode=0o700)
                tool.symlink_to(outside)
                with contextlib.redirect_stderr(io.StringIO()) as err, self.assertRaises(ValueError):
                    preflight.select(cache, cpu)
                self.assertIn("interpreter cache boundary", err.getvalue())
                tool.unlink()
                tool.symlink_to(work / "dangling")
                with contextlib.redirect_stderr(io.StringIO()) as err, self.assertRaises(ValueError):
                    preflight.select(cache, cpu)
                self.assertIn("interpreter link unresolved", err.getvalue())

    def _framework_walk(self, stop=None, mode=None, destination=None):
        root = Path("/synthetic/cache")
        candidate = root / "Python/3.14.11/arm64/bin/python3"
        folder = Path("/Library/Frameworks/Python.framework/Versions/3.14/bin")
        alias = folder / "python3"
        final = folder / "python3.14"
        links = {candidate.parent: str(folder), alias: "python3.14"}
        paths = [*reversed(candidate.parents), *reversed(folder.parents[:-1]), folder, alias, final]
        cutoff = len(paths) if stop is None else paths.index(stop) + 1

        def metadata(path):
            kind = stat.S_IFLNK if path in links else stat.S_IFDIR
            if path == final:
                kind = stat.S_IFREG
            if path == stop and destination is None:
                if mode is None:
                    raise FileNotFoundError("private")
                kind = mode
            return Mock(st_uid=501, st_gid=20, st_mode=kind | 0o755)

        def readlink(path):
            return destination if path == stop else links[path]

        out = io.StringIO()
        with (
            patch.object(Path, "lstat", autospec=True, side_effect=metadata) as inspect,
            patch("os.readlink", side_effect=readlink) as read,
            patch.object(Path, "resolve", side_effect=AssertionError),
            patch("subprocess.Popen", side_effect=AssertionError), contextlib.redirect_stderr(out),
        ):
            preflight.framework_metadata(candidate, root)
        visited = paths[:cutoff]
        self.assertEqual(inspect.call_args_list, [call(path) for path in visited])
        self.assertEqual(read.call_args_list, [call(path) for path in visited if path in links
                                               and (path != stop or destination is not None)])
        self.assertNotRegex(out.getvalue(), r"/|synthetic|private|::")
        report = json.loads(out.getvalue())
        self.assertEqual(report["acl"], "unavailable")
        self.assertEqual(len(report["interpreterMetadata"]), cutoff)
        return report["interpreterMetadata"]

    def test_framework_metadata_expected_chain_and_failure(self):
        rows = self._framework_walk()
        self.assertTrue(all(row["expected"] for row in rows))
        self.assertEqual([r["label"] for r in rows if r.get("linkMatches")], ["cache-bin", "python3-alias"])
        self.assertEqual(rows[-1], dict(label="python3.14", type="file", expected=True,
                                        uid=501, gid=20, mode="0o755"))
        missing = self._framework_walk(Path("/Library/Frameworks/Python.framework/Versions"))
        self.assertEqual(missing[-1], {"label": "versions", "status": "unavailable"})

    def test_framework_metadata_redacts_and_stops_on_wrong_link(self):
        cache_bin = Path("/synthetic/cache/Python/3.14.11/arm64/bin")
        alias = Path("/Library/Frameworks/Python.framework/Versions/3.14/bin/python3")
        for path, target in ((cache_bin, "/private/::warning::"), (cache_bin, "../bin"),
                             (alias, "python3"), (alias, "python3.13")):
            with self.subTest(path=path, target=target):
                self.assertFalse(self._framework_walk(path, destination=target)[-1]["linkMatches"])

    def test_framework_metadata_stops_at_cache_ancestor_symlink(self):
        row = self._framework_walk(Path("/synthetic"), stat.S_IFLNK)[-1]
        self.assertEqual(row["label"], "cache-ancestor-1")
        self.assertFalse(row["expected"])

    def test_framework_metadata_stops_at_wrong_directory_type(self):
        for path in ("/synthetic/cache", "/Library/Frameworks"):
            row = self._framework_walk(Path(path), stat.S_IFREG)[-1]
            self.assertEqual(row["type"], "file")
            self.assertFalse(row["expected"])

    def test_framework_unexpected_framework_links(self):
        for path in ("/Library/Frameworks", "/Library/Frameworks/Python.framework/Versions/3.14/bin/python3.14"):
            row = self._framework_walk(Path(path), stat.S_IFLNK)[-1]
            self.assertEqual(row["type"], "link")
            self.assertFalse(row["expected"])

    def test_framework_invalid_roots_and_candidate(self):
        suffix = "Python/3.14.11/arm64/bin/python3"
        with patch.object(Path, "lstat") as inspect:
            for root in (Path("/"), Path("relative"), Path("/a/../b"), Path("/" + "a/" * 16)):
                with contextlib.redirect_stderr(io.StringIO()) as err:
                    preflight.framework_metadata(root / suffix, root)
                self.assertEqual(json.loads(err.getvalue())["interpreterMetadata"][0]["status"], "unavailable")
            with self.assertRaisesRegex(ValueError, "candidate mismatch"):
                preflight.framework_metadata(Path("/cache/other"), Path("/cache"))
            inspect.assert_not_called()

    def _selection_external_link(self, cpu="arm64"):
        cache = self.base / cpu
        work = self.base / (cpu + "-work")
        work.mkdir()
        candidate = cache / "Python" / preflight.HOSTS[cpu][2] / cpu / "bin/python3"
        candidate.parent.mkdir(parents=True)
        dest = work / "python"
        dest.write_text("synthetic")
        candidate.symlink_to(dest)
        return cache, candidate, work

    def test_framework_environment_gate(self):
        image = preflight.HOSTS["arm64"][3]
        for cpu in ("arm64", "x64"):
            cache, _, work = self._selection_external_link(cpu)
            for system, machine, version in (("linux", "arm64", image), ("darwin", "x86_64", image),
                                             ("darwin", "arm64", "wrong"), ("darwin", "arm64", image)):
                with (
                    self.subTest(cpu=cpu, system=system, machine=machine, image=version),
                    patch.object(preflight, "framework_metadata") as diag,
                    patch.object(preflight.sys, "platform", system),
                    patch.object(preflight.platform, "machine", return_value=machine),
                    patch.dict(os.environ, ImageVersion=version), contextlib.chdir(work),
                    contextlib.redirect_stderr(io.StringIO()),
                ):
                    with self.assertRaisesRegex(ValueError, "interpreter cache boundary"):
                        preflight.select(cache, cpu)
                    self.assertEqual(diag.call_count, int(cpu == "arm64" and system == "darwin"
                                                          and machine == "arm64" and version == image))

    def test_framework_diagnostic_failure_keeps_selection_rejected(self):
        cache, candidate, work = self._selection_external_link()
        with (
            patch.object(preflight.sys, "platform", "darwin"),
            patch.object(preflight.platform, "machine", return_value="arm64"),
            patch.dict(os.environ, ImageVersion=preflight.HOSTS["arm64"][3]),
            patch.object(preflight, "framework_metadata", side_effect=RuntimeError("private")) as diag,
            contextlib.chdir(work), contextlib.redirect_stdout(io.StringIO()) as out,
            contextlib.redirect_stderr(io.StringIO()) as err,
        ):
            with self.assertRaisesRegex(ValueError, "interpreter cache boundary"):
                preflight.select(cache, "arm64")
        diag.assert_called_once_with(candidate, cache)
        self.assertEqual(out.getvalue(), "")
        self.assertEqual(list(map(json.loads, err.getvalue().splitlines())), [
            {"interpreterMetadata": "unavailable", "acl": "unavailable"},
            {"interpreterSelection": "interpreter cache boundary"}])

    def test_selection_cli_rejects_external_candidate(self):
        cache, _, work = self._selection_external_link("x64")
        result = subprocess.run(
            [sys.executable, "-ISB", preflight.__file__, "x64", "select"], cwd=work,
            env={"RUNNER_TOOL_CACHE": str(cache), "ImageVersion": preflight.HOSTS["x64"][3]},
            stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=10)
        self.assertEqual(result.returncode, 1)
        self.assertEqual(result.stdout, "")
        self.assertEqual(result.stderr.splitlines(), [
            '{"interpreterSelection": "interpreter cache boundary"}',
            "Preflight failed (select, ValueError)"])

    def test_selection_rejects_line_breaks(self):
        work = self.base / "work"
        work.mkdir()
        for char in ("\r", "\n"):
            cache = self.base / ("cache" + char)
            cache.mkdir()
            with (
                contextlib.chdir(work), contextlib.redirect_stderr(io.StringIO()),
                self.assertRaisesRegex(ValueError, "interpreter path format"),
            ):
                preflight.select(cache, "arm64")

    def test_preflight_budget_and_image(self):
        with patch.dict(os.environ, {"ImageVersion": "unreviewed"}), self.assertRaises(ValueError):
            preflight.probe("arm64", "host")
        stats = "page size of 16384 bytes\nPages free: 65536.\nPages inactive: 0.\nPages speculative: 0."
        with patch.object(preflight, "output", return_value=stats), patch("shutil.disk_usage") as usage:
            usage.return_value.free = 3*1024**3
            self.assertEqual(preflight.resources("arm64", 300)["availableMiB_estimate"], 1024)
            with self.assertRaises(ValueError):
                preflight.resources("arm64", 10)
            usage.return_value.free = 1
            with self.assertRaises(ValueError):
                preflight.resources("arm64", 300)

    def test_audit_inventory(self):
        lock = check_build.records("requirements-audit-macos-arm64.lock")
        installed = {key: value[0] for key, value in lock.items()}
        normalized = check_build.installed_inventory((n.upper().replace("-", "_"), v)
                                                      for n, v in installed.items())
        with contextlib.redirect_stdout(io.StringIO()):
            check_build.verify_audit(normalized, lock)
        with self.assertRaises(ValueError):
            check_build.installed_inventory([("Pip.Audit", "1"), ("pip_audit", "2")])
        for bad in (dict(list(installed.items())[1:]), installed | {"test": "1"},
                    installed | {"pip-audit": "0"}):
            with self.assertRaises(ValueError):
                check_build.verify_audit(bad, lock)

    def test_lock_substitution(self):
        root = Path.cwd()
        names = ["requirements-macos-arm64.lock", "requirements-audit-macos-arm64.lock",
                 "requirements-pip.lock"]
        for name in names:
            (self.base/name).write_bytes((root/name).read_bytes())
        with contextlib.chdir(self.base):
            for name in names:
                original = Path(name).read_bytes()
                Path(name).write_bytes(original + b"\n")
                with self.assertRaises(ValueError):
                    plan_ci.eligible("macos-arm64")
                Path(name).write_bytes(original)
            if os.name != "nt":
                Path(names[1]).unlink()
                Path(names[1]).symlink_to(root/names[1])
                with self.assertRaises(ValueError):
                    plan_ci.eligible("macos-arm64")

    def test_signature_required(self):
        exe = self.base / "candidate"
        exe.write_bytes(struct.pack("<4I", 0xfeedfacf, 0x100000c, 0, 2) + bytes(1024**2))
        exe.chmod(0o700)
        ok = subprocess.CompletedProcess([], 0, stderr=b"Signature=adhoc\nCDHash="+b"a"*40+b"\n")
        with patch.object(evidence, "host_target", return_value="macos-arm64"), \
                patch("subprocess.run", return_value=ok) as run, contextlib.redirect_stdout(io.StringIO()):
            info = evidence.inspect(exe, "macos-arm64")
            self.assertTrue(info["signature"]["strict"])
            self.assertEqual(run.call_args_list[0].args[0][:3], ["/usr/bin/codesign", "--verify", "--strict"])
            for code in (0, 1):
                run.return_value = subprocess.CompletedProcess([], code, stderr=b"untrusted")
                with self.assertRaises(ValueError):
                    evidence.inspect(exe, "macos-arm64")
        exe.write_bytes(struct.pack("<4I", 0xfeedfacf, 0x100000c, 0, 6).ljust(64, b"\0"))
        with self.assertRaises(ValueError):
            evidence.architecture(exe)

    def test_embedded_inventory(self):
        class Archive:
            toc = {"pyi_rth_inspect": (), "z.pyz": ()}

            def open_embedded_archive(self, name):
                class Modules:
                    toc = {"module": ()}

                    def extract(self, name, raw):
                        return b"module" if raw else None
                return Modules()

            def extract(self, name):
                return b"payload"
        entry, nested = evidence.archive_files(Archive())
        self.assertEqual(nested["components"][0]["name"], "module")
        self.assertEqual(entry["licenses"][0]["license"]["id"], "Apache-2.0")
        self.assertEqual(len(entry["hashes"][0]["content"]), 64)
        Archive.toc = {"../unexpected": ()}
        with self.assertRaises(ValueError):
            evidence.archive_files(Archive())

    def test_probe_policy_and_cleanup(self):
        base = self.base / "fixture"
        base.mkdir()
        env = smoke.environment(base)
        copied = base / "binary"
        copied.touch()
        with patch("sys.platform", "darwin"), patch("os.access", return_value=True):
            policy = contain.prefix(base, copied)
            self.assertIn("(deny network*)", policy[-1])
            self.assertIn("(deny file-write* (literal", policy[-1])
            for status in (0, 7, 17, 18, 11, "positive", "peer"):
                def result(cmd, **kwargs):
                    if cmd[0] == "/usr/bin/clang":
                        Path(cmd[-1]).touch()
                        return subprocess.CompletedProcess([], 0)
                    if cmd[1] == "--positive":
                        self.assertEqual(cmd, [str(base/"codex"), "--positive", "45321"])
                        return subprocess.CompletedProcess([], int(status == "positive"), b"connected\n", b"")
                    self.assertNotIn(status, ("positive", "peer"))
                    self.assertEqual(cmd[-1], "45321")
                    (base/"tmp/extracted.dylib").touch()
                    self.assertEqual(cmd[:3], policy)
                    self.assertEqual(kwargs["env"], env)
                    return subprocess.CompletedProcess([], status, b"controls passed\n", b"")
                with patch.object(contain, "bounded", side_effect=result), patch("socket.socket") as socket, \
                        contextlib.redirect_stdout(io.StringIO()):
                    listener = socket.return_value.__enter__.return_value
                    listener.getsockname.return_value = ("127.0.0.1", 45321)
                    from unittest.mock import MagicMock
                    peer = MagicMock()
                    peer.recv.return_value = b"?" if status == "peer" else b"X"
                    listener.accept.return_value = (peer, ("127.0.0.1", 10000))
                    with (self.assertRaises(RuntimeError) if status else contextlib.nullcontext()):
                        contain.mac_controls(base, copied, env, policy)
                self.assertFalse((base/"codex").exists())
                self.assertFalse((base/"payload.dylib").exists())
                self.assertFalse(list((base/"tmp").iterdir()))
                self.assertEqual(list(self.base.iterdir()), [base])

    def test_smoke_does_not_fall_back(self):
        exe = self.base / "binary"
        exe.write_bytes(b"synthetic")
        with patch("sys.platform", "darwin"), patch.object(contain, "mac_controls",
                  side_effect=RuntimeError("blocked")) as controls, patch.object(smoke, "invoke") as launch:
            with self.assertRaises(RuntimeError):
                smoke.smoke(exe, True, "help", {"target": "macos-arm64"})
            launch.assert_not_called()
            self.assertFalse(controls.call_args.args[0].exists())

    @unittest.skipUnless(os.name == "posix", "Unix pilot only")
    def test_bounded_group_lifetime(self):
        import signal
        for failure in (None, RuntimeError("timeout"), KeyboardInterrupt()):
            with patch("subprocess.Popen") as spawn, patch("os.killpg") as stop, \
                    patch.object(contain, "_exited", side_effect=[False, True, True]), \
                    patch.object(contain, "_collect", side_effect=failure, return_value=(b"ok", b"")):
                proc = spawn.return_value
                proc.pid, proc.returncode = 4321, None
                proc.wait.side_effect = lambda timeout: setattr(proc, "returncode", 0)
                if failure:
                    with self.assertRaises(type(failure)):
                        smoke.invoke(["fixture"], self.base, {}, "")
                else:
                    self.assertEqual(smoke.invoke(["fixture"], self.base, {}, "").stdout, "ok")
                self.assertTrue(spawn.call_args.kwargs["start_new_session"])
                signals = ([signal.SIGTERM] if failure else []) + [signal.SIGKILL]
                self.assertEqual(stop.call_args_list, [call(4321, sig) for sig in signals])
                proc.wait.assert_called_once_with(timeout=5)
                proc.poll.assert_not_called()

    @unittest.skipUnless(os.name == "posix", "Unix pilot only")
    def test_no_signal_after_reap_or_ownership_loss(self):
        with patch("os.killpg") as stop:
            child = Mock(pid=4321, returncode=0)
            with self.assertRaises(RuntimeError):
                contain._finish(child, False)
            child.returncode = None
            with patch.object(contain, "_exited", side_effect=ChildProcessError), self.assertRaises(ChildProcessError):
                contain._finish(child, False)
            stop.assert_not_called()

    def test_signal_denial_blocks_even_after_success(self):
        child = Mock(pid=4321, returncode=None)
        with patch.object(contain, "_exited", return_value=True), patch("os.killpg", side_effect=PermissionError):
            with self.assertRaises(PermissionError):
                contain._finish(child, False)
        child.wait.assert_called_once_with(timeout=5)

    def test_ipc_cleanup_contract(self):
        source = Path("scripts/macos_probe.c").read_text()
        operations = ("sigprocmask(SIG_BLOCK", "semget(IPC_PRIVATE", "GETVAL", "IPC_RMID",
                      "errno == EINTR", "sigprocmask(SIG_SETMASK")
        positions = [source.index(item) for item in operations]
        self.assertEqual(positions, sorted(positions))
        self.assertNotIn("return ", source[positions[1]:positions[-1]])

    def test_collect_failures(self):
        with patch("selectors.DefaultSelector") as factory, patch.object(contain, "_exited", return_value=True):
            selector = factory.return_value.__enter__.return_value
            selector.select.return_value = []
            for limit, cancel, error in ((0, [], "timed out"), (1, [1], "interrupted"), (1, [], "descendant")):
                with self.assertRaisesRegex(RuntimeError, error):
                    contain._collect(Mock(), limit, cancel)

    def test_workflow_order(self):
        workflow = Path(".github/workflows/check.yml").read_text()
        for before, after in [("-ProbeOnly", "ruby scripts/build.rb"), ("preflight.py arm64 audit", "--python $audit"),
                              ("check_build.py --audit", "scripts/freeze.py"),
                              ("preflight.py arm64 runtime", "--hosted")]:
            self.assertLess(workflow.index(before), workflow.index(after))
