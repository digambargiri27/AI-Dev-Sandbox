# AI-Dev-Sandbox

A local-first configuration installer for developers evaluating Codex, Claude Code, LiteLLM and Ollama. Python 0.2.0.dev0 is an **experimental preview**. Standard mode does not isolate agent processes. Strict mode refuses installation. Do not use sensitive projects or production credentials for evaluation.

Start in a disposable, independently isolated environment with a Python 3.14 project environment. From the distribution root run

```
./.venv/bin/python3 -m ai_dev_sandbox --help
./.venv/bin/python3 -m ai_dev_sandbox install --dry-run
```

[Walkthrough](docs/getting-started.md) · [Architecture](docs/architecture.md) · [Security boundaries](docs/security.md) · [Platform status](docs/platforms.md) · [Release gates](RELEASE.md)

Python is the primary source implementation. The Ruby 0.1.0 prototype remains available for comparison. Native builds are pending validation. Selected vendor tools are separate prerequisites. No binaries, weights or service accounts are included. Codex uses official sign-in independently of gateway billing. Local routing is the default for gateway projects.

[Migration evidence](TRACEABILITY.md) · [Native builds](docs/builds.md)

## Contributor checks

```
./.venv/bin/python3 -m unittest discover -s tests -v
ruby --disable-gems scripts/build.rb --check
ruby --disable-gems tests/run.rb
ruby --disable-gems scripts/site.rb
ruby --disable-gems scripts/scan.rb
```

See [Contributing](CONTRIBUTING.md), [progress](PROJECT_STATUS.md) and [license](LICENSE). Only this distribution directory belongs in a new public repository.
