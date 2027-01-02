# Hosted qualification • HOLD

Manual runs only after the pre-publication review and separate authorization for hosting. No deployment or artifact uploads. Keep local Codex permissions unchanged. Do not rerun the local binary to resolve semctl.

## External verification required

Require an independent review of both workflow bootstraps. VERIFIED_BOOTSTRAP_SHA must match the exact reviewed project commit. Keep it unset during HOLD. No external actions remain. Verify current standard hosted labels, repository entitlement, cost, image OS and CPU, PowerShell, Ruby, unprivileged sandbox tools and native CPython 3.14 tool-cache availability independently. Set VERIFIED_RUNNERS to a JSON array containing only verified labels. The Linux x64 control runner is required. Set PRIVACY_REVIEWED_SHA to the reviewed full default-branch commit only after sign-off. Leave these variables and HOSTED_EXECUTION_APPROVED unset during HOLD preparation. Step 54C confirmed documented standard public eligibility. Actual image assignments and account-specific charges require confirmation.

## Global execution gate

Every job requires HOSTED_EXECUTION_APPROVED to be exactly `true`. Missing, empty and unexpected values block execution. GitHub compares strings without regard to case, so the guard also requires a JSON boolean. Invalid casing can produce an expression error. Both manual dispatches require explicit privacy_reviewed confirmation (default false), branch type and the full default-branch ref. Before checkout, the entry jobs repeat the approval and ref checks with case-sensitive shell comparisons. A case-only branch mismatch may allocate an entry runner before rejection. Native and enforcement jobs depend on successful source checks.

Both workflows share the repository concurrency group ai-dev-sandbox-hosted. A new dispatch can cancel an earlier run of either workflow, even if the new run later fails its job gates. Native targets run one at a time. The optional enforcement job may overlap a native job. These controls do not set a billing cap. Restrict variable administration and check for inherited organization settings.

Public repository eligibility for standard hosted runners does not establish account-level zero-spending protection. Independently verify the billing owner, plan, runner classes, storage and retention charges, external services and enforceable controls preventing paid overages. Budget alerts alone cannot guarantee zero spend. Keep HOSTED_EXECUTION_APPROVED unset pending explicit user approval, runner compatibility tests or evidence, bootstrap security review and billing verification. If any costs or controls remain uncertain, keep execution disabled.

## Anonymous Git bootstrap • Step 54A.13

The 2027-01-01 release snapshot still pointed to v7.0.1. Decision 017 replaces the external action on this branch. The bootstrap is inline because no repository script is available before checkout. A YAML anchor shares the step across qualification jobs. Tests compare the preview copy and all job bindings. Review even unrelated new commits before renewing the separate bootstrap and privacy approvals. Protect workflow edits and variable administration. A modified workflow could remove its own checks.

Require runner-provided isolated Python 3.12 or newer and a patched Git supporting atomic fetch. Verify Python and Git paths, Git HTTPS helpers, trusted roots, image architecture and anonymous public access independently for every label. Use a literal Bash shell because the step shell field cannot evaluate runner.os. A case statement reads RUNNER_OS at runtime and rejects unknown values. Linux and macOS use python3 and system Git. Windows requires Git Bash, python and the standard Git for Windows installation with a restricted child PATH. Pass the quoted here-document to isolated Python with -I -S -B. Verify shell handling, Windows junctions, case and device names, LF conversion, long paths, temporary directories and cleanup. No automatic software installation or authenticated fallback is allowed.

A clean private staging directory under an empty canonical workspace holds the repository until verification. Git receives an explicit environment without the job token, SSH agents, inherited Git settings or credential helpers. It fetches all public heads and tags from a fixed HTTPS origin with redirects disabled. Only main at the reviewed event SHA is accepted. The bootstrap checks the fetched branch, object type, full history, object consistency, portable paths and detached HEAD, then checks the advertised default and tip again. It rejects links, gitlinks, unexpected attribute rules and LFS pointers. Reassess these restrictions before adding new file types or renaming the default branch.

This trusts runner tools, TLS roots and exclusive workspace access. It cannot prevent changes after the final observation, authenticate a publisher signature, enforce an egress firewall or guarantee cleanup after forced termination. Discard failed runners. The job retains read-only repository permission. No token is supplied to Git. Local fixture tests substitute file transport and exercise Git without contacting GitHub. A controlled hosted pilot still needs separate authorization.

### Step 54A.15 • Controls and limits

Python must report at least 3.12, isolated mode and disabled site initialization before junction checks. The resolved interpreter must be outside the workspace. PATH resolution happens before these checks. Validate the runner's PATH, interpreter origin, Git locations and TLS helpers independently. A compromised interpreter can defeat its own checks.

