# Distribution terms

AI-Dev-Sandbox contributors license the original project code and documentation under MIT. Retain LICENSE, including its copyright notice, permission grant and warranty disclaimer, with copies or substantial portions. Keep this notice with the preview. The source preview contains project sources, scripts, templates, records and documentation. It does not distribute the build wheels, interpreter, audit tools, vendor executables or models. Listing a dependency or running a build tool does not by itself redistribute that tool.

## macOS ARM64 build wheels

The following terms come from the locked wheel files. Paths below are relative to each wheel's top-level .dist-info directory unless otherwise indicated. These summaries guide release review. Supply the applicable original license texts with any future distribution of covered components.

- **altgraph 0.17.5** declares MIT. Its LICENSE grants broad use, modification and redistribution rights with a warranty disclaimer. This copy omits the usual MIT notice-retention condition. Preserve the actual copyright, grant and disclaimer verbatim rather than substituting a generic template.
- **macholib 1.16.4** uses MIT (LICENSE). Include the copyright and permission notices in copies or substantial portions and retain the disclaimer.
- **packaging 26.4** permits Apache-2.0 OR BSD-2-Clause (licenses/LICENSE, LICENSE.APACHE and LICENSE.BSD). Either license may be used for redistribution. The contribution provision covers both. Under BSD retain the copyright, conditions and disclaimer in source and reproduce them in binary documentation or accompanying materials.
- **pip 26.3.1** uses MIT (licenses/LICENSE.txt, with AUTHORS.txt). Preserve the copyright, permission and disclaimer text and review the separate vendor terms below.
- **PyInstaller 6.17.0** uses GPL-2.0-or-later with the bootloader exception in licenses/COPYING.txt. The exception permits embedding the compiled bootloader and related files, including the loader, and distributing the combined executable without GPL restrictions arising from those files. GPL obligations still apply in other respects, including modifications and separate distribution. PyInstaller/hooks/rthooks uses Apache-2.0. PyInstaller/isolated and its corresponding isolation test also have an MIT option.
- **pyinstaller-hooks-contrib 2026.11** has a file-specific split in licenses/LICENSE. Standard hooks and all other non-runtime files use GPL-2.0-or-later. Runtime hooks under _pyinstaller_hooks_contrib/rthooks use Apache-2.0. The licenses are assigned by file type. There is no package-wide choice between them. Do not extend the PyInstaller bootloader exception to community hooks.
- **setuptools 84.2.1** uses MIT (licenses/LICENSE). Retain the copyright, permission and disclaimer text. Additional vendor licenses and configuration notices apply.

## Embedded components of build tools

If redistributing pip, retain its vendor notices, including Apache-2.0 for CacheControl, distro, msgpack and requests, MPL-2.0 for certifi's certificate data, BSD-3-Clause for idna, BSD-2-Clause for Pygments, ISC-style terms for resolvelib, and distlib's Python license history and agreements. Vendored packaging carries the same dual-license choice. Preserve the MIT-family texts for pkg_resources, platformdirs, pyproject_hooks, rich, tomli, tomli_w, truststore and urllib3. See the wheel's licenses/src/pip/_vendor tree.

If redistributing setuptools, review its _vendor tree, including LGPLv3 for autocommand, Apache-2.0 for importlib_metadata, the packaging dual license and the remaining MIT-family notices. The files setuptools/config/NOTICE and setuptools/config/_validate_pyproject/NOTICE also identify MPL-2.0 schemas and validation code and BSD-3-Clause exception code. Preserve relevant notices and check file-level terms before shipping any subset.

## Future standalone releases

1. Inventory the actual output per OS and architecture. Identify bootloader and loader files, each embedded runtime hook, Python interpreter and standard library, native libraries, data and vendored modules. Reconcile the runtime SBOM against the archive. Build-tool installation alone cannot establish inclusion.
2. Bundle the applicable licenses and attribution with each deliverable. For Apache-2.0 files supply the license, preserve applicable attribution and source notices, mark modified files prominently and reproduce relevant upstream NOTICE content where supplied. Respect patent and trademark provisions. For BSD-3-Clause also observe the non-endorsement clause.
3. If distributing GPL-covered tools or standard hooks, preserve notices, supply the applicable GPL text, identify changes and meet corresponding-source requirements for covered binaries. Review modified bootloader code separately. For MPL-covered files provide covered source and access instructions. For LGPL-covered components meet applicable source, modification and relinking requirements. Resolve any uncertain coverage before release.
4. Include the applicable Python license agreements, third-party notices and required change summaries. Review each separately distributed CLI, service and model for its own use and redistribution terms. Product names identify integrations. No affiliation or endorsement is implied. Hosted services may require separate accounts and payments.

The release remains on HOLD pending artifact-specific review. See docs/references.md for evidence scope.
