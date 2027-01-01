# Progress

## 1 • Planning
Created PLAN.md, DECISIONS.md and docs/security.md. Ruby standard library import probe passed. Offline Ruby selected. No platform is certified. Next implement CLI and preflight.

## 2 • Framework
lib/core.rb adds typed configuration, wizard, path checks, tool discovery and preflight. Ruby syntax passed. Hardware and upstream compatibility remain incomplete. Next connect providers and generation management.

## 3 • Integration
Added lib/routes.rb and lib/state.rb. Syntax passed. Local and optional provider configuration, official login delegation, hidden input, immutable generations and loopback probes are implemented. Live compatibility, token handling in children and fallback are unverified. Next add security probes and CLI dispatch.

## 4 • Security and entry point
Added lib/probe.rb, lib/cli.rb, templates/, scripts/build.rb and bin/ai-dev-sandbox. Build and version smoke passed. Linux namespace experiment is separate from agent enforcement. Strict remains unavailable. Next exercise lifecycle with fixtures.

## 5 • Lifecycle tests
Added tests/run.rb and lib/setup.rb with hardware estimates, version probes and an offline hash-locked Python environment installer. Ran ruby --disable-gems tests/run.rb on macOS. 36 assertions passed including mocked endpoints, cost rejection, workspace conflict cleanup, symlink rejection and rollback. Direct shebang execution encountered restricted global gem discovery. Offline bootstrap, Linux namespaces, Windows, real clients and services remain untested. Next build and check the manual.

## 6 • Documentation
Created README.md, configs/, docs/, CONTRIBUTING.md and scripts/site.rb. Built ten static pages with local search and checked internal links. Diagrams use plain text for offline access. Visual, browser and remote link checks remain open. Next scan and prepare release gates.

## 7 • Local review and release hold
Created RELEASE.md, LICENSE, NOTICE.md, SECURITY.md, workflows, scanner, packaging scripts and preview dist/. Added lib/validation.rb, lib/vendor.rb, tests/models.rb and tests/linux.rb. Corrected template filenames and strengthened exact-name and content assertions. Authentication, streaming, tool round trips, token usage and native file installation use synthetic fixtures. No existing infrastructure or remote service was used.

Local evidence on macOS with Ruby 2.6 and global gems disabled includes 51 passing assertions, a reproducible executable, ten linked pages, two parsed workflow YAML documents and verified preview file checksums. Source and generated-output heuristic scans passed. No Git history was available. No browser, provider, native dependency installation, CI, platform security or package signing results are implied.

Decision: hold public release. Runtime packaging, independent secrets review, platform enforcement, provider verification and the other RELEASE.md gates are open. Next run the checked-in source tests in clean maintained Ruby environments and the separate native Linux fixture in a disposable VM with bubblewrap. Record versions and denial evidence before extending support.

## 8 • Python source preview and packaging preparation

Reviewed the Ruby modules and fixtures. Python is primary. The Ruby prototype and generated executable remain intact. See TRACEABILITY.md for coverage. Added the CLI, wizard, typed JSON validation, hardware and tool discovery, generation management, preflight, gateway checks, agent launchers, offline helpers, platform policy and a native Linux fixture. Updated the manual, native build workflow and release gates. The Python default uses separate state. No project or sandbox settings were imported.

Local evidence with the project interpreter includes 20 passing unittest cases, CLI help, compiled build scripts, two parsed workflow YAML documents and 11 generated manual pages with internal links checked. Filesystem lifecycle tests used temporary synthetic directories. Hardware metrics, service responses, agent dispatch and dependency installation were simulated. No live credentials, external inference, dependency installations or publication were used.

HOLD remains in effect. No native builds, live upstream compatibility, Linux namespace trial, WSL2 host isolation, Windows ACL enforcement, strict containment, CI execution, browser tests, signing or independent release scans are claimed. Full Ruby parity remains open. No third-party Python runtime dependency is required. PyInstaller is absent. The build manifest selects 6.17.0 from the Python 3.14 compatible release line. Local wheel compatibility, transitive packages and advisories remain to be verified.

Next action for the owner is to review the build manifest and run ./.venv/bin/python3 -m pip install -r requirements-build.txt in the dedicated project environment outside Codex. Then run the build in docs/builds.md and verify launch and template extraction on a clean isolated machine without Python. Follow with native target trials and the remaining RELEASE.md gates.

## 9 • macOS ARM64 packaging attempt • HOLD