During checkout Git uses an allowlisted environment and command-line settings. Repository-local settings persist after promotion, including the empty hook directory at the final workspace's .git/disabled-hooks, reset credential helper and extra header lists, HTTPS transport defaults, certificate checks, no redirects, no automatic submodule recursion, object checks, disabled filesystem monitor and automatic GC. Later processes do not inherit bootstrap environment isolation. More specific settings, command options, environment overrides or later writes may supersede protections. Do not introduce authenticated or unreviewed Git operations. Revalidate if relocating the workspace.

The preflight allows up to 256 advertised branches and tags. The fetched ref set must match. Full history remains required. Free disk checks require 512 MiB before discovery and 256 MiB after fetch. After fetch, reject over 20,000 objects, 8 MiB per object or 128 MiB total logical object bytes. Reject over 2,000 tree entries or 64 MiB of worktree blobs counting duplicate paths. Review growth before adjusting thresholds. Every component must pass portable name and case checks. Only the exact approved root attributes file is allowed.

Git subprocesses receive up to 180 seconds each within a shared 300-second deadline. Python reads at most 2 MiB plus one detection byte from each temporary output file. These checks cannot cap download bytes, temporary file growth, Git memory, descendant processes or subsequent history scan cost. Verify disk headroom and job cancellation separately. Failures report fixed stage names. Promotion attempts reverse-order rollback on catchable interruptions. Forced termination, concurrent interference, failed rollback or a compromised runner still require discarding the workspace.

## Historical action evidence • superseded

File | SHA-256 matched to Step 37F
---|---
action.yml | d59219cb79590abdb877deaa14e3b65a00c05318bf5a6f3b989b9162b5d08c35
package.json | 8b1127cee8fbd48ed687737f631f6e49a767a8e9484a87a7fb8fe913118d52c4
README.md | 3df94d90d0df6df603a549cc779bc6cab4b21f8deef82eb6fef1f4d88b788174

## Candidate runners

Target | Candidate hosted label | Functional scope | Outstanding hosted lock approvals
---|---|---|---
macOS ARM64 | macos-15 | Unix lifecycle | Both digests registered, execution blocked
macOS x64 | macos-15-intel | Unix lifecycle | Build and audit
Linux ARM64 | ubuntu-24.04-arm | Unix lifecycle | Build and audit
Linux x64 | ubuntu-24.04 | Unix lifecycle and separate namespace job | Build and audit
Windows ARM64 | windows-11-arm | Startup and rejection | Build and audit
Windows x64 | windows-2025 | Startup and rejection | Build and audit

Only macOS ARM64 is conditionally eligible. Hosting remains blocked for every job. This table describes native jobs only. Source, preview and optional Linux enforcement jobs retain their independent approval gates. Any further dispatch requires separate authorization.

## Native lock admission

For each exact target, independently verify the complete build and pip-audit dependency closures, including transitive wheel hashes, against the intended OS, CPU and Python ABI. Review the public files requirements-<target>.lock and requirements-audit-<target>.lock, add them to the publication allowlist and register each approved file's SHA-256 in scripts/plan_ci.py. Step 54B verified requirements-audit-macos-arm64.lock offline against the private Step 36 evidence. See [build records](builds.md) for scope. Step 54D registers only the macOS ARM64 pair and checks the separate pip lock digest. Registration alone cannot authorize execution. Never substitute another target's lock.

The planner rejects unknown runner labels and omits targets missing either approval. A registered lock that is missing, linked or changed fails validation. With no eligible rows, native_ready is false and the native job is skipped before matrix expansion. Skipped targets provide no qualification evidence. The native runner checks its platform and both locks again before dependency installation. Both environments require hash-checked wheels and dependency consistency checks before packaging. No unpinned fallback is permitted.

## Step 54D • First pilot proposal only

The reviewed runner-images main commit is 3d8475659fdb1dd8d916b36210cc758e3907ef73. The January 1, 2027 05:22:37 UTC PyPI snapshot reported no advisories or yanked selected wheels for the 33 unique locked coordinates. Reassess freshness at dispatch. Review actual host pip, Git and linked TLS libraries separately.

| Standard label | ImageVersion | Required cache entry below RUNNER_TOOL_CACHE |
|---|---|---|
| ubuntu-24.04 | 20261129.29.1 | Python/3.14.10/x64/bin/python3 |
| macos-15 | 20261215.0602.1 | Python/3.14.11/arm64/bin/python3 |

