import getpass
import json
import http.client
import re
import secrets
import sys
import warnings

from .config import PROVIDERS, require, event


def routes(c):
    result = {"model_list": [], "general_settings": {"master_key": "os.environ/LITELLM_MASTER_KEY"}}
    for provider in [c["provider"]] + (["local"] if c["fallback"] else []):
        prefix, key = PROVIDERS[provider]
        model = c["model"] if key else c["local"]
        params = dict(model=f"{prefix}/{model}", max_tokens=c["output"])
        if key:
            params.update(api_key="os.environ/" + key)
        else:
            params.update(api_base=f"http://127.0.0.1:{c['ollama']}", num_ctx=c["context"])
        result["model_list"].append(dict(model_name="reserve" if result["model_list"] else "primary",
                                         litellm_params=params))
    if c["fallback"]:
        result["litellm_settings"] = dict(fallbacks=[dict(primary=["reserve"])])
    return result


def secret(label):
    require(sys.stdin.isatty(), "Trusted terminal required")
    with warnings.catch_warnings():
        warnings.simplefilter("error", getpass.GetPassWarning)
        value = getpass.getpass(label + " (hidden) ")
    require(re.fullmatch("[!-~]{12,512}", value), "Malformed key")
    return value


def request(port, path, key=None, payload=None):
    require(1024 <= port <= 65535, "Invalid port")
    conn = http.client.HTTPConnection("127.0.0.1", port, timeout=45 if payload else 4)
    headers = {"Content-Type": "application/json"}
    if key:
        headers["Authorization"] = "Bearer " + key
    try:
        conn.request("POST" if payload else "GET", path, json.dumps(payload) if payload else None, headers)
        response = conn.getresponse()
        data = response.read(1048577)
        require(len(data) <= 1048576, "Oversized response")
        return response.status, data.decode()
    finally:
        conn.close()


def inventory(c):
    code, data = request(c["ollama"], "/api/tags")
    require(code == 200, "Check Ollama")
    return [m["name"] for m in json.loads(data)["models"] if re.fullmatch(r"[\w.:/-]{1,150}", m["name"])]


def verify(c, action, key=None):
    require(c["agent"] != "codex", "Use official login")
    require(action == "verify" or c["provider"] == "local", "Cloud inference disabled")
    if action == "test-local":
        require(c["context"] >= 512 and c["output"] >= 64, "Increase test limits")
    if c["provider"] == "local" or c["fallback"]:
        require(c["local"] in inventory(c), "Missing local tag")
    port = c["gateway"]
    for bad in (None, secrets.token_hex(16)):
        require(request(port, "/v1/models", bad)[0] in (401,403), "Authentication control failed")
    key = key or secret("Gateway client key")
    status, body = request(port, "/v1/models", key)
    require(status == 200 and any(x["id"] == "primary" for x in json.loads(body)["data"]), "Missing primary")
    event("authentication", "verified")
    if action == "verify":
        return

    def chat(messages, max_tokens=64, **extra):
        payload = dict(model="primary", messages=messages, max_tokens=max_tokens, **extra)
        code, data = request(port, "/v1/chat/completions", key, payload)
        require(code == 200, "Completion failed")
        return data if extra.get("stream") else json.loads(data)

    prompt = [dict(role="user", content="Reply with 7 only")]
    require(chat(prompt, min(8,c["output"]))["choices"][0]["message"]["content"], "Empty completion")
    event("completion", "received")
    if action == "test-local":
        stream = chat(prompt, stream=True)
        lines = [x[5:].strip() for x in stream.splitlines() if x.startswith("data:")]
        require(lines and lines.pop() == "[DONE]" and "7" in "".join(
            json.loads(x)["choices"][0]["delta"].get("content") or "" for x in lines), "Invalid stream")
        event("stream", "content and end marker")
        tools = [dict(type="function", function=dict(name="fixture_value", parameters=dict(type="object", properties={})))]
        msg = [dict(role="user", content="Call fixture_value with no arguments and repeat its result")]
        reply = chat(msg, tools=tools)["choices"][0]["message"]
        calls = reply["tool_calls"]
        require(len(calls) == 1 and calls[0]["function"]["name"] == "fixture_value"
                and json.loads(calls[0]["function"]["arguments"]) == {}
                and isinstance(calls[0]["id"], str) and calls[0]["id"], "Invalid tool request")
        value = secrets.token_hex(4)
        result = dict(role="tool", tool_call_id=calls[0]["id"], content=value)
        answer = chat(msg + [reply,result], tools=tools)
        require(value in answer["choices"][0]["message"]["content"], "Missing tool result")
        event("tool round trip", "synthetic result echoed")
        count = chat(prompt, 1)["usage"]["completion_tokens"]
        require(type(count) is int and 0 <= count <= 1, "Token usage invalid")
        event("output limit", "reported at most one token")
        event("stream, tool and output limit", "verified")
        event("context boundary and failover", "unverified", "SKIPPED")