Supersedes the dependency blocker in section 8. PyInstaller 6.17.0 loaded under Python 3.14.6. pip check reported no broken requirements. pip disabled its unavailable cache. requirements-macos-arm64.lock records seven installed versions without package hashes.

./.venv/bin/python3 scripts/freeze.py exited 1 during PyInstaller processing at the per-user Library/Application Support/pyinstaller cache. The diagnostic capture truncated the underlying errno. The native output directory was empty. No cache relocation, permission changes or packaging retries were attempted. Architecture, size, SHA-256, standalone execution and no-Python qualification remain unverified.

Restored repeated-option rejection and diagnostic fields. Added synthetic cloud wizard coverage. All 23 tests passed with ./.venv/bin/python3 -m unittest discover -s tests. The source CLI passed ./.venv/bin/python3 scripts/smoke.py including strict denial, wizard and config dry runs, diagnostic redaction, synthetic tool version, template generation and safe archive. Updated freeze.py compiled successfully. The post-build checks now inspect the artifact and launch a temporary copy with a minimal environment. They have not run on a native executable.

Next action for the owner is to run the build command in an authorized macOS ARM64 build environment with normal PyInstaller cache access. Capture the complete diagnostics and artifact evidence. Keep the current sandbox unchanged. Continue with clean-machine qualification and all outstanding release gates.

## 10 • Local cache resolved, macOS toolchain blocked • HOLD

Supersedes section 9's external build suggestion. Keep packaging inside the secure sandbox. The explicit project-local PYINSTALLER_CONFIG_DIR worked. PyInstaller reached lipo -thin arm64 on the cached _struct extension. xcode-select reported no developer tools available. Both lipo and freeze.py exited 1. No errno was emitted. The complete traceback is local in .build-cache/freeze.log. No executable was produced.

Added .build-cache/ to .gitignore and updated scripts/freeze.py to default to a project-local cache, honor local overrides and scope temporary files to the project. All 27 unittest cases passed, including four cache configuration tests. The new default has unit coverage only. Next prerequisite is an available Apple developer toolchain providing lipo inside the existing sandbox. Then run ./.venv/bin/python3 scripts/freeze.py and retain architecture, size, checksum and standalone fixture evidence. Native qualification remains open.

## 11 • Native artifact built, standalone startup blocked • HOLD

All four protected file opens returned EPERM without reading contents. The default lipo shim exited 1 at developer tool discovery. With the installed Command Line Tools bin directory first on the build PATH, PyInstaller completed. The copied executable failed --help and freeze.py exited 1. A minimal environment launch with project-local TMPDIR reproduced "Failed to initialize sync semaphore!" and "semctl: Operation not permitted" (exit 1). No filesystem path was implicated. All 27 source tests passed. Next obtain sandbox owner review of the semaphore denial, then rerun standalone and full synthetic CLI checks on the recorded artifact.

## 12 • Static startup review • HOLD

Owner reports independent ARM64, size, SHA-256 and strict signature checks passed. Reviewed source, generated specification, startup hooks and embedded Python control flow in docs/native-runtime-review.md. Both flags exit before dispatch. One-file extraction and child startup still require observation. No rebuild or native launch during review. Next obtain an isolated owner-provisioned semaphore policy and qualify each flag separately before wider synthetic smoke testing.

## 13 • Hosted preparation and source privacy review • HOLD

Preserved local semaphore restrictions and the existing native artifact. Manual CI separates source, native and Linux enforcement jobs. Six hosted candidates require external verification. PowerShell selects native Python from the runner cache. Build-only mode separates inventory, advisory audit and restricted standalone launch. Added architecture checks, build SBOM, checksum verification, isolated smoke fixtures, lifecycle checks and Ruby diagnostic parity. Removed mutable actions, uploads and deployment. See docs/hosted-qualification.md.

Offline checks passed with 34 Python tests, 51 Ruby assertions, source startup and lifecycle smoke, workflow YAML parsing, Ruby generation check, 11 documentation pages, 83 allowlisted files and 119 files including previews. Preview checksums matched. No history, external audit or native run was performed. Next complete independent source privacy and identity review before transfer. Verify runner eligibility, checkout provenance, dependencies and PowerShell externally before authorized hosted trials. Actual enforcement, clean-host tests, full parity and all outstanding release gates remain open.

## 14 • pip remediation and publication recheck • HOLD

Independent audit identified PYSEC-2026-3721 in pip 26.1.2. Owner installed pip 26.3.1 offline from a SHA-256-verified wheel and reported no known vulnerabilities on subsequent audits of both environments. Updated only the pip version in the macOS ARM64 inventory. The public single-wheel pin matched the verified remediation record byte for byte. Added CI bootstrap guards and local metadata verification. No packages changed during this review.

