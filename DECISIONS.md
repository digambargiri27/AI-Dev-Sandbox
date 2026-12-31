# Decisions

## 001 • Runtime

Use Ruby and its standard library for the offline prototype. Ruby runs here without downloading a compiler. Go offers simpler static cross-compilation and Rust strong type safety, but neither toolchain is available for local verification. Python packaging also needs a working interpreter and platform builds. Ship a single Ruby script assembled from reviewed modules. Require a maintained Ruby with OpenSSL and JSON. Native packaging remains a release gate. Legacy interpreter tests provide limited evidence only.

## 002 • Ownership

Manage a private directory separately from the project. Keep immutable configuration generations and switch one pointer. Never update global agent preferences. Treat installed binaries, interpreters and the local administrator as trusted.

## 003 • Documentation

Use an offline static generator with a small Markdown subset and local search. Material and Docusaurus offer richer extensions but introduce package downloads. Use preformatted diagrams that work without JavaScript.

## 004 • Python migration

Python 3.14 and its standard library are primary for the installer. Preserve Ruby 0.1.0 as the reference until behavioral equivalence is demonstrated. The Python default state directory is ~/.ai-dev-sandbox-python to avoid implicitly upgrading prototype data. Explicit paths retain the generation format. Use fresh synthetic state for evaluation. Reject duplicate JSON keys and unrecognized WSL variants. Standard mode requires ordinary Unix ownership checks. Windows lacks verified ACL protection and remains blocked. Strict remains unavailable everywhere.

## 005 • Standalone packaging

Build a console executable with PyInstaller on each native OS and architecture. Include the project templates. Test Linux artifacts independently in WSL2. Keep the build dependency separate from the runtime and operator-managed gateway. CI native builds require manual dispatch. No signing or release is authorized.

## 006 • Project-local build cache

Use PyInstaller's supported PYINSTALLER_CONFIG_DIR in the build subprocess. Accept project-local overrides and keep temporary files under the ignored .build-cache directory. Keep native builds inside the secure sandbox.

## 007 • macOS tool discovery and qualification

Prepend /Library/Developer/CommandLineTools/usr/bin to PATH for the packaging process only when the system shim cannot locate the installed tools. Preserve sandbox policy and require successful standalone smoke tests before native qualification.

## 008 • Hosted runtime qualification during HOLD

Supersede the local runtime proposal in section 12 of PROJECT_STATUS.md. Preserve the reviewed artifact and the existing Codex boundary. Future builds and standalone trials run on independently verified disposable hosted targets after privacy approval and separate transfer authorization. Gate manual workflows on the reviewed revision, checkout provenance and a fixed allowlist of hosted labels. Use read-only checkout without persisted credentials. Disable uploads, publication and automatic triggers. Split build and launch with --build-only while preserving the default build interface.

## 009 • Separate enforcement evidence

Use synthetic fixtures and explicit arguments for every smoke launch. Require Unix wrappers on hosted native runs. Report Windows as functional rejection only. Keep Linux namespace probes separate from functional results. Agent containment, direct network controls, clean-host operation and full runtime inventory require independent evidence. Treat source changes as a new build candidate.

## 010 • Hash-locked pip bootstrap

Keep the verified pip 26.3.1 wheel digest in requirements-pip.lock, separate from the platform inventory and partially hashed build dependency set. Create fresh CI environments without seeded pip. Require a hash-checked wheel and exact version checks before building or auditing. Apply the current seven-version inventory only to macOS ARM64. Exclude audit environments, caches and downloaded wheels from the publication candidate.

## 011 • Complete macOS ARM64 wheel lock

Supersede the version-only inventory in decision 010 for macOS ARM64. Use the seven hash-pinned requirements directly with binary-only pip hash checking in fresh build environments. Recheck even the bootstrap wheel and fail on missing or mismatched hashes. Preserve the standalone pip lock. Other targets retain their separate build path pending platform-specific lock verification. Treat archive hashes, installed versions, publisher provenance and reproducible build evidence as separate checks.

## 012 • Step 36 dependency evidence and redistribution

Track archive integrity, authenticated publisher identity, upstream release references and time-limited advisory results independently. Accept the reported PEP 740 checks for the two named wheel subjects only. Keep the five tag-only records open for provenance review. Retain sanitized summaries in docs/references.md and keep raw audit material private.

Apply license terms to the files actually distributed. Review PyInstaller's bootloader exception separately from its runtime hooks and the community hooks' file-specific licenses. Require a runtime inventory, applicable notices and source compliance review for each standalone target before approval.

## 013 • Hosted execution gate and checkout pin

Use the operator-verified checkout v7.0.1 commit for all four jobs. Keep credential persistence off. Require the independent HOSTED_EXECUTION_APPROVED switch on every job in addition to existing review gates. Require exact lowercase true, manual privacy confirmation and a case-sensitive default branch ref check before checkout. Both workflows share one cancellation group and serialize the native matrix. Keep the switch unset during HOLD. Separate authorization and verified zero cost are prerequisites for activation. The switch cannot enforce a spending limit.

## 014 • Hosted native lock admission

Require independently reviewed build and audit lock digests for the same target before native scheduling. Revalidate both on the matching host before installation. Keep all six targets and skip ineligible ones. Reject changed approved records and require wheel-only hash enforcement without fallback. Local audit evidence confers no hosted approval. Public standard runner eligibility alone cannot guarantee zero account spending.

## 015 • Scope of local workflow validation

Use parsed YAML checks, synthetic pre-checkout guard cases and lock admission tests as offline regression evidence. Keep commit identity, matching static file digests, executable JavaScript review and hosted compatibility as separate gates. Limit documentation-only validation to the allowlisted source and rebuilt site, leaving executable and package outputs untouched.

## 016 • Publication and installer qualification

Track source and documentation publication separately from production installer approval. The maintainer confirmed account-level $0 budgets with usage blocking for Actions, Codespaces, Packages, AI Credit SKUs and Git LFS. Actions are restricted, external contributors require approval and default workflow token permissions are read-only. Keep manual qualification on HOLD pending target-specific checks and explicit approval.
