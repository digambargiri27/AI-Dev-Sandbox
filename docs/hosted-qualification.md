# Hosted qualification • HOLD

Manual runs only after the pre-publication review and separate authorization for hosting. No deployment or artifact uploads. Keep local Codex permissions unchanged. Do not rerun the local binary to resolve semctl.

## External verification required

Complete the checkout review below before setting VERIFIED_CHECKOUT_SHA to the pinned commit. No other external action remains. Verify current standard hosted labels, repository entitlement, cost, image OS and CPU, PowerShell, Ruby, unprivileged sandbox tools and native CPython 3.14 tool-cache availability independently. Set VERIFIED_RUNNERS to a JSON array containing only verified labels. The Linux x64 control runner is required. Set PRIVACY_REVIEWED_SHA to the reviewed full default-branch commit only after sign-off. Leave these variables and HOSTED_EXECUTION_APPROVED unset during HOLD preparation. No hosted runner availability or pricing was verified offline.

## Global execution gate

Every job requires HOSTED_EXECUTION_APPROVED to be exactly `true`. Missing, empty and unexpected values block execution. GitHub compares strings without regard to case, so the guard also requires a JSON boolean. Invalid casing can produce an expression error. Both manual dispatches require explicit privacy_reviewed confirmation (default false), branch type and the full default-branch ref. Before checkout, the entry jobs repeat the approval and ref checks with case-sensitive shell comparisons. A case-only branch mismatch may allocate an entry runner before rejection. Native and enforcement jobs depend on successful source checks.

Both workflows share the repository concurrency group ai-dev-sandbox-hosted. A new dispatch can cancel an earlier run of either workflow, even if the new run later fails its job gates. Native targets run one at a time. The optional enforcement job may overlap a native job. These controls do not set a billing cap. Restrict variable administration and check for inherited organization settings.

Public repository eligibility for standard hosted runners does not establish account-level zero-spending protection. Independently verify the billing owner, plan, runner classes, storage and retention charges, external services and enforceable controls preventing paid overages. Budget alerts alone cannot guarantee zero spend. Keep HOSTED_EXECUTION_APPROVED unset pending explicit user approval, runner compatibility tests or evidence, action security review and billing verification. If any costs or controls remain uncertain, keep execution disabled.

## Checkout v7.0.1 static review

All four uses and both checkout approval comparisons pin actions/checkout commit `3d3c42e5aac5ba805825da76410c181273ba90b1`. The operator reports GitHub verified the commit signature and the release was published 2026-07-20T15:10:05Z. Cached package metadata identifies version 7.0.1, MIT, ESM and Node.js 24 or later. The action manifest selects node24 for the main and post-job entry point. It accepts persist-credentials and fetch-depth. All jobs disable credential persistence and use contents read access. Full history remains limited to source and documentation review. The default unsafe fork checkout override stays off.

Require Actions Runner 2.327.1 or newer for Node 24 and Git 2.18 or newer for a real Git checkout. The REST fallback cannot supply the history needed for privacy review. The README lists runner 2.329.0 for authenticated Git from Docker container actions, which these workflows do not use. Verify hosted runner images and runtime support on every selected target before activation. All three previously computed raw-byte SHA-256 values matched the independent Step 37F terminal records exactly. This comparison covers the three listed files only. The checkout main and post-job executable bundle dist/index.js remains unreviewed and absent from the cache. Review that executable bundle against the signed revision before enabling hosted execution.

File | SHA-256 matched to Step 37F
---|---
action.yml | d59219cb79590abdb877deaa14e3b65a00c05318bf5a6f3b989b9162b5d08c35
package.json | 8b1127cee8fbd48ed687737f631f6e49a767a8e9484a87a7fb8fe913118d52c4
README.md | 3df94d90d0df6df603a549cc779bc6cab4b21f8deef82eb6fef1f4d88b788174

## Candidate runners

Target | Candidate hosted label | Functional scope | Missing verified hosted locks
---|---|---|---
macOS ARM64 | macos-15 | Unix lifecycle | Audit
macOS x64 | macos-15-intel | Unix lifecycle | Build and audit
Linux ARM64 | ubuntu-24.04-arm | Unix lifecycle | Build and audit
Linux x64 | ubuntu-24.04 | Unix lifecycle and separate namespace job | Build and audit
Windows ARM64 | windows-11-arm | Startup and rejection | Build and audit
Windows x64 | windows-2025 | Startup and rejection | Build and audit

