import contextlib
import io
import json
import os
from pathlib import Path
import struct
import tempfile
import unittest
from unittest.mock import patch

from scripts import check_build, contain, evidence, plan_ci, smoke
from ai_dev_sandbox import cli


class Qualification(unittest.TestCase):
    def setUp(self):
        self.base = Path(self.enterContext(tempfile.TemporaryDirectory(dir=Path.cwd())))
        self.file = self.base/"fixture"

    def test_build_inventory(self):
        inventory = check_build.pins("requirements-macos-arm64.lock")
        with contextlib.redirect_stdout(io.StringIO()):
            check_build.verify(inventory, exact=True)
        for change in ({"pip": "26.1.2"}, {"pyinstaller": "0"}, {"unexpected": "1"}):
            with self.assertRaises(SystemExit):
                check_build.verify(inventory | change, exact=True)

    def test_hash_lock(self):
        lock = Path("requirements-macos-arm64.lock")
        lines = lock.read_text().splitlines()
        self.assertEqual(len(lines), 7)
        self.assertIn(Path("requirements-pip.lock").read_text().strip(), lines)
        invalid = self.base/"bad.lock"
        for bad in (lines[0].split()[0], lines[0][:-1], lines[0]+"0",
                    lines[0].replace("sha256", "md5"), lines[0]+"\n"+lines[0]):
            invalid.write_text(bad)
            with self.assertRaises(ValueError):
                check_build.records(invalid)
        inventory = check_build.pins(lock)
        for bad in (lines[:-1], [line.split(":")[0]+":"+"0"*64
                                if line.startswith("pip==") else line for line in lines]):
            invalid.write_text("\n".join(bad))
            records = check_build.records
            with patch.object(check_build, "records", side_effect=lambda f: records(
                    invalid if Path(f) == lock else f)), self.assertRaises(SystemExit):
                check_build.verify(inventory, exact=True)

    def test_platform_lock_scope(self):
        workflow = Path(".github/workflows/check.yml").read_text()
        self.assertIn("needs.source.outputs.native_ready == 'true'", workflow)
        self.assertNotIn("requirements-build.txt", workflow)
        self.assertNotIn("pip-audit", workflow)
        self.assertIn('require-hashes -r "requirements-$env:TARGET.lock"', workflow)
        self.assertIn('require-hashes -r "requirements-audit-$env:TARGET.lock"', workflow)
        self.assertLess(workflow.index("--check-target"), workflow.index(" install "))
        self.assertLess(workflow.index("requirements-audit-"), workflow.index("scripts/freeze.py"))
        installs = [line for line in workflow.splitlines() if " install " in line]
        self.assertEqual(len(installs), 4)
        for line in installs:
            self.assertIn("--only-binary=:all:", line)
            self.assertIn("--require-hashes", line)
        with contextlib.redirect_stdout(io.StringIO()):
            check_build.verify(check_build.pins("requirements-pip.lock") |
                               check_build.pins("requirements-build.txt"), exact=False)

    def test_approved_lock_integrity(self):
        path = Path("requirements-macos-arm64.lock")
        digest = plan_ci.BUILD_LOCKS["macos-arm64"]
        self.assertEqual(len(plan_ci.verified_lock(path, digest, "pyinstaller")), 7)
        with self.assertRaises(ValueError):
            plan_ci.verified_lock(path, digest, "pip-audit")
        with self.assertRaises(ValueError):
            plan_ci.verified_lock(self.file, digest, "pyinstaller")
        self.file.write_bytes(path.read_bytes() + b"\n")
        with self.assertRaises(ValueError):
            plan_ci.verified_lock(self.file, digest, "pyinstaller")

    def test_macos_arm64_audit_candidate(self):
        lock = Path("requirements-audit-macos-arm64.lock")
        digest = "00446c273a442c8b8824e9c49765f575925aaddb3dd8212a852ba71fec001edf"
        entries = plan_ci.verified_lock(lock, digest, "pip-audit")
        self.assertEqual(len(entries), 28)
        self.assertEqual(entries["pip-audit"][0], "2.10.1")
        self.assertEqual(entries["pip"], check_build.records("requirements-pip.lock")["pip"])
        self.assertIn(lock.name, Path("publication-files.txt").read_text().splitlines())
        self.assertEqual(plan_ci.AUDIT_LOCKS, {"macos-arm64": digest})
        self.assertTrue(plan_ci.eligible("macos-arm64"))

        bad = self.base / "bad.lock"
        first, rest = lock.read_text().split("\n", 1)
        bad.write_text(first.split()[0] + "\n" + rest)
        with self.assertRaises(ValueError):
            check_build.records(bad)
        bad.write_text(first.split(":")[0] + ":" + "0"*64 + "\n" + rest)
        with self.assertRaisesRegex(ValueError, "Unapproved lock contents"):
            plan_ci.verified_lock(bad, digest, "pip-audit")

    def test_missing_lock_files_block_native_planning(self):
        target = "macos-arm64"
        runner = evidence.TARGETS[target]
        with contextlib.chdir(self.base), patch.dict(plan_ci.AUDIT_LOCKS, {target: "0"*64}):
            with self.assertRaisesRegex(ValueError, "Missing or linked lock: requirements-macos-arm64"):
                plan_ci.matrix(["ubuntu-24.04", runner])
            original = Path(__file__).resolve().parents[1]/"requirements-macos-arm64.lock"
            Path(original.name).write_bytes(original.read_bytes())
            with self.assertRaisesRegex(ValueError, "Missing or linked lock: requirements-audit-macos-arm64"):
                plan_ci.matrix(["ubuntu-24.04", runner])

    def test_no_native_targets_without_approved_pairs(self):
        with patch.dict(plan_ci.AUDIT_LOCKS, clear=True), contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(plan_ci.matrix(list(evidence.TARGETS.values())), [])

    def test_pip_bootstrap(self):
        workflow = Path(".github/workflows/check.yml").read_text()
        interpreter = Path("scripts/interpreter.ps1").read_text()
        self.assertIn("venv --without-pip .venv", interpreter)
        self.assertIn("venv --without-pip .audit", workflow)
        self.assertEqual(workflow.count("--require-hashes -r requirements-pip.lock"), 2)
        self.assertEqual(workflow.count("scripts/check_build.py --pip-only"), 3)

    def test_publication_scope(self):
        names = Path("publication-files.txt").read_text().splitlines()
        self.assertIn("requirements-pip.lock", names)
        self.assertEqual(names, sorted(set(names)))
        for name in names:
            self.assertNotRegex(name.lower(), r"(^|/)(\.venv|\.audit|\.build-cache|security-audit|wheelhouse)/|\.whl$")

    def test_headers(self):
        for i, arch in enumerate(("x64", "arm64")):
            mach = struct.pack("<4I", 0xfeedfacf, (0x1000007,0x100000c)[i], 0, 2)
            elf = b"\x7fELF\x02\x01\x01".ljust(16,b"\0")+struct.pack("<HH",3,(62,183)[i])
            pe = b"MZ".ljust(60,b"\0")+struct.pack("<I4sH18xH",64,b"PE\0\0",(0x8664,0xaa64)[i],0x20b)
            for system, data in (("macos",mach), ("linux",elf), ("windows",pe)):
                self.file.write_bytes(data.ljust(64,b"\0"))
                self.assertEqual(evidence.architecture(self.file), system+"-"+arch)
                with patch.object(evidence,"host_target",return_value=system+"-"+arch), self.assertRaises(ValueError):
                    evidence.inspect(self.file,system+"-"+("x64" if i else "arm64"))
        self.file.write_bytes(b"MZ")
        with self.assertRaises(ValueError):
            evidence.architecture(self.file)

    def test_manifest(self):
        self.file.write_bytes(b"synthetic")
        with contextlib.redirect_stdout(io.StringIO()):
            evidence.inventory(self.file, dict(sha256=evidence.digest(self.file)))
        lines = (self.base/"SHA256SUMS").read_text().splitlines()
        self.assertEqual(len(lines),4)
        for line in lines:
            sha, name = line.split("  ")
            self.assertEqual(sha,evidence.digest(self.base/name))
        self.assertEqual(json.loads((self.base/"sbom.json").read_text())["bomFormat"],"CycloneDX")

        self.file.write_bytes(b"changed")
        with self.assertRaises(ValueError):
            evidence.verify_manifest(self.file)

    @unittest.skipUnless(os.name == "posix", "Bash fixture")
    def test_checkout_shell_context(self):
        import subprocess
        import textwrap
        for path in Path(".github/workflows").glob("*.yml"):
            text = path.read_text()
            self.assertNotIn("runner.os", text)
            block = text.split("      - &checkout\n")[1].split("\n      - ")[0]
            script = textwrap.dedent(block.split("        run: |\n")[1])
            # Exercise only the selector. Replace exec and the embedded Git code.
            selector, _ = script.split('exec "$interpreter" -I -S -B - ')
            for system, expected in (("Linux", "python3"), ("macOS", "python3"),
                                     ("Windows", "python"), ("unknown", ""), ("", "")):
                result = subprocess.run(["/bin/bash", "--noprofile", "--norc", "-ec",
                                         selector + 'echo "$interpreter"'],
                                        env={"RUNNER_OS": system}, capture_output=True, text=True, timeout=5)
                self.assertEqual(result.returncode, 0 if expected else 1)
                self.assertEqual(result.stdout.strip(), expected)

    def test_workflow_policy(self):
        import re
        for path in Path(".github/workflows").glob("*.yml"):
            text = path.read_text()
            uses = re.findall(r"uses: (\S+)", text)
            self.assertFalse(uses)
            self.assertIn("github.ref_type == 'branch'", text)
            self.assertIn("github.ref == format('refs/heads/{0}', github.event.repository.default_branch)", text)
            jobs = re.split(r"(?m)^  [a-z]+:$", text.split("jobs:\n", 1)[1])[1:]
            self.assertEqual(len(jobs), {"check.yml": 3, "pages.yml": 1}[path.name])
            for job in jobs:
                self.assertIn("vars.HOSTED_EXECUTION_APPROVED == 'true' && fromJSON(vars.HOSTED_EXECUTION_APPROVED || 'false')", job.split("steps:", 1)[0])
                self.assertRegex(job, r"      - [*&]checkout\n")
            self.assertIn("vars.VERIFIED_BOOTSTRAP_SHA == github.sha", text)
            self.assertNotIn("VERIFIED_CHECKOUT_SHA", text)
            self.assertIn("vars.PRIVACY_REVIEWED_SHA == github.sha",text)
            self.assertIn("on:\n  workflow_dispatch:\n    inputs:\n      privacy_reviewed:", text)
            self.assertRegex(text, r"privacy_reviewed:\n        type: boolean\n        description: [^\n]+\n        default: false\n")
            self.assertIn("inputs.privacy_reviewed &&", text)
            self.assertIn("vars.VERIFIED_RUNNERS", text)
            self.assertIn("concurrency:\n  group: ai-dev-sandbox-hosted\n  cancel-in-progress: true", text)
            self.assertIn("permissions: {}", text)
            self.assertEqual(text.count("contents: read"), len(jobs))
            before_checkout = text.split("&checkout", 1)[0]
            self.assertIn('test "$APPROVAL" = true', before_checkout)
            self.assertIn('test "$GITHUB_REF" = "refs/heads/$DEFAULT_BRANCH"', before_checkout)
            if path.name == "check.yml":
                self.assertIn("      max-parallel: 1\n", text)
            self.assertNotRegex(text, r"(?m)^\s*(push|pull_request|release):|: write|secrets\.")

    def test_environment(self):
        keys = "GITHUB_TOKEN GH_TOKEN SSH_AUTH_SOCK ACTIONS_RUNTIME_TOKEN AWS_PROFILE OPENAI_API_KEY".split()
        with patch.dict(os.environ, dict.fromkeys(keys, "synthetic")):
            env = smoke.environment(self.base)
        self.assertTrue(set(keys).isdisjoint(env))
        for key in ("HOME","TMPDIR","XDG_CACHE_HOME"):
            self.assertEqual(Path(env[key]).parent,self.base)

    def test_matrix(self):
        labels = list(evidence.TARGETS.values())
        self.assertEqual(len(labels), 6)
        with contextlib.redirect_stdout(io.StringIO()):
            expected = [dict(target="macos-arm64", runner="macos-15", cpu="arm64")]
            for approved in ([], ["ubuntu-24.04"], ["macos-15"]):
                self.assertEqual(plan_ci.matrix(approved), [])
            self.assertEqual(plan_ci.matrix(["ubuntu-24.04", "macos-15"]), expected)
            self.assertEqual(plan_ci.matrix(labels), expected)
            self.assertEqual([t for t in evidence.TARGETS if plan_ci.eligible(t)], ["macos-arm64"])
            with patch.dict(plan_ci.AUDIT_LOCKS, clear=True):
                self.assertEqual(plan_ci.matrix(labels), [])
            with patch.dict(plan_ci.BUILD_LOCKS, clear=True):
                self.assertEqual(plan_ci.matrix(labels), [])
            with patch.object(plan_ci, "eligible", side_effect=lambda target: target == "linux-x64"):
                self.assertEqual(plan_ci.matrix(labels), [
                    dict(target="linux-x64", runner="ubuntu-24.04", cpu="x64")])
        for labels in ([None], ["self-hosted"], "ubuntu-24.04"):
            with self.assertRaises(ValueError):
                plan_ci.matrix(labels)

    def test_flags_exit_before_dispatch(self):
        for flag in ("--version","--help"):
            with patch.object(cli,"run") as call, contextlib.redirect_stdout(io.StringIO()) as out:
                with self.assertRaises(SystemExit) as result:
                    cli.main([flag])
                call.assert_not_called()
                self.assertEqual(result.exception.code,0)
                if flag == "--help":
                    self.assertIn("archives state",out.getvalue())

    def test_containment_commands(self):
        with patch("sys.platform","linux"):
            args = contain.prefix(self.base,self.file)
            self.assertIn("--unshare-all",args)
            self.assertIn("--ro-bind",args)
        with patch("sys.platform","darwin"):
            policy = contain.prefix(self.base,self.file)[-1]
            self.assertIn("(deny network*)",policy)
            self.assertIn("(deny file-read-data file-write*",policy)


