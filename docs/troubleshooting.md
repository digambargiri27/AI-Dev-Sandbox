# Troubleshooting

## Setup stops

Use a non-root identity and real owned parent directories. Check mode bits, symlink components and PATH. For source runs use a dedicated Python 3.14 environment. For missing tools use paths overrides. For invalid JSON remove comments and trailing commas. TOML input is unsupported. If generated YAML fails parsing, run doctor and repair, then check the installed LiteLLM schema.

## Service or authentication failures

Verify the process owning each port before entering credentials. Change conflicting ports in configuration. Restart only services you control. Confirm the exact local tag with Ollama and review available memory. A 401 or 403 for a valid key warrants checking the gateway key scope. For Codex repeat official sign-in. Keep tokens out of issue reports.

## Model failures

Reduce context and output together if memory or model limits are exceeded. Check Messages API support and model tool capability with a harmless synthetic call. For rate limits wait for reset. When a free quota ends disable the cloud route and select local. For fallback errors test the reserve tag independently and compare context and tool support. Do not automatically retry partially billed requests.

## Security and context

Treat inaccessible controls, failed positive controls and network timeouts as inconclusive. Keep strict blocked and inspect platform policy in a disposable environment. For lost context read the project status and task history. Record versions, evidence and the next action so another agent can identify stale checks without repeating completed work.
