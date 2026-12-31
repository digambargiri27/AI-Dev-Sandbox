import contextlib
import hashlib
import io
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from ai_dev_sandbox import config, host, gateway, security, cli, state, launch


detect_hardware = host.hardware
resolve_binary = host.binary

class Fixture(unittest.TestCase):
    def setUp(self):
        self.enterContext(contextlib.redirect_stdout(io.StringIO()))
        self.base = Path(self.enterContext(tempfile.TemporaryDirectory(dir=Path.cwd())))
        self.root = self.base/"state"
        self.work = self.base/"work"
        self.file = self.base/"input"
        self.c = config.defaults() | dict(root=str(self.root), workspace=str(self.work),
                                          agent="codex", security="standard")
        self.enterContext(patch.object(host, "binary", return_value=self.base/"fixture"))
        self.enterContext(patch.object(host, "hardware", return_value={}))
        self.enterContext(patch.dict(os.environ, {"HOME":str(self.base),"USERPROFILE":str(self.base)}, clear=True))

    def setup_cmd(self, action="install", *opts):
        self.file.write_text(json.dumps(self.c))
        return cli.main([action,"--config",str(self.file),*opts])

    def command(self, action, *opts):
        return cli.main([action,"--root",str(self.root),*opts])

class Tests(Fixture):
    def test_repeated_options(self):
        for args in (["install","--config","a","--config","b"],
                     ["status","--root","a","--root","b"],
                     ["uninstall","--confirm","--confirm"],
                     ["install","--dry-run","--dry-run"]):
            with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as result:
                cli.main(args)
            self.assertEqual(result.exception.code,2)

    def test_cloud_wizard(self):
        inputs = [""]*14 + ["","openrouter","paid","toy","yes","","no","local:tag","no","",""]
        with patch("builtins.input",side_effect=inputs):
            c = config.wizard()
        self.assertEqual(c["model"],"toy")
        self.assertEqual(c["local"],"local:tag")
        self.assertTrue(c["fallback"])

    def test_report(self):
        with contextlib.redirect_stdout(io.StringIO()) as output:
            config.event("fixture", "blocked", "FAIL", "ready", "review")
        self.assertEqual(set(json.loads(output.getvalue())),
                         set("check result actual expected platform version remediation".split()))

    def test_duplicate(self):
        self.file.write_text('{"security":"strict","security":"standard"}')
        with self.assertRaises(config.Blocked):
            state.read(self.file)

    def test_discovery(self):
        with patch("shutil.disk_usage") as usage, patch("platform.system",return_value="Darwin"), patch("subprocess.check_output",return_value=b"17179869184"):
            usage.return_value.free = 25 << 30
            metrics = detect_hardware(self.base)
            self.assertEqual(metrics["ram_gib"],16)
            self.assertEqual(metrics["free_disk_gib"],25)

    def test_environment(self):
        self.c.update(agent="both", provider="nvidia", budget="paid", model="fixture")
        with patch("subprocess.run") as run, patch.object(host,"port_available"), patch.object(gateway,"secret",return_value="fixture"), patch.object(gateway,"verify") as verify:
            launch.start(self.c,"serve",self.root)
            self.assertIn("NVIDIA_API_KEY",run.call_args.kwargs["env"])
            launch.start(self.c,"claude",self.root)
            verify.assert_called_once()
            self.assertNotIn("NVIDIA_API_KEY",run.call_args.kwargs["env"])
            self.assertEqual(run.call_args.kwargs["env"]["ANTHROPIC_BASE_URL"],"http://127.0.0.1:4100")
            with self.assertRaises(config.Blocked):
                launch.start(self.c,"pull",self.root)

    def test_invalid(self):
        for bad in (dict(extra=True),dict(output=True),dict(output=4096),dict(ollama=4100),
                    dict(root=str(self.work/"nested")),dict(download=True),dict(paths={"x":"a"}),
                    dict(provider="openrouter",agent="gateway",model="a",budget="free")):
            with self.subTest(bad=bad), self.assertRaises(config.Blocked):
                config.validate(self.c | bad)

    def test_wizard(self):
        with patch("builtins.input",side_effect=["","","","","","","codex"]+[""]*7):
            self.assertEqual(config.wizard()["security"],"strict")

    def test_platforms(self):
        for system,release,expected in [("Darwin","","macOS"),("Windows","","Windows"),
                                         ("Linux","microsoft-standard-WSL2","WSL2"),
                                         ("Linux","Microsoft","WSL unknown"),("Linux","generic","Linux")]:
            with patch("platform.system",return_value=system),patch("platform.release",return_value=release):
                self.assertEqual(host.system(),expected)
        with patch.object(host,"system",return_value="Windows"):
            self.assertEqual(self.setup_cmd(),2)
            self.assertFalse(self.root.exists())

    def test_security(self):
        for system in ("Linux","macOS","WSL2","Windows","unknown"):
            with patch.object(host,"system",return_value=system),patch("os.getuid",create=True,return_value=501),patch("os.geteuid",create=True,return_value=501):
                for bad in ({"security":"strict"},{"account":True}):
                    with self.assertRaises(config.Blocked):
                        security.policy(self.c | bad)

    def test_cloud(self):
        for provider in ("nvidia","openrouter"):
            c = config.validate(self.c | dict(agent="both",provider=provider,budget="paid",model="toy",local="tag",fallback=True))
            entries = gateway.routes(c)["model_list"]
            self.assertEqual(len(entries),2)
            self.assertTrue(entries[0]["litellm_params"]["api_key"].startswith("os.environ/"))
            with self.assertRaises(config.Blocked):
                gateway.verify(c,"infer-local")

    def test_gateway(self):
        c = self.c | dict(agent="gateway",local="toy")

        def fake(port,path,key=None,payload=None):
            if path == "/api/tags":
                return 200,'{"models":[{"name":"toy"}]}'
            if key != "fixture":
                return 401,""
            if not payload:
                return 200,'{"data":[{"id":"primary"}]}'
            if payload.get("stream"):
                return 200,'data: {"choices":[{"delta":{"content":"7"}}]}\n\ndata: [DONE]\n'
            last = payload["messages"][-1]
            msg = dict(content=last["content"] if last["role"]=="tool" else "7")
            if payload.get("tools") and last["role"]=="user":
                msg["tool_calls"] = [dict(id="x",function=dict(name="fixture_value", arguments="{}"))]
            return 200,json.dumps(dict(choices=[dict(message=msg)],usage=dict(completion_tokens=1)))

        with patch.object(gateway,"request",side_effect=fake), patch.object(gateway,"event") as events:
            gateway.verify(c,"test-local","fixture")
            labels = [call.args[0] for call in events.call_args_list]
            for label in ("stream", "tool round trip", "output limit"):
                self.assertIn(label, labels)
            self.assertEqual(events.call_args.args[2], "SKIPPED")
        def broken_stream(port, path, key=None, payload=None):
            if payload and payload.get("stream"):
                return 200, 'data: {"choices":[{"delta":{"content":"7"}}]}\n'
            return fake(port, path, key, payload)

        with patch.object(gateway, "request", side_effect=broken_stream):
            with self.assertRaisesRegex(config.Blocked, "Invalid stream"):
                gateway.verify(c, "test-local", "fixture")
        with patch.object(gateway,"request",return_value=(200,'{"models":[{"name":"toy"}]}')):
            with self.assertRaises(config.Blocked):
                gateway.verify(c,"verify","fixture")

    def test_launch(self):
        with patch("subprocess.run") as run:
            os.environ["UNRELATED"] = "synthetic"
            launch.start(self.c,"login",self.root)
            self.assertEqual(run.call_args.args[0][-1],"login")
            self.assertNotIn("UNRELATED",run.call_args.kwargs["env"])
            with self.assertRaises(config.Blocked):
                launch.start(self.c,"claude",self.root)