Preflight requires the exact image and cache selection, 64-bit standard CPython, native architecture, matching SOABI, TLS roots and unseeded environments. Reject patch or image drift, free-threaded builds and missing tools without downloading replacements. Review sanitized Git, Ruby, PowerShell, Xcode, compiler, SDK and pip evidence against the assigned images. Tool versions and paths rely on runner trust. The Ubuntu release sample lacked matching x64 corroboration. Confirm the actual image in job setup. GitHub announced macOS 15 deprecation starting August 2, 2027 and retirement November 29, 2027. Review a successor separately before that deadline.

Image refresh requires a separate review. On drift, retain the expected and observed numeric versions (missing or malformed values are labeled), close the approval gate and compare official release records with the pinned manifest and runner setup log. Recheck tool paths, patch versions, ABI, lock tags, TLS and advisory evidence. Update the pins, fixtures and this table in a reviewed change. Repeat offline checks and bind fresh approvals to the new integrated SHA. Never switch images or fetch Python on failure.

Host acceptance requires PATH Git 2.56.1 and PowerShell 7.6.10 on Ubuntu or 7.6.11 on macOS. Require Ubuntu Ruby 3.2.3. On macOS require Xcode 16.4, Apple clang 17.0.0, SDK 15.5 and executable developer tools. After anonymous checkout, check /usr/bin/git separately for 2.56.1 or Apple Git 2.29+ on macOS, SHA-1 object format support and the dispatched HEAD. The successful atomic fetch is a functional prerequisite. These checks occur after initial trust in runner tools. Require Python OpenSSL 3 or later to exclude the obsolete 1.1.1 line, TLS 1.2 minimum, hostname checks, required certificate verification and trusted roots. Review actual Git transport libraries and patch status separately. Inventory and policy matches establish neither provenance nor vulnerability clearance.

Resource gates require at least 512 MiB estimated available memory, 2 GiB free disk and 180 seconds of estimated headroom at each preflight. The estimate reserves five minutes for startup and checkout. The 20-minute source and 35-minute native job timeouts remain authoritative. These checks cannot guarantee peak capacity.

After separate approval only, confirm public standard routing, spending blocks, restricted Actions and an independently reviewed integrated main commit. Require VERIFIED_RUNNERS equal to ["ubuntu-24.04","macos-15"] for the pilot. Bind PRIVACY_REVIEWED_SHA and VERIFIED_BOOTSTRAP_SHA independently to that full commit. Set HOSTED_EXECUTION_APPROVED to lowercase true last. Dispatch check.yml once from main with privacy_reviewed true and enforcement false. Keep preview idle. The successful source job automatically schedules the one eligible native job. No pause separates them. Cancel unexpected work and disable the global switch immediately on failure or completion. Restore temporary variables and verify no other jobs remain.

The native job verifies both inventories and pip consistency, builds once and verifies the thin ARM64 executable, mode, size (1–128 MiB), SHA-256 and strict ad hoc signature. Repeat signature and digest checks on the copied test file. A verified ad hoc CodeDirectory identifies signed contents without establishing publisher identity or notarization. The CycloneDX inventory includes build tools, NOTICE.md digest, outer archive files and PYZ modules. Unknown native library licenses, nested resources, signature provenance and full redistribution review remain release blockers.

For each hosted macOS smoke phase, compile the synthetic C probe in the existing fixture agent slot. Require the identical sandbox policy to permit fixture I/O, temporary library copying and loading, and private System V semaphore creation, GETVAL and removal. Require permission denial for outside reads and writes, executable writes, loopback binding, outbound loopback connection and unauthorized execution. First require the synthetic probe alone outside the candidate profile to bind and deliver a byte to a live parent-owned IPv4 loopback listener. Under the profile require EACCES or EPERM separately at bind and connect to the same listener on a fresh socket. Socket creation failure, refusal or timeout blocks qualification. This covers local TCP only. No external endpoint is contacted. Delete probe files before explicit help, version or lifecycle checks. Verify the copied digest around each command and reject temporary extraction residue. Timeout or interruption triggers process-group cleanup. Failed controls, signature, audit, extraction or IPC block qualification. Never retry unrestricted. Discard the runner on failure. POSIX supervision requires single ownership and non-reaping waitid support. Bound each compiler invocation to 40 seconds, the positive and restricted probes to 5 and 15 seconds and each CLI command to 30 seconds. Limit each output stream to 1 MiB. Reject lingering pipes. Defer catchable interrupts through cleanup, allow a failing live group 0.5 seconds after TERM, sweep the reserved group with KILL even after success and wait up to five seconds for the leader. Signal permission failures block qualification. The probe defers INT, TERM and HUP until semaphore removal is attempted. Forced termination, escaped groups or runner compromise can leave resources behind.

## Evidence and limits