All seven installed project versions matched and pip check passed. All 37 Python tests passed. Workflow YAML parsed. The allowlist scan passed for 85 source files and 121 files including regenerated previews. Preview checksums matched. No native build or launch. Next complete independent privacy and history review, then validate hosted bootstrapping, dependency hashes and remaining target gates after authorization.

## 15 • macOS ARM64 wheel lock integrated • HOLD

Replaced the version-only macOS ARM64 inventory with the verified seven-wheel lock. All cached wheel hashes matched the independent PyPI metadata record. The bootstrap pip lock is unchanged and agrees exactly. Seven installed versions matched. Existing installed files were not verified against the wheels. No packages were installed and no native build or launch occurred.

Offline pip dry runs accepted the complete lock (exit 0) and rejected both missing and incorrect hashes (exit 1 each). All 39 Python tests passed. Both workflow YAML files parsed. The prior independent Gitleaks scan reported zero findings across 85 files. Revalidated 85 publication candidates and 121 files including generated previews. Next verify publisher provenance and complete privacy, runner and action review before clean hosted qualification. Five additional platform locks and audit-tool hashes remain open.

## Step 36 • Dependency provenance and license evidence • HOLD

Inspected cached records and seven build wheels as data only. SHA-256 matched 7/7 build, 28/28 audit and 30/30 verifier entries. The operator reported no known vulnerabilities across three environments and verified PEP 740 publication for pip and packaging with the offline hash-pinned verifier. Local statement subjects matched both wheel filenames and digests. Five upstream references matched, including the setuptools annotated tag object. These five remain unverified at the publisher level. See docs/references.md and NOTICE.md for the evidence and redistribution review.

Regression checks passed with 39 Python tests and 51 Ruby assertions. The allowlist covers 85 source files. Privacy checks cover those files and the regenerated preview (121 files total). Gitleaks covers the 85-file candidate only. No dependency, application, build, CI configuration or permission changes. Next await approval before further work. Open gates include the five provenance decisions, per-artifact license compliance, history review and clean hosted native qualification.

## Step 37G • Checkout and hosted execution controls • HOLD

Pinned all four checkouts and both approval comparisons to the supplied v7.0.1 commit. Preserved read-only job permissions, disabled credential persistence and all six target mappings. Added an independent default-off job gate and full default-branch ref checks. The final gate is HOSTED_EXECUTION_APPROVED. No repository variables were changed.

All 39 Python tests passed. Both YAML files parsed and all four job guards were checked locally. Privacy checks covered 85 sources and 121 files including regenerated previews. Python and Ruby agreed on the raw SHA-256 values of the three cached files. These results predate the final gate changes. The executable bundle remains unreviewed. Keep hosted execution disabled pending zero-cost and compatibility verification.

### Step 37G continuation • HOLD

All three recorded digests matched Step 37F. Both manual workflows require exact lowercase approval and explicit privacy confirmation, reject tags and check the full branch ref before checkout. Shared repository concurrency cancels superseded runs and the native matrix runs one target at a time. Existing SHA and runner gates remain. No remote changes or hosted runs.

Focused workflow policy test passed using the repository test command. Both YAML files parsed and all four job permission and checkout checks passed. No obsolete gate references remain. Next run the full regression and privacy checks in Step 37G.3. Bundle review, runner eligibility and zero-cost verification remain pending.

### Step 37G requirements 12–15 • HOLD

Replaced hosted fallback installs with target-specific build and audit locks. Native planning admitted zero of six candidate targets. macOS ARM64 lacks an approved hosted audit lock and the other five lack both locks. Five focused tests passed and both workflow YAML files parsed. No installations, hosted runs or remote changes. Full regression and privacy checks remain deferred to Step 37G.3. Keep execution disabled pending user approval, runner compatibility, checkout dist/index.js review and account billing verification.

### Step 37G.3 • Final offline validation • HOLD

Ran the full Python and Ruby suites once. All 42 Python tests and 104 Ruby assertions passed. Both YAML files parsed. The local pre-checkout guard accepted the positive control and rejected 11 missing, empty or invalid approval cases and five invalid branch cases. All six native targets remain blocked. Verified commit identity and matching static file digests do not cover executable JavaScript security or demonstrate hosted Node.js 24 compatibility.

