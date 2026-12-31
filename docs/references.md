# Upstream review queue

These links are starting points for integration review. The build-wheel evidence below has a separate scope. Record tested versions, hashes and terms in release evidence.

- [Codex](https://developers.openai.com/codex/) — verify login, flags, sandbox profiles and subscription eligibility.
- [Claude Code](https://code.claude.com/docs/) — verify gateway variables, sandbox settings and auxiliary requests.
- [LiteLLM](https://docs.litellm.ai/) — check proxy schema, aliases, keys, fallback and Messages support.
- [Ollama](https://docs.ollama.com/) — check inventory API, binding and model licenses.
- [OpenRouter](https://openrouter.ai/docs/) — verify pricing, provider selection and retention.
- [NVIDIA](https://build.nvidia.com/) — verify hosted IDs, quotas and provider naming.
- [Bubblewrap](https://github.com/containers/bubblewrap) — review flags, namespace support and distribution patches.
- [Ruby](https://www.ruby-lang.org/en/downloads/) — select maintained runtimes and review default gem vulnerabilities.
- [GitHub Actions](https://docs.github.com/actions) — see docs/hosted-qualification.md for the checkout v7.0.1 commit, static review and outstanding evidence. Pages deployment remains disabled.
- [PyInstaller release notes](https://pyinstaller.org/en/v6.17.0/CHANGES.html) — check Python 3.14 support and platform limitations before building.

## Step 36 • Build dependency evidence

Scope is the seven wheel files pinned in requirements-macos-arm64.lock. NOTICE.md records file-specific license terms. Keep downloaded files, raw attestations, audit reports, verifier environments and local settings outside the publication candidate.

### Integrity and vulnerability results

All SHA-256 entries matched local wheel archives in the three reviewed sets. Counts are per lock and may overlap. The independent build wheel review checked PyPI metadata. Offline comparison also matched the five cached release records and both attestation subject names and digests. A digest match identifies bytes. It cannot establish who published them or whether installed files match those bytes.

Set | Wheel digests matched | Manual vulnerability audit
---|---|---
macOS ARM64 build | 7/7 | No known vulnerabilities reported
pip-audit 2.10.1 environment | 28/28 | No known vulnerabilities reported
pypi-attestations 0.0.32 environment | 30/30 | No known vulnerabilities reported

The operator installed the verifier offline using hash-pinned dependencies. These vulnerability results reflect the advisory data available during the manual checks. Refresh them for each release candidate. Local tool locks are private evidence and do not establish matching hosted environments.

### Cryptographic publisher verification

The operator reported successful PEP 740 verification for the following two publish attestations. This review inspected the stored statements without running the verifier. The repository identities and wheel subjects matched. The evidence covers publication of these particular wheels and does not establish reproducible builds.

- pip 26.3.1 — [pypa/pip](https://github.com/pypa/pip)
- packaging 26.4 — [pypa/packaging](https://github.com/pypa/packaging)

### Alternative upstream release references

The remaining five cached provenance responses contained no attestation bundles. Cached upstream tag references agreed with the manual records below. These are release references only. They do not verify a tag signature, bind a wheel to a publisher or prove that a wheel was built from the referenced source.

Dependency | Tag | Object type | Object ID
---|---|---|---
altgraph | v0.17.5 | commit | 3719ef2991e982c5d13c8ab76693a41fd8c183a3
macholib | v1.16.4 | commit | ce372341933e1cee39c33b03820906fc14536593
PyInstaller | v6.17.0 | commit | 3f596f66feebe3a7d247248f95f76c071d08b832
pyinstaller-hooks-contrib | v2026.11 | commit | b3958c85c720bc027071c1507f35df330289b7e0
setuptools | v84.2.1 | annotated tag object | 0bd1a74f8056b50274167982b9f1357da150afbc

The setuptools object ID identifies the tag itself. Its target commit remains unresolved here. Before approval, obtain stronger evidence for each outstanding wheel or document an explicit release-owner disposition of the residual risk. Independently qualify the build and inspect the final executable's contents and license obligations.