All six native targets are blocked. This table describes native jobs only. Source, preview and optional Linux enforcement jobs retain their independent approval gates. No hosted run has been authorized.

## Native lock admission

For each exact target, independently verify the complete build and pip-audit dependency closures, including transitive wheel hashes, against the intended OS, CPU and Python ABI. Review the public files requirements-<target>.lock and requirements-audit-<target>.lock, add them to the publication allowlist and register each approved file's SHA-256 in scripts/plan_ci.py. The private Step 36 audit environment remains local evidence. No audit lock has been approved for hosted use. Never substitute another target's lock.

The planner rejects unknown runner labels and omits targets missing either approval. A registered lock that is missing, linked or changed fails validation. With no eligible rows, native_ready is false and the native job is skipped before matrix expansion. Skipped targets provide no qualification evidence. The native runner checks its platform and both locks again before dependency installation. Both environments require hash-checked wheels and dependency consistency checks before packaging. No unpinned fallback is permitted.

## Evidence and limits

- Source runs Ruby reference tests, static preview generation, privacy checks and Python tests. Each native job repeats Python regression on its own OS. The manual documentation workflow only renders and scans.
- Build jobs require matching OS, hosted CPU, Python architecture and executable header. They record byte size and SHA-256, produce artifact.json, build-requirements.txt, a CycloneDX 1.5 build inventory and SHA256SUMS in build/native. The manifest is logged. Files expire with the runner. Audit the resolved package list using pip-audit in a separate environment. Package installation and advisory queries require approved hosted network access and disclose dependency names and versions. Review and hash-lock the full target-specific build and audit tools before dispatch. CPython, bootloader and bundled native library advisories, full runtime SBOM, license checks, signature review and independent manifest verification remain separate gates.
- Native launches use fresh fixtures per startup flag and lifecycle, an absolute copied executable, synthetic home, cache, temporary files and explicit arguments. The child receives an allowlist of variables, no runner token, SSH agent or build environment. Startup checks reject stderr and leftover temporary files. Hosted Python is still installed. A clean machine test remains outstanding.
- Linux requires unprivileged bubblewrap, isolated namespaces, a read-only system tree and writable fixture. macOS requests a temporary sandbox-exec policy restricting data reads, writes, execution and network. This deprecated tool and policy are unverified. Metadata, IPC and system resources are not comprehensively isolated. Missing Unix controls fail the smoke run without fallback. Windows has environment hygiene only. No filesystem or network confinement is claimed there. Windows installation is intentionally blocked.
- The optional enforcement job exercises actual synthetic Linux namespace probes, including workspace writes, inaccessible canaries, symlinks, network namespace separation and no-new-privileges. Unsupported prerequisites fail the job. Exit 3 from the application probe means agent enforcement is still unsupported. These probes do not certify the native process, agent, DNS or external connectivity. Require separate positive and negative controls under docs/security.md. Disposable runners alone provide no strict application isolation.


## pip bootstrap

Source tests run without seeded pip. Native jobs reject the known vulnerable host pip and use the hosted interpreter's pip with --python to install the single hash-locked pip wheel into a fresh environment created with --without-pip. The verified build pip bootstraps the audit environment the same way. Both retain the exact pip requirement during subsequent installs. The macOS ARM64 job installs all seven wheels from requirements-macos-arm64.lock using --force-reinstall --only-binary=:all: --require-hashes, then checks the exact installed version inventory. The reported PyPI metadata match covers archive integrity. Two wheels have verified publisher attestations. Five remain open, as does clean-environment qualification. Other targets cannot build until their own complete lock pairs are verified. Missing matching wheels, checksum errors or version mismatches stop the job.

## Step 37G final validation • HOLD

Local regression coverage parses both YAML documents and checks the job conditions, permissions, immutable checkout pin, credential handling, concurrency and publication restrictions. The two workflows use the same pre-checkout guard. With synthetic inputs the checked Bash guard accepted lowercase true on the default branch and rejected 11 missing, empty or invalid approvals and five invalid ref or branch cases. The planner rejected missing lock files and admitted zero native targets from all six labels.

The operator verified the upstream commit identity and signature. The three matching SHA-256 records cover the manifest, package metadata and README. They do not establish the safety of dist/index.js or its bundled dependencies. The main and post-job JavaScript still require security review. Node.js 24 is declared in the manifest. Compatibility on GitHub-hosted runners has not been demonstrated.

These are offline policy checks. GitHub expression evaluation, cancellation behavior, runtime compatibility and actual billing controls remain untested. No workflow execution or activation was authorized.
