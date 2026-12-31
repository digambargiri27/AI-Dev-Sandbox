import subprocess

from . import host, gateway
from .config import require, PROVIDERS


def start(c, action, directory):
    tool = {"login":"codex", "serve":"litellm", "pull":"ollama"}.get(action, action)
    require(tool == "ollama" or tool in host.needed(c), "Component not selected")
    path = host.binary(c, tool)
    require(path, "Missing executable")
    env = host.environment()
    cwd = c["workspace"]
    output = None
    port = c["gateway"]
    if tool == "codex":
        args = ["login"] if action == "login" else ["--sandbox","workspace-write","--ask-for-approval","never"]
    elif tool == "claude":
        key = gateway.secret("Limited gateway client key")
        gateway.verify(c, "verify", key)
        env.update(ANTHROPIC_BASE_URL=f"http://127.0.0.1:{port}", ANTHROPIC_AUTH_TOKEN=key,
                   CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC="1")
        args = ["--model", "primary"]
    elif tool == "litellm":
        host.port_available(port)
        env["LITELLM_MASTER_KEY"] = gateway.secret("Gateway master key")
        key = PROVIDERS[c["provider"]][1]
        if key:
            env[key] = gateway.secret(key)
        cwd = directory
        output = subprocess.DEVNULL
        args = ["--config", directory/"gateway.yaml", "--host", "127.0.0.1", "--port", str(port)]
    else:
        require(c["download"] and input("Confirm download by typing exact tag ") == c["local"], "Cancelled")
        env["OLLAMA_HOST"] = f"http://127.0.0.1:{c['ollama']}"
        args = ["pull", c["local"]]
    return subprocess.run([path,*args], cwd=cwd, env=env, stdout=output, stderr=output).returncode