- Source runs Ruby reference tests, static preview generation, privacy checks and Python tests. Each native job repeats Python regression on its own OS. The manual documentation workflow only renders and scans.
- Build jobs require matching OS, hosted CPU, Python architecture and executable header. They record byte size and SHA-256, produce artifact.json, build-requirements.txt, a CycloneDX 1.5 build inventory and SHA256SUMS in build/native. The manifest is logged. Files expire with the runner. Audit the resolved package list using pip-audit in a separate environment. Package installation and advisory queries require approved hosted network access and disclose dependency names and versions. Review and hash-lock the full target-specific build and audit tools before dispatch. CPython, bootloader and bundled native library advisories, full runtime SBOM, license checks, signature review and independent manifest verification remain separate gates.
- Native launches use fresh fixtures per startup flag and lifecycle, an absolute copied executable, synthetic home, cache, temporary files and explicit arguments. The child receives an allowlist of variables, no runner token, SSH agent or build environment. Startup checks reject stderr and leftover temporary files. Hosted Python is still installed. A clean machine test remains outstanding.
- Linux requires unprivileged bubblewrap, isolated namespaces, a read-only system tree and writable fixture. macOS requests a temporary sandbox-exec policy restricting data reads, writes, execution and network. This deprecated tool and policy are unverified. Metadata, IPC and system resources are not comprehensively isolated. Missing Unix controls fail the smoke run without fallback. Windows has environment hygiene only. No filesystem or network confinement is claimed there. Windows installation is intentionally blocked.
- The optional enforcement job exercises actual synthetic Linux namespace probes, including workspace writes, inaccessible canaries, symlinks, network namespace separation and no-new-privileges. Unsupported prerequisites fail the job. Exit 3 from the application probe means agent enforcement is still unsupported. These probes do not certify the native process, agent, DNS or external connectivity. Require separate positive and negative controls under docs/security.md. Disposable runners alone provide no strict application isolation.


## pip bootstrap

Source tests run without seeded pip. Native jobs require a stable numeric host pip at least 26.2 (the PYSEC-2026-3721 fix) before installation and use the hosted interpreter's pip with --python to install the single hash-locked pip wheel into a fresh environment created with --without-pip. The verified build pip bootstraps the audit environment the same way. Both retain the exact pip 26.3.1 requirement during subsequent installs. The macOS ARM64 job installs all seven wheels from requirements-macos-arm64.lock using --force-reinstall --only-binary=:all: --require-hashes, then checks the exact installed version inventory. The reported PyPI metadata match covers archive integrity. Two wheels have verified publisher attestations. Five remain open, as does clean-environment qualification. Other targets cannot build until their own complete lock pairs are verified. Missing matching wheels, checksum errors or version mismatches stop the job.

## Historical Step 37G validation • superseded

Local regression coverage parses both YAML documents and checks the job conditions, permissions, immutable checkout pin, credential handling, concurrency and publication restrictions. The two workflows use the same pre-checkout guard. With synthetic inputs the checked Bash guard accepted lowercase true on the default branch and rejected 11 missing, empty or invalid approvals and five invalid ref or branch cases. The planner rejected missing lock files and admitted zero native targets from all six labels.

The operator verified the upstream commit identity and signature. The three matching SHA-256 records cover the manifest, package metadata and README. They do not establish the safety of dist/index.js or its bundled dependencies. Step 54A subsequently assessed the bundle. Its partial assurance result precludes restoring the action without renewed review.

Step 37G covered offline policy checks only. Cancellation behavior, native runtime compatibility and current billing controls still need verification.

## macOS interpreter metadata diagnostics • Step 54E

The maintainer reported that run 7 passed Ubuntu source qualification and anonymous checkout. On macOS, the resolved candidate fell outside the cache. The diagnostic applies only to Darwin ARM64, the arm64 target, image version 20261215.0602.1 and the configured Python 3.14.11 entry.

For the reviewed macOS ARM64 image, an interpreter cache-boundary failure triggers a metadata-only diagnostic for the expected Python 3.14.11 cache and framework layout. Inspection uses fixed labels, bounded sequential ancestor checks, file types, numeric ownership and permission bits. Unexpected symbolic links or component types stop further inspection. Raw paths and unexpected link destinations are not emitted. ACL evidence is unavailable; no ACL subprocess is executed. Inspection is not race-free and does not establish executable identity or filesystem safety. The original cache-boundary rejection remains nonzero, and framework interpreter execution is not authorized.

After selection resolves the candidate and detects an escape, the diagnostic inspects the canonical cache root from the filesystem anchor, with a maximum of 15 components below the anchor. Only an exact cache bin link to the reviewed framework bin directory permits inspection of its ancestors and Python alias. Only the exact relative alias python3.14 permits inspection of the final entry. A final symlink stops inspection. Missing metadata yields an unavailable status. The report goes to stderr and selection returns no interpreter path, even if diagnostics fail.
