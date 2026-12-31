import json
import platform
import re
from pathlib import Path

from . import VERSION

TOOLS = "codex claude litellm ollama python3 node npm".split()
PROVIDERS = {"local": ("ollama_chat", None), "openrouter": ("openrouter", "OPENROUTER_API_KEY"),
             "nvidia": ("nvidia_nim", "NVIDIA_API_KEY")}


class Blocked(Exception):
    pass


def require(ok, message):
    if not ok:
        raise Blocked(message)


def event(check, actual, result="PASS", expected="available", remediation="none"):
    print(json.dumps(dict(check=check, actual=actual, result=result,
                          version=VERSION, platform=platform.system(),
                          expected=expected, remediation=remediation)))


def defaults():
    return dict(name="AI-Dev-Sandbox", root=str(Path.home()/".ai-dev-sandbox-python"),
                workspace=str(Path.home()/"projects/demo"), reuse=False, security="strict",
                agent="gateway", provider="local", model="", local="", fallback=False,
                budget="zero", gateway=4100, ollama=11434, context=4096, output=512,
                paths={}, account=False, download=False)


def wizard():
    from .gateway import inventory
    c = defaults()

    def ask(key, label):
        value = input(f"{label} [{c[key]}] ").strip()
        if value:
            if isinstance(c[key], bool):
                require(value in ("yes", "no"), "Enter yes or no")
                c[key] = value == "yes"
            elif isinstance(c[key], int):
                require(value.isdecimal() and len(value) <= 7, "Enter a number")
                c[key] = int(value)
            else:
                c[key] = value

    ask("name", "Project name")
    ask("root", "Private state directory")
    ask("reuse", "Reuse existing workspace? yes/no")
    ask("workspace", "Workspace directory")
    ask("account", "Require account creation (unsupported)? yes/no")
    ask("security", "strict blocks setup, standard provides NO containment")
    ask("agent", "gateway, claude, codex (official login), both")
    for tool in TOOLS:
        path = input(f"{tool} absolute executable [PATH] ").strip()
        if path and path != "PATH":
            c["paths"][tool] = path
    if c["agent"] != "codex":
        ask("gateway", "Gateway port")
        ask("provider", "local, openrouter, nvidia")
        if c["provider"] != "local":
            ask("budget", "Cloud exposes content and requires paid approval")
            ask("model", "Cloud model")
            ask("fallback", "Experimental local fallback? yes/no")
        if c["provider"] == "local" or c["fallback"]:
            ask("ollama", "Ollama port")
            if input("List local models over loopback? [no] ") == "yes":
                print(json.dumps(inventory(c)))
            ask("local", "Exact local model tag")
            ask("download", "Allow separately confirmed pull? yes/no")
        ask("context", "Context tokens")
        ask("output", "Output tokens")
    return validate(c)


def absolute(s):
    return (isinstance(s, str) and not re.search(r"[\x00-\x1f\x7f]", s)
            and Path(s).is_absolute() and Path(s).name and ".." not in Path(s).parts
            and str(Path(s)) == s and not s.startswith("//"))


def validate(raw):
    base = defaults()
    require(type(raw) is dict and raw.keys() <= base.keys(), "Unknown configuration")
    c = base | raw
    for k in base:
        require(type(c[k]) is type(base[k]), f"Invalid {k}")
    require(all(absolute(c[k]) for k in ("root", "workspace")), "Use normalized absolute paths")
    a, b = (Path(c[k].casefold()) for k in ("root", "workspace"))
    require(not a.is_relative_to(b) and not b.is_relative_to(a), "Separate directories required")
    require(re.fullmatch(r"[\w .-]{1,50}", c["name"], re.ASCII), "Invalid name")
    for k, allowed in dict(agent=["codex","claude","both","gateway"], provider=PROVIDERS,
                           budget=["zero","paid","free"], security=["standard","strict"]).items():
        require(c[k] in allowed, f"Invalid {k}")
    require(c["gateway"] != c["ollama"] and all(1024 <= c[k] <= 65535 for k in ("gateway","ollama")), "Invalid ports")
    require(0 < c["output"] < c["context"] <= 1048576, "Invalid limits")
    require(c["paths"].keys() <= set(TOOLS) and all(map(absolute, c["paths"].values())), "Invalid tools")
    cloud = c["provider"] != "local"
    require(not cloud or c["budget"] == "paid", "Cloud requires paid approval")
    require(not c["fallback"] or cloud, "Fallback requires cloud")
    require(not c["download"] or not cloud or c["fallback"], "No local route")
    if c["agent"] == "codex":
        require(not cloud and not c["download"], "Official login only")
    else:
        for k in (["model"] if cloud else []) + (["local"] if not cloud or c["fallback"] else []):
            require(re.fullmatch(r"[a-zA-Z0-9][\w.:/-]{0,149}", c[k], re.ASCII)
                    and ".." not in c[k], "Invalid model")
    return c
