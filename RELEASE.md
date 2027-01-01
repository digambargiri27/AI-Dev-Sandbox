# Production installer release • HOLD

The source preview and documentation are public. See PROJECT_STATUS.md for initial commits and maintainer evidence. Do not present the script as a self-contained native installer or use it for sensitive work.

## Local review

- [x] Distribution tree separated from surrounding files.
- [x] Ruby executable generated, configuration and lifecycle exercised with synthetic tools.
- [x] Static manual generated and internal links checked.
- [x] Workflow YAML syntax parsed locally.
- [x] Source and unpacked preview privacy checks executed. See PROJECT_STATUS.md for scope.

## Blocking evidence

- [ ] Review every reachable Git object and author identity in a full clone. Run an independent secret scanner. Heuristics miss encoded secrets and arbitrary identifiers.
- [ ] Resolve upstream references, licenses, version compatibility, hashes, advisories and action tags. Review the native Git bootstrap and test CI under separate approval. Automatic production installer publication remains disabled.
- [ ] Produce signed native packages with runtime SBOMs for each supported architecture. Build inventory excludes full native runtime coverage. CI uploads are disabled.
- [ ] Test fresh install, partial installation, isolated dependency bootstrap, agent installation, repair, update and removal on actual machines. No automatic vendor CLI downloads, OS account management or service restarts are provided.
- [ ] Verify live sign-in, protected key storage, loopback listeners, authentication rejection, actual models, tool calls, streaming, token limits, context and outage behavior. Review cloud terms and costs. No paid inference tests by default.
- [ ] Certify strict containment with real agents, network controls and privilege tests. Validate macOS Intel/ARM, Linux x64/ARM, Windows x64/ARM and WSL separately. Native Windows installation remains unsupported.
- [x] Maintainer reported six passing browser checks on the live site.
- [ ] Verify external URLs and release links separately.

## Initial publication procedure (historical)

1. Copy only the distribution source tree to a clean location. Exclude site/, dist/ and all ignored files. Initialize a fresh repository there. Check author metadata and every staged file.
2. Run the README checks. Generate the unpacked preview once with ruby scripts/package.rb and rerun ruby scripts/scan.rb. Verify SHA256SUMS from inside dist with a trusted checksum utility. Do not reuse a preexisting dist directory.
3. Review git history after committing locally. Resolve the gates above. Create a repository only after explicit approval. Enable private vulnerability reporting and review branch protections.
4. The manual Pages workflow is preview-only. Any future deployment requires separate approval, a reviewed workflow and protected environment.
5. Review artifacts and approval records before creating any public release. No workflow pushes commits or creates releases.

## Python migration • HOLD

- [x] Local Python source regression suite and generated documentation checks.
- [ ] Complete Ruby parity review and real platform security adapters. Native Windows installation remains blocked.
- [ ] Review the PyInstaller pin, transitive locks, licenses, hashes and advisories. Build and test each native executable without system Python, including Linux artifacts inside WSL2.
- [ ] Apply every existing release gate to the Python sources, runtime, templates and outputs. No production installer release approved.

## macOS ARM64 build attempt • HOLD

- [x] PyInstaller 6.17.0 loaded. pip check passed. Installed versions recorded in requirements-macos-arm64.lock.
- [x] Source CLI synthetic smoke and 23 Python regression tests passed.
- [ ] Complete the one-file build. First attempt stopped at PyInstaller user cache access before producing a binary.
- [ ] Verify actual Mach-O architecture, byte count, SHA-256, isolated executable lifecycle and no-Python host launch. Retain release evidence separately from local build logs.

## macOS ARM64 cache follow-up • HOLD

- [x] Project-local cache accepted by PyInstaller. All 27 source tests passed.
- [ ] Apple developer tools must provide lipo inside the secure sandbox. The build stopped before executable creation. All artifact and standalone gates remain open.

## macOS ARM64 artifact • HOLD

- [x] build/native/ai-dev-sandbox-macos-arm64 is Mach-O 64-bit arm64, 9,904,288 bytes. SHA-256 `bde64d5040da13de5ca62656a82fce3199962a8aba2ea2110ecdb142e2aae4e2`.
- [x] Four open-only denials and 27 source regressions passed.
- [ ] Standalone --help exited 1 at semctl (EPERM). Remaining native smoke cases pending.

## Hosted qualification preparation • HOLD

- [x] Owner verified prior macOS ARM64 integrity and strict signature. Preserve it as historical evidence. Current source changes require new hosted artifacts.
- [x] Manual workflows prepared without deployment, upload or release permissions. Local allowlist and preview scans passed with history excluded.
- [ ] Complete docs/privacy-audit.md including independent scanning and identity review before transferring source.
- [ ] Verify checkout provenance, current six-label availability, native wheels, audit tooling, lock hashes and runner images. No hosted execution approved or performed.
- [ ] Collect matching architecture, exact size, checksum, inventory, advisory and standalone evidence per target. Verify Unix restrictions separately. Windows lacks enforced confinement and installation support. No strict isolation certification.

## Dependency remediation • HOLD

- [x] Independent audit reported PYSEC-2026-3721 in pip 26.1.2. Owner remediated offline with the verified pip 26.3.1 wheel. Both project and security audit environments reported no known vulnerabilities on re-audit.
- [x] Local project metadata matches all seven recorded versions. Dependency consistency and source privacy checks passed. The existing native artifact was unchanged.
- [ ] Validate hosted bootstrap, remaining dependency hashes and per-target audit results. Independent privacy review, native qualification and other release gates remain open.