class AnonymousGit(unittest.TestCase):
    """Exercise the literal workflow body with only transport and tool location substituted."""

    def setUp(self):
        import subprocess
        import sys
        import textwrap
        folder = tempfile.TemporaryDirectory(dir=Path.cwd())
        self.addCleanup(folder.cleanup)
        self.base = Path(folder.name)
        self.workspace = self.base / "AI-Dev-Sandbox"
        self.workspace.mkdir()
        self.origin = self.base / "origin"
        self.origin.mkdir()
        self.git = (r"C:\Program Files\Git\cmd\git.exe" if os.name == "nt" else
                    "/Library/Developer/CommandLineTools/usr/bin/git" if sys.platform == "darwin"
                    and os.environ.get("GITHUB_ACTIONS") != "true" else "/usr/bin/git")
        self.env = dict(PATH=os.path.dirname(self.git) + os.pathsep + os.defpath,
                        HOME=str(self.base), GIT_CONFIG_NOSYSTEM="1", GIT_ATTR_NOSYSTEM="1",
                        GIT_CONFIG_GLOBAL=str(self.base / "absent"), GIT_ALLOW_PROTOCOL="file",
                        GIT_AUTHOR_NAME="Fixture", GIT_COMMITTER_NAME="Fixture",
                        GIT_AUTHOR_EMAIL="fixture", GIT_COMMITTER_EMAIL="fixture")
        if os.name == "nt":
            self.env.update(SystemRoot=r"C:\Windows", USERPROFILE=str(self.base),
                            TEMP=str(self.base), TMP=str(self.base))

        def git(*args):
            return subprocess.check_output([self.git, *args], cwd=self.origin,
                                           env=self.env, stderr=subprocess.PIPE).decode().strip()
        self.run_git = git
        git("init", "--template=", "--initial-branch=main")
        (self.origin / "file").write_text("sample\n")
        git("add", "file")
        git("commit", "-m", "first")
        git("branch", "other")
        git("tag", "v1")
        git("commit", "--allow-empty", "-m", "second")
        self.sha = git("rev-parse", "HEAD")
        self.env.update(GITHUB_WORKSPACE=str(self.workspace), GITHUB_SHA=self.sha,
                        APPROVAL="true", REVIEWED=self.sha, BOOTSTRAP=self.sha,
                        DEFAULT_BRANCH="main", GITHUB_REF_TYPE="branch", GITHUB_REF="refs/heads/main",
                        GITHUB_REPOSITORY="digambargiri27/AI-Dev-Sandbox")
        bodies = []
        for path in Path(".github/workflows").glob("*.yml"):
            block = path.read_text().split("      - &checkout\n")[1].split("\n      - ")[0]
            self.assertIn("        shell: bash", block)
            self.assertIn("BOOTSTRAP: ${{ vars.VERIFIED_BOOTSTRAP_SHA }}", block)
            script = textwrap.dedent(block.split("        run: |\n")[1]).strip()
            self.assertNotIn("${{", script)
            header, code = script.split("<<'CHECKOUT_PY'\n")
            self.assertTrue(header.endswith('exec "$interpreter" -I -S -B - '))
            self.assertTrue(code.endswith("\nCHECKOUT_PY"))
            bodies.append(code.removesuffix("\nCHECKOUT_PY"))
        self.assertEqual(*bodies)
        code = bodies[0]
        self.assertNotIn("${{", code)
        self.assertIn('GIT_ALLOW_PROTOCOL="https"', code)
        self.assertIn('http.sslVerify=true', code)
        self.assertIn('http.followRedirects=false', code)
        self.assertIn('GIT = r"C:\\Program Files\\Git\\cmd\\git.exe" if WINDOWS else "/usr/bin/git"', code)
        self.code = code.replace('"https://github.com/digambargiri27/AI-Dev-Sandbox.git"',
                                 repr(self.origin.as_uri())).replace('GIT_ALLOW_PROTOCOL="https"',
                                                                    'GIT_ALLOW_PROTOCOL="file"')
        self.code = self.code.replace("def require(ok):", f"GIT = {self.git!r}\ndef require(ok):")

        if self.git.startswith("/Library/"):
            # The local test transport needs the same CLT Git for the fixture server.
            # The system git launcher cannot select Xcode in the offline sandbox.
            wrapper = self.base / "git"
            with os.fdopen(os.open(wrapper, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o700), "w") as out:
                out.write(f'#!/bin/sh\nexec {self.git} "$@"\n')
            self.code = self.code.replace('PATH="/usr/bin:/bin"', f'PATH={str(self.base)!r} + ":/usr/bin:/bin"')
            for cmd in ("fetch", "ls-remote"):
                self.code = self.code.replace(f'git("{cmd}",', f'git("{cmd}", "--upload-pack={self.git} upload-pack",')

    def attempt(self, success=False, existing=None, stage=None, **changes):
        import subprocess
        import sys
        result = subprocess.run([sys.executable, "-I", "-S", "-B", "-c", self.code],
                                cwd=self.workspace, env=dict(self.env, **changes),
                                capture_output=True, timeout=40)
        if success:
            self.assertEqual(result.returncode, 0, result.stderr[-300:])
        else:
            self.assertNotEqual(result.returncode, 0)
            self.assertEqual(result.stdout, b"")
            self.assertRegex(result.stderr, rb"^Checkout policy failed: [a-z-]+\r?\n\Z")
            if stage:
                self.assertEqual(result.stderr.strip(), b"Checkout policy failed: " + stage.encode())
            self.assertEqual(list(self.workspace.iterdir()), existing or [])

    def test_checkout_history_and_isolation(self):
        import subprocess
        config = self.base / "poison"
        config.write_text("[broken\n")
        self.code = self.code.replace("        def git(*args):", """
        require(not set(env).intersection(["SSH_AUTH_SOCK", "GITHUB_TOKEN", "GIT_CONFIG_COUNT"]))
        require("core.hooksPath=" + empty.as_posix() in command)
        require("credential.helper=" in command and "http.extraHeader=" in command)
        def git(*args):""")
        self.attempt(True, GIT_CONFIG_GLOBAL=str(config), GIT_CONFIG_COUNT="1",
                     SSH_AUTH_SOCK="synthetic", GITHUB_TOKEN="synthetic")
        def git(*args):
            return subprocess.check_output([self.git, *args], cwd=self.workspace, env=self.env).strip()
        self.assertEqual(git("rev-parse", "HEAD").decode(), self.sha)
        self.assertEqual(git("rev-list", "--count", "HEAD"), b"2")
        self.assertEqual(git("rev-parse", "refs/tags/v1"), git("rev-parse", "HEAD^"))
        self.assertEqual(git("rev-parse", "refs/remotes/origin/other"), git("rev-parse", "HEAD^"))
        self.assertEqual(git("remote"), b"")

        hooks = self.workspace / ".git" / "disabled-hooks"
        self.assertEqual(list(hooks.iterdir()), [])
        self.assertEqual(git("config", "--path", "core.hooksPath").decode(), hooks.as_posix())
        for key, value in {"http.extraHeader": "", "credential.helper": "", "http.sslVerify": "true",
                           "http.followRedirects": "false", "protocol.allow": "never",
                           "protocol.https.allow": "always", "core.fsmonitor": "false",
                           "submodule.recurse": "false", "fetch.recurseSubmodules": "false",
                           "fetch.fsckObjects": "true", "core.autocrlf": "false", "gc.auto": "0"}.items():
            self.assertEqual(git("config", "--local", "--get", key).decode(), value)
        self.assertEqual(git("-c", "gc.auto=1", "config", "gc.auto"), b"1")

    def test_component_policy(self):
        # Exercise the reviewed local validator, including names Git itself refuses to stage.
        import re
        scope = {"re": re}
        snippet = self.code[self.code.index("def require(ok):"):self.code.index("def checkout():")]
        exec(compile(snippet, "<portable>", "exec"), scope)
        portable = scope["portable"]
        paths = {}
        for good in (".gitattributes", ".github/workflows/check.yml", "src/module.py", "src/data"):
            portable(good, paths)
        for bad in ("", ".", "a/./b", "../x", "a/../b", "a//b", "a/.gitmodules",
                    ".GitModules/x", "a/.gitattributes", ".gitattributes/x", ".GITATTRIBUTES",
                    ".Git/config", "git~1/config", "GITMOD~1", "gitatt~1/x", "LPT1.txt/x",
                    "aux/x", "com9.test", "con.", "foo ", "a:b", "a\\b", "SRC/x", "src/Data"):
            with self.subTest(path=bad), self.assertRaises(ValueError):
                portable(bad, paths)

    def test_promotion_rollback(self):
        original = self.code
        for point in ("child.rename(target)", "moved.append(target)"):
            with self.subTest(point=point):
                self.code = original.replace(point, point + "\n                if len(moved) == " +
                    ("1" if point.startswith("child") else "2") +
                    ": raise KeyboardInterrupt('synthetic-private-detail')")
                self.attempt(stage="promotion")
        marker = self.workspace / "existing"
        marker.write_bytes(b"preserved")
        self.attempt(existing=[marker], stage="workspace")
        self.assertEqual(marker.read_bytes(), b"preserved")

    def test_limits_and_diagnostics(self):
        original = self.code
        for old, new, stage in [
            ("(3, 12)", "(99, 0)", "runtime"),
            ("<= 256 and", "<= 1 and", "ref-budget"),
            ("<= 20000", "<= 1", "object-budget"),
            ("<= 64 * MiB", "<= 1", "tree"),
            ("time.monotonic() + 300", "time.monotonic() - 1", "git-init"),
            ('git("init",', 'git("init", "--invalid-synthetic-detail",', "git-init")]:
            with self.subTest(stage=stage):
                self.code = original.replace(old, new)
                self.attempt(stage=stage)

    def test_platform_commands(self):
        import subprocess
        import sys
        # Stop before invocation and inspect the actual constructed argv and environment.
        for windows, expected in [(True, r"C:\Program Files\Git\cmd\git.exe"),
                                  (False, "/usr/bin/git")]:
            body = self.code.replace('WINDOWS = os.name == "nt"', f'WINDOWS = {windows}')
            body = body.replace(f"GIT = {self.git!r}\n", "")
            body = body.replace('GIT_ALLOW_PROTOCOL="file"', 'GIT_ALLOW_PROTOCOL="https"')
            body = body.split("        def git(*args):")[0]
            body += '        import json\n        print(json.dumps([command, env]))\ncheckout()'
            output = subprocess.check_output([sys.executable, "-I", "-S", "-B", "-c", body],
                                             cwd=self.workspace, env=self.env)
            command, env = json.loads(output)
            self.assertEqual(command[0], expected)
            self.assertEqual("SystemRoot" in env, windows)
            self.assertEqual(env["GIT_ALLOW_PROTOCOL"], "https")
            self.assertEqual(env["GIT_CONFIG_NOSYSTEM"], "1")
            self.assertEqual(env["GIT_TERMINAL_PROMPT"], "0")
            self.assertIn("submodule.recurse=false", command)
            self.assertNotIn("GITHUB_SHA", env)

    def test_identity_and_movement(self):
        for change in (dict(GITHUB_REF="refs/heads/other"), dict(GITHUB_REF_TYPE="tag"),
                       dict(APPROVAL="True"), dict(APPROVAL=""), dict(BOOTSTRAP=""),
                       dict(BOOTSTRAP="0"*40), dict(REVIEWED="0"*40)):
            self.attempt(**change)
        for value in ("bad", "a"*40):
            self.attempt(GITHUB_SHA=value, REVIEWED=value, BOOTSTRAP=value)
        self.run_git("commit", "--allow-empty", "-m", "moved")
        self.attempt()

    def test_late_movement(self):
        # Simulate a tip change between the atomic fetch and the final advertisement.
        self.code = self.code.replace("require(head ==", 'head[-1] = b"changed"\n        require(head ==')
        self.attempt()

    def test_workspace(self):
        self.attempt(GITHUB_WORKSPACE=str(self.base))
        if os.name != "nt":
            alias = self.base / "alias"
            alias.symlink_to(self.workspace, target_is_directory=True)
            self.attempt(GITHUB_WORKSPACE=str(alias))
        marker = self.workspace / "existing"
        marker.touch()
        self.attempt(existing=[marker])
        self.assertEqual(list(self.workspace.iterdir()), [marker])

    def test_invalid_trees_and_cleanup(self):
        for name, value in ((".gitattributes", "* filter=unsafe\n"),
                            ("pointer", "version https://git-lfs.github.com/spec/v1\n"),
                            ("aux.txt", "unsafe")):
            (self.origin / "sample").write_text(value)
            blob = self.run_git("hash-object", "-w", "sample")
            self.reject_entry("100644", blob, name)
        self.reject_entry("120000", blob, "link")
        self.reject_entry("160000", self.sha, "module")

    def reject_entry(self, mode, blob, name):
        git = self.run_git
        git("update-index", "--add", "--cacheinfo", mode, blob, name)
        git("commit", "-m", "unsafe tree")
        current = git("rev-parse", "HEAD")
        self.attempt(GITHUB_SHA=current, REVIEWED=current, BOOTSTRAP=current)
        git("reset", "--mixed", self.sha)