The documentation-only validation scope is the 85-file allowlist, Gitleaks on that source candidate and the generated manual. No package, native build, hosted run or deployment. Keep HOLD pending approval, checkout bundle review, runner and billing verification, lock pairs and the outstanding release gates.

The 85 Git candidates matched the allowlist. All staged copies matched by SHA-256. Gitleaks returned 0 with zero findings on the source set. The privacy scanner passed 85 source files and 97 including the 11 regenerated pages and search index. Internal links passed. Audit caches, environments, private settings and downloaded wheels remained outside the candidate. History was excluded. Next await approval.

## Publication complete • Production installer HOLD

The maintainer confirmed publication of the [source preview](https://github.com/digambargiri27/AI-Dev-Sandbox) at initial commit `4529f5f31cd1da54a4aa5ee6d61fe55ed7345f60` and [live documentation](https://digambargiri27.github.io/AI-Dev-Sandbox/) at initial gh-pages commit `3aee9efb2345502a1c77695d62b0a9da9940d558`. Pages deployment succeeded, HTTPS returned HTTP 200 and all 12 published files matched local SHA-256 checksums. The maintainer reported six passing browser checks and configured the repository About website link.

Prior regression evidence remains 42 Python tests and 104 Ruby assertions passed. The macOS ARM64 executable was built but runtime qualification remains incomplete. Next prepare controlled macOS ARM64 hosted qualification. Manual workflows remain on HOLD.

## Step 54A.13 • Local checkout migration • HOLD

All three release-discovery records matched. The January 1, 2027 snapshot identified the reviewed v7.0.1 commit. Replaced the action in both local workflows with anonymous Git and independent bootstrap revision approval. See decision 017. Offline fixture evidence covers local Git only. Next review the migration and runner requirements before considering a separately authorized pilot. No native target admitted. Hosted qualification and production installer remain on HOLD.

Offline regression passed 48 Python tests and 108 Ruby assertions. Both workflow YAML documents parsed. Synthetic command construction covered Unix and Windows. Only local macOS Git ran against fixture repositories.

## Step 54A.15 • Offline hardening • HOLD

On the feature branch, 51 Python tests and 108 Ruby assertions passed. Both workflow files parsed with four identical bootstrap steps. Synthetic tests exercised persistent local Git settings, portable path rejection, resource checks, sanitized errors and rollback during promotion. All six native targets remain excluded. Next review this revision for commit approval. Hosted admission remains blocked and production installer release remains on HOLD.

## Step 54B • Offline macOS ARM64 audit lock • HOLD

Prepared the 28-entry audit lock from the verified private record. Cached PyPI SHA-256 values, wheel metadata, installed versions and the offline resolution plan agreed. See docs/builds.md for evidence limits. No workflow, planner or existing lock changed. Next obtain independent review and commit authorization. Hosted admission remains blocked and production installer release remains on HOLD.

## Step 54D • Offline pilot engineering • HOLD

Only macOS ARM64 is conditionally eligible when both reviewed labels are offered. No hosted execution authorized. The feature branch adds exact interpreter and inventory gates, strict ad hoc signature checks, archive evidence and sandbox probes. Offline fixtures cannot demonstrate hosted tool availability, native compilation or runtime enforcement. Next review the source and obtain commit authorization. The production installer remains on HOLD.

Offline validation passed 63 Python tests and 108 Ruby assertions. Both YAML workflows parsed with four equivalent checkout steps. The local Clang syntax check could not run with the available SDK and launcher. PowerShell, actual macOS probe compilation, signing and sandbox behavior still require independent verification.

## Step 54D.3 • Independent review remediation

Added image drift diagnostics, tool acceptance checks, the pip 26.2 security floor, separate loopback bind and connect controls and bounded process-group supervision. Passed 18 focused tests, 70 full Python tests and 108 Ruby assertions. Both workflows parsed with four identical checkout steps. The local sandbox denied the group signal with EPERM after a child exited. Signal and loopback fixtures used mocks. Live cleanup, semaphore removal, network denial and the earlier hosted checks remain open. Conditional eligibility is 1/6. Hosted authorization is 0/6. Installer HOLD. Await independent review and source integration approval.

## Step 54E.5 • Workflow shell correction

GitHub rejected runner.os in the checkout shell field. Both workflows now select isolated Python inside Bash. Two focused checks, 71 Python tests and 112 Ruby assertions passed. Four equivalent checkout steps parsed and passed Bash syntax checks. actionlint was unavailable. Review the diff before integration and confirm GitHub acceptance separately. Installer HOLD.
