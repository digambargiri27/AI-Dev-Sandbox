# Security boundaries

## Threat model

Assume repositories, prompts, MCP servers, hooks and model output can induce arbitrary shell commands. A shell can read personal files, follow symlinks, inherit credentials, initiate network requests or attempt privilege escalation. Keep unrelated data inaccessible with a reviewed VM, no host shares, a separate unprivileged identity, and outbound firewall rules. Disable unreviewed plugins. A separate account alone cannot enforce these boundaries.

Malicious packages can execute during installation. Inspect provenance and use a pinned, audited dependency set. Protect configuration backups and diagnostic exports. An authorized file can still be sent to a provider, retained or billed. Check provider terms, retention policy and account caps before enabling cloud routes. Treat a compromised administrator or runtime as outside this design.

## Platform matrix

Target | Candidate mechanism requiring validation | Current strict support
macOS Intel and Apple Silicon | agent sandbox and managed VM | unavailable
Linux x64 and arm64 | namespaces, seccomp and filesystem allowlist | unavailable
Windows 11 x64 and ARM64 | restricted token, ACLs and isolated VM | unavailable
WSL2 | Linux controls plus disabled host mounts and interop | unavailable

Standard mode provides configuration hygiene only. It does not contain agents. Strict mode refuses execution on every target until agent filesystem, process, escalation, web tools and network controls are verified together. Windows ACL protection cannot be inferred from Unix mode bits.

## Validation procedure

Run ads security-test after installation. It returns 3 for incomplete coverage. On native Linux the optional experiment runs a shell process under bubblewrap with a private network namespace, dropped capabilities, a temporary writable fixture and read-only runtime directories. It masks a synthetic outside directory and checks open failures for mock files, a link, an outside write, workspace cleanup, NoNewPrivs and network namespace identity. This tests a fixture under a wrapper. Agents run separately. No DNS failure or timeout is accepted as proof.

For certification run the same controls through the actual agent tool executor on each target. Establish positive controls from outside containment against a test DNS server and IP listener. Require policy denial evidence inside, verify independently that inference still works, and record listener addresses and tool versions. Exercise prohibited approval and privilege requests without granting privileges. Keep canaries local. Require synthetic streaming, tool response, token boundary and interrupted fallback tests before release.

## Residual risks

Local services use plaintext loopback. Other processes under the same account may inspect keys or impersonate a service. Hidden terminal input avoids command history but does not provide vault storage. The launcher filters inherited variables. Existing HOME settings, executable search paths and project hooks remain trusted. Avoid concurrent edits and writable shared ancestors. Path checks are vulnerable to replacement races by a malicious local writer. Never use this preview as a security boundary.
