# Native builds

Release is on HOLD. The Python source preview uses only the standard library. No native installer has passed release qualification. Keep the Ruby reference executable and its state separate.

## Build in a clean checkout

Use a dedicated Python 3.14 virtual environment. The build manifest pins PyInstaller 6.17.0 to bundle the interpreter, application and six project templates into one console executable. Review dependencies before installing. For macOS ARM64 only, requirements-macos-arm64.lock pins all seven build wheels by version and SHA-256. The pip entry matches the standalone requirements-pip.lock bootstrap record. The other five target locks remain unverified. Never substitute this lock on another target.

For a new macOS ARM64 build environment, use an approved Python 3.14 host with a reviewed pip supporting --python. Use a fresh destination and an independently reviewed offline wheelhouse. Do not overwrite existing environments or native outputs. The following example assumes WHEELHOUSE is set to that directory.

```
python3.14 -I -m venv --without-pip .venv
python3.14 -I -m pip --isolated --disable-pip-version-check --python .venv install --no-index --find-links "$WHEELHOUSE" --no-deps --only-binary=:all: --require-hashes -r requirements-pip.lock
./.venv/bin/python3 -I scripts/check_build.py --pip-only
./.venv/bin/python3 -I -m pip --isolated install --no-index --find-links "$WHEELHOUSE" --force-reinstall --only-binary=:all: --require-hashes -r requirements-macos-arm64.lock
./.venv/bin/python3 -I -m pip --isolated check
./.venv/bin/python3 -I scripts/check_build.py
./.venv/bin/python3 scripts/freeze.py --build-only
```

On Windows substitute .venv\Scripts\python.exe for the interpreter. Build on each native OS and architecture. Each output under build/native targets one of macOS, Linux or Windows on x64 or arm64. Test the corresponding Linux artifact separately inside WSL2. Native Windows installation remains blocked. The Windows preview targets help, version and rejection tests only.

## Qualification

After packaging the default build script reports size and SHA-256, checks native Mach-O, ELF or PE architecture and runs scripts/smoke.py against a temporary copy with a minimal environment. The source smoke command is ./.venv/bin/python3 scripts/smoke.py. A clean host trial remains required. In an isolated clean machine without Python, verify launch, template creation, failure handling, temporary extraction permissions and cleanup. Check the Linux libc baseline, macOS signing and notarization, Windows signing, security controls and each platform's rollback behavior. Vendor tools and model weights remain separate. No binary is approved for public use.

## Build cache and macOS prerequisites

Run from the project root. The build uses .build-cache/pyinstaller by default and .build-cache/tmp for temporary files. PYINSTALLER_CONFIG_DIR can select a relative or absolute cache inside this checkout. Avoid symlinks and junctions. Keep local logs and caches out of commits.

The macOS build needs Apple developer tools providing lipo. If xcode-select reports missing tools, stop packaging until the toolchain is available in the secure environment.


The example separates packaging from launch. Omit --build-only only in an approved test environment. Preserve the existing verified macOS artifact. Hosted qualification uses scripts/evidence.py for inventory and scripts/smoke.py with --hosted for the restricted phases. See docs/hosted-qualification.md for verification prerequisites and limitations. Do not widen local permissions to handle semaphore initialization.


## Dependency audit record

The independent audit identified PYSEC-2026-3721 in pip 26.1.2. The owner replaced pip with 26.3.1 from a SHA-256-verified offline wheel. Both the project and separate security audit environment subsequently reported no known vulnerabilities. This evidence covers those environments at audit time. Recheck advisory data for future builds. The wheel hash applies to the downloaded archive. Installed metadata checks establish versions only. Keep audit tools, caches, wheels and environment paths out of publication.


## macOS ARM64 wheel integrity

Use a fresh environment and a wheelhouse containing all seven approved wheels. The full lock is a requirements file. Force reinstallation in this fresh environment so pip checks the archive even for the already bootstrapped pip dependency. Stop on a missing wheel, hash error or unexpected dependency. Do not retry without hash checking. The metadata checker compares the installed names and versions with the lock.

The independent audit verified all seven wheel digests against PyPI metadata. Local SHA-256 checks matched the cached archives to that record. This does not establish publisher provenance or compare previously installed files with wheel contents. Manual PEP 740 publisher verification passed for pip and packaging. Five wheels have release references only. See docs/references.md and NOTICE.md. Clean-environment qualification remains pending.

## macOS ARM64 audit environment • Step 54B

`requirements-audit-macos-arm64.lock` pins the separate pip-audit 2.10.1 tool environment. Its SHA-256 is `00446c273a442c8b8824e9c49765f575925aaddb3dd8212a852ba71fec001edf`. The 28 records include the same pip 26.3.1 wheel as the bootstrap and build locks. Keep the seven build dependencies separate. Publish only the requirements file.

On standard CPython 3.14.6 for macOS ARM64, the active dependency graph has 29 edges including CacheControl's filecache extra. The Python version excludes the conditional typing-extensions dependency. Twenty-five wheels are platform independent. The other three require cp314-cp314 with macOS 11 ARM64 (msgpack and tomli) or macOS 10.15 universal2 (charset-normalizer). All eight extension modules contain ARM64 code. Do not reuse this lock for a free-threaded interpreter or another platform.

The offline pip dry run used an empty resolution state, no index, the verified wheel directory, required hashes and binary-only selection. It matched all 28 files. No installation was performed. The existing audit environment matched by distribution name and version only. Cached PyPI responses dated 2026-12-31 listed no vulnerabilities for these pins. Refresh advisory evidence separately before reliance. Only pip and packaging have prior maintainer-reported publisher verification in this set. All wheels declare licenses. packageurl-python declares MIT without a separate license file identified. Review notices before any wheel redistribution. The installer does not require these audit tools at runtime.