@unittest.skipUnless(os.name == "posix" and os.getuid()!=0, "ordinary Unix required")
class Lifecycle(Fixture):
    def test_lifecycle(self):
        self.assertEqual(self.setup_cmd("install","--dry-run"),0)
        self.assertFalse(self.root.exists())
        self.assertEqual(self.setup_cmd(),0)
        ids = state.active(self.root)
        self.assertEqual(self.setup_cmd(),0)
        self.assertEqual(state.active(self.root),ids)
        (self.work/"AGENTS.md").write_text("existing")
        self.assertEqual(self.command("context"),0)
        self.assertEqual((self.work/"AGENTS.md").read_text(),"existing")
        self.assertEqual(sorted(os.listdir(self.work)),sorted(os.listdir("templates")))
        for f in self.work.iterdir():
            self.assertNotIn("{{project}}",f.read_text())
        self.c["name"]="New"
        self.assertEqual(self.setup_cmd(),2)
        self.assertEqual(self.setup_cmd("configure"),0)
        self.assertEqual(self.command("rollback"),0)
        self.assertEqual(state.active(self.root)[0],ids[0])
        for action in ("repair","upgrade","status"):
            self.assertEqual(self.command(action),0)
        with patch("os.access",wraps=os.access) as access:
            access.side_effect=lambda path,*args: str(path)!="/usr/bin/bwrap"
            self.assertEqual(self.command("security-test"),3)
        self.assertEqual(self.command("uninstall","--confirm"),0)
        self.assertTrue(self.work.is_dir() and (self.base/"state.archive").is_dir())

    def test_conflict(self):
        self.work.mkdir()
        with self.assertRaises(FileExistsError):
            state.commit(self.c,[])
        self.assertFalse(self.root.exists())
        self.assertTrue(self.work.exists())
        self.root.symlink_to(self.work)
        self.assertEqual(self.setup_cmd(),2)

    def test_vendor(self):
        src = self.base/"source"
        data = bytes.fromhex("cffaedfe" if host.system()=="macOS" else "7f454c46")
        src.write_bytes(data)
        def install(digest):
            return cli.main(["vendor","claude",str(src),digest,str(self.base),"--confirm"])
        self.assertEqual(install("0"*64),2)
        self.assertEqual(install(hashlib.sha256(data).hexdigest()),0)
        self.assertNotEqual(install(hashlib.sha256(data).hexdigest()),0)

    def test_private(self):
        self.assertEqual(self.setup_cmd(),0)
        self.root.chmod(0o755)
        self.assertEqual(self.command("status"),2)
        self.root.chmod(0o700)
        (self.root/"current").write_text('["../other"]')
        self.assertEqual(self.command("status"),2)

    def test_gateway_repair(self):
        self.c.update(agent="gateway",local="fixture")
        with patch.object(host,"port_available"),patch.object(host,"versions"):
            self.assertEqual(self.setup_cmd(),0)
            (self.root/state.active(self.root)[0]/"gateway.yaml").write_text("{}")
            self.assertEqual(self.command("doctor"),2)
            self.assertEqual(self.command("repair"),0)
            self.assertEqual(self.command("doctor"),0)

    def test_bootstrap(self):
        wheels = self.base/"wheels"
        wheels.mkdir(mode=0o700)
        lock = wheels/"requirements.lock"
        args = ["bootstrap",str(self.base/"interpreter"),str(self.base/"new"),str(wheels),"--confirm"]
        with patch("subprocess.run") as run:
            lock.write_text("litellm==1")
            self.assertEqual(cli.main(args),2)
            run.assert_not_called()
            lock.write_text("litellm==1 --hash=sha256:"+"0"*64)
            with patch("os.access",return_value=True):
                self.assertEqual(cli.main(args),0)
            self.assertEqual(run.call_count,3)
            install = run.call_args_list[1].args[0]
            self.assertIn("--require-hashes",install)
            self.assertIn("--no-index",install)

    def test_missing_tool(self):
        with patch.object(host,"binary",return_value=None):
            self.assertEqual(self.setup_cmd(),2)
            self.assertFalse(self.root.exists())

    def test_symlink_workspace(self):
        self.c["reuse"] = True
        self.work.symlink_to(self.base)
        self.assertEqual(self.setup_cmd(),2)
        self.assertFalse(self.root.exists())

    def test_path(self):
        tool = self.base/"codex"
        tool.write_text("synthetic")
        tool.chmod(0o700)
        with patch.dict(os.environ, {"PATH":"."+os.pathsep+str(self.base)}):
            self.assertEqual(resolve_binary(self.c,"codex"),tool)
            self.c["paths"] = {"codex":str(self.base/"missing")}
            self.assertIsNone(resolve_binary(self.c,"codex"))

    def test_reuse(self):
        self.work.mkdir(mode=0o700)
        self.c["reuse"] = True
        note = self.work/"AGENTS.md"
        note.write_text("keep")
        self.assertEqual(self.setup_cmd(),0)
        self.assertEqual(self.command("context"),0)
        self.assertEqual(note.read_text(),"keep")
        self.assertIn("## Next",(self.work/"PROJECT_STATUS.md").read_text())
        self.assertIn(self.c["name"],(self.work/"CLAUDE.md").read_text())
