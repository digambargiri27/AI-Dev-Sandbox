# Getting started

Use this preview in a disposable VM with no personal files. Choose Codex for official subscription login. Choose gateway for local model testing. Claude and both add client launchers. No agent isolation is certified.

## Before setup

For the source preview use Python 3.14 in a project virtual environment. See Native builds for packaging status. Install the selected vendor tools from their official channels. See Providers. A CPU can serve small local models slowly. Start with a quantized 1–3B model on constrained machines. At 16 GiB RAM try a quantized 7B model. Check weight size, runtime overhead, context memory and available disk before downloading. GPU support depends on the Ollama build.

## Walkthrough

Create two separate, user-owned parent directories with no group or other write permission. Keep state outside the workspace. Use normalized absolute paths without symlink components. In this manual ads means the following command from the distribution root.

```
./.venv/bin/python3 -m ai_dev_sandbox
```

The Python state default is ~/.ai-dev-sandbox-python. Keep the Ruby prototype and its state separate during evaluation.

1. Run ads install --dry-run. Choose an unused state folder, then a new project folder or explicit reuse. Reuse leaves existing contents intact.
2. Account provisioning is manual. Strict blocks installation. Select standard only after arranging independent isolation.
3. Choose the agent. Enter trusted absolute executable paths to override PATH. For a first test choose codex with a preinstalled CLI, or gateway with a local model.
4. For local inference choose an exact installed model tag. The optional inventory request uses the configured Ollama loopback port. Approving download enables a separate confirmation later.
5. Check the report. Repeat without --dry-run to activate. For repeatable runs edit a copy of configs/config.example.json and run ads install --config FILE. Replace both paths, model tag and security choice. The example intentionally fails closed.
6. Run ads doctor, then ads context to create missing project notes. If you chose a custom state location append --root DIR to each installed command.
7. For Codex run ads login, choose ChatGPT and then ads codex. For a gateway run ads serve in one terminal and ads verify in another. See Providers for credential requirements.

## First task

Use a synthetic folder. Ask the client to draft a two-line README describing a toy calculator. Review the diff and record the next step in TASKS.md. Never grant access to personal files.

## Remove

Stop foreground processes. Run ads uninstall --confirm to rename the private state directory with an .archive suffix. Projects, models, accounts, notes and external installations stay intact.