## macOS ARM64 dependency lock • HOLD

- [x] Seven wheel SHA-256 values verified against PyPI metadata by the independent audit. Cached archives matched the verified record locally. The same pip pin remains in the bootstrap lock.
- [x] Installed version inventory matched 7/7. Offline pip dry runs rejected missing and incorrect hashes. No installed package contents were compared to wheels.
- [ ] Verify publisher provenance independently, qualify a fresh build and test native execution on the approved runner. Complete other platform locks, audit-tool verification and remaining publication gates.

## Step 36 • Dependency provenance and licenses • HOLD

- [x] Matched local wheel archives to all three lock sets (7/7, 28/28, 30/30). Manual audits reported no known vulnerabilities in all three environments.
- [x] Manual PEP 740 verification passed for pip 26.3.1 and packaging 26.4. The five release references in docs/references.md provide no cryptographic wheel-to-source binding.
- [x] Inspected license texts for all seven macOS ARM64 build wheels. NOTICE.md distinguishes source preview terms from potential standalone obligations.
- [ ] Resolve publisher evidence or obtain a documented risk decision for the remaining five wheels. Verify the final runtime SBOM, include applicable license and notice texts and satisfy source obligations before distributing any executable.
- [ ] Complete clean hosted builds, target-specific dependency and CI review, native qualification, security controls and full history and identity checks. Existing publication and deployment restrictions remain in force.

## Step 37G • Hosted workflow hardening • HOLD

- [x] Updated all four checkout references and both SHA gates to the operator-verified v7.0.1 commit. Checked manifest inputs, package metadata and README offline. Each job requires the independent hosted execution switch.
- [x] All three cached SHA-256 digests match the independent Step 37F records. Both manual workflows require privacy confirmation and share cancellation controls. Native matrix parallelism is one.
- [ ] Review the executable action bundle. Confirm runner versions, Git history support, zero-cost eligibility and separate hosting authorization before enabling any jobs. Leave HOSTED_EXECUTION_APPROVED unset. No hosted qualification approved.

## Step 37G • Native build and audit gates • HOLD

- [x] Removed unpinned dependency installation paths. Only macOS ARM64 has a registered build and audit lock pair. Five targets remain excluded.
- [ ] Keep hosted execution disabled pending explicit user approval, runner compatibility validation, action security review and target-specific zero-cost eligibility. Public standard runner eligibility alone is insufficient. Step 54A subsequently reviewed and retired the action on this branch.

## Step 37G final validation • HOLD

- [x] Both workflow policies parsed locally. Approval, branch, concurrency, immutable pin, missing lock and publication controls passed offline regression checks.
- [x] Verified upstream checkout commit identity and matched all three static evidence digests. The executable JavaScript was outside that verification.
- [ ] Validate runner compatibility including native Git, TLS and isolated Python, confirm runner eligibility and obtain explicit approval before hosted execution. Step 54D subsequently registered the macOS ARM64 pair. History and identity checks remain separate.
- [x] Source allowlist matched 85 Git candidates. Gitleaks reported zero findings on those files. Privacy checks passed on 97 files including the documentation preview. This excludes history, native binaries and release packages.

## Step 54A.13 • Hosted admission blocked

- [x] Verified the candidate snapshot and replaced the four checkout uses locally. Historical action checks above apply only to the old implementation.
- [ ] Review both inline bootstraps and the exact revision independently. Keep all approval variables unset during HOLD. Confirm trusted tool paths, anonymous HTTPS, full history and cleanup on each eligible image under separate authorization. Retain the six native lock gates and recheck spending protection.

## Step 54A.15 • Offline hardening

- [x] Local fixtures exercised persistent Git policy, portable names, resource rejection, safe diagnostics and promotion rollback.
- [ ] Independently review the hardened revision and confirm runner tool provenance, resource headroom, cleanup and Git configuration precedence before any separately authorized pilot. Hosted admission stays blocked.

## Step 54B • Offline audit lock • HOLD

- [x] Matched 28 macOS ARM64 audit pins against cached PyPI digests, downloaded wheels and installed versions. The offline resolver accepted the candidate and rejected altered hashes and incompatible targets.
- [ ] Refresh advisories and verify the actual runner, toolchain and clean installation under separate authorization. Step 54D registered the digest for conditional planning only.

## Step 54D • Offline engineering • HOLD

- [x] Registered only macOS ARM64 for conditional planning. Preserve independent workflow authorization and five native exclusions.
- [ ] Independently review source and the final integrated commit. Confirm current image availability, budget enforcement and host toolchain before approval.
- [ ] Under separate authorization verify native signature, inventory, sandbox and semaphore controls, synthetic lifecycle and cleanup. Offline fixtures cannot certify the hosted profile. Retain all installer release gates.

## Next milestone • Independent review

Account-level blocking budgets and Actions restrictions are recorded in decision 016. Conditional eligibility is 1/6 and hosted authorization is 0/6. Qualify anonymous Git checkout and confirm runner compatibility and zero-cost eligibility. Keep manual execution on HOLD until explicitly approved. All outstanding installer gates remain open.
