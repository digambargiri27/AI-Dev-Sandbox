# Operations and recovery

## Installation inputs

Use UTF-8 JSON with unique keys. Unknown fields fail. Root and workspace must be disjoint absolute paths. Use reuse only on first adoption of an existing project. Set paths to a map of executable names to absolute files. Defaults are defined in ai_dev_sandbox/config.py. Supported agent values are codex, claude, both and gateway. Set provider to local, openrouter or nvidia. For hybrid choose a cloud model in model, a local tag in local and fallback true. The paid value permits possible charges without a spending cap. Context is a requested local setting. Output limits are upstream hints.

## Isolated dependency setup

Supply a trusted Python with venv and a private offline wheelhouse. Obtain wheels from official distribution channels and independently verify hashes. Place requirements.lock in the wheelhouse with one exact pin and SHA-256 hash per line, including all transitive dependencies. Use the form below with actual reviewed values.

```
litellm==VERSION --hash=sha256:HEX_DIGEST
ads bootstrap ABS_PYTHON ABS_NEW_VENV ABS_WHEELHOUSE --confirm
```

The destination must be new inside a mode 0700 parent. The installer uses isolated Python, disables indexes and dependency resolution, checks wheel hashes and runs pip check. Inspect failed partial environments and choose a fresh destination. Configure paths.litellm to point at the resulting CLI. No curated wheel set ships with this preview.

## Maintenance

Run ads status for active selections. Run ads doctor to check dependencies and configuration consistency. Run ads verify separately for live services. Keep JSON reports private. For model or port changes edit a private input copy and run ads configure --config FILE --dry-run, then apply without the final flag. Stop and restart foreground processes yourself.

Back up the entire private state while idle. ads repair reconstructs gateway settings from valid JSON. ads upgrade regenerates configuration with the currently installed script. Review new releases and replace the script separately. ads rollback switches to the previous generation. Check provider and cost settings before restarting. Earlier generations remain in state. If the pointer is lost, restore the trusted backup. For interrupted first installs move incomplete state aside and explicitly reuse any retained workspace. Never merge untrusted generation files.

## Optional functional validation

Run ads test-local only with a trusted local gateway and synthetic model environment. It performs authentication controls, a short completion, a streamed number, a synthetic function result round trip and a one-token usage check. It never executes model-supplied functions. The client collects event lines before validation. It does not measure streaming latency or verify tokenizer limits. An unexpected server on the configured port could forward requests elsewhere. Verify routing independently.

## Exit status

Zero means the requested operation completed. One indicates a runtime failure. Two means a precondition or assertion failed. Three means security coverage is incomplete. Foreground vendor programs replace the launcher and return their own exit codes. Wizard prompts are interactive. Automated checks emit JSON lines.

## Installing a standalone vendor binary

Use official downloads only. Verify signatures and platform compatibility first. On native Linux or macOS use ads vendor TOOL ABS_SOURCE SHA256 ABS_BIN_DIR --confirm for a standalone codex, claude or ollama executable. Provide an independently trusted lowercase SHA-256 of the extracted file and an existing private mode 0700 destination directory. No existing name is replaced. The adapter copies bytes, checks the digest and basic file format, then installs without execution. It does not verify signing identity, extended attributes, CPU compatibility or bundled libraries. Use the official installer instead when quarantine metadata, application bundles or supporting resources are required. Point paths at the installed file. Updates require a fresh private destination.
