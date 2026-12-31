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

    def test_missing_lock_files_block_native_planning(self):
        target = "macos-arm64"
        runner = evidence.TARGETS[target]
        with contextlib.chdir(self.base), patch.dict(plan_ci.AUDIT_LOCKS, {target: "0"*64}):
            with self.assertRaisesRegex(ValueError, "Missing or linked lock: requirements-macos-arm64"):
                plan_ci.matrix([runner])
            original = Path(__file__).resolve().parents[1]/"requirements-macos-arm64.lock"
            Path(original.name).write_bytes(original.read_bytes())
            with self.assertRaisesRegex(ValueError, "Missing or linked lock: requirements-audit-macos-arm64"):
                plan_ci.matrix([runner])

    def test_no_native_targets_without_approved_pairs(self):
        with contextlib.redirect_stdout(io.StringIO()):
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

    def test_workflow_policy(self):
        import re
        for path in Path(".github/workflows").glob("*.yml"):
            text = path.read_text()
            uses = re.findall(r"uses: (\S+)", text)
            self.assertEqual(len(uses), {"check.yml": 3, "pages.yml": 1}[path.name])
            self.assertIn("github.ref_type == 'branch'", text)
            self.assertIn("github.ref == format('refs/heads/{0}', github.event.repository.default_branch)", text)
            jobs = re.split(r"(?m)^  [a-z]+:$", text.split("jobs:\n", 1)[1])[1:]
            self.assertEqual(len(jobs), len(uses))
            for job in jobs:
                self.assertIn("vars.HOSTED_EXECUTION_APPROVED == 'true' && fromJSON(vars.HOSTED_EXECUTION_APPROVED || 'false')", job.split("steps:", 1)[0])
                self.assertIn("persist-credentials: false", job)
            self.assertNotIn("allow-unsafe-pr-checkout:", text)
            for action in uses:
                self.assertEqual(action, "actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1")
                self.assertIn("vars.VERIFIED_CHECKOUT_SHA == '"+action.split("@")[1]+"'", text)
            self.assertEqual(len(uses), text.count("persist-credentials: false"))
            self.assertIn("vars.PRIVACY_REVIEWED_SHA == github.sha",text)
            self.assertIn("on:\n  workflow_dispatch:\n    inputs:\n      privacy_reviewed:", text)
            self.assertRegex(text, r"privacy_reviewed:\n        type: boolean\n        description: [^\n]+\n        default: false\n")
            self.assertIn("inputs.privacy_reviewed &&", text)
            self.assertIn("vars.VERIFIED_RUNNERS", text)
            self.assertIn("concurrency:\n  group: ai-dev-sandbox-hosted\n  cancel-in-progress: true", text)
            self.assertIn("permissions: {}", text)
            self.assertEqual(text.count("contents: read"), len(jobs))
            before_checkout = text.split("uses:", 1)[0]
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
            with patch.dict(plan_ci.AUDIT_LOCKS, clear=True):
                self.assertEqual(plan_ci.matrix(labels), [])
            with patch.dict(plan_ci.BUILD_LOCKS, clear=True):
                self.assertEqual(plan_ci.matrix(labels), [])
            with patch.object(plan_ci, "eligible", side_effect=lambda target: target == "linux-x64"):
                self.assertEqual(plan_ci.matrix(labels), [
                    dict(target="linux-x64", runner="ubuntu-24.04", cpu="x64")])
        for labels in ([], ["self-hosted"], "ubuntu-24.04"):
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
