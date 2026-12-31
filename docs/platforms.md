# Installation targets

Platform | CLI evidence | Isolation evidence
macOS Apple Silicon | restricted synthetic lifecycle | none
macOS Intel | untested | none
Linux x86_64 and arm64 | untested | experimental bubblewrap probe
Windows 11 x86_64 and ARM64 | validation only, installation blocked | none
WSL2 | untested Linux path | none

## macOS

Use Python 3.14 for source testing and native vendor tools for the machine architecture. Avoid symlinked parents.

## Linux

Use a non-root user with Python 3.14 and a trusted PATH. For the optional namespace experiment install distribution bubblewrap and a POSIX shell on a disposable host with unprivileged namespaces enabled. Do not relax host policy to make the test pass. Confirm native wheel availability on ARM64.

## Windows native

Use PowerShell and Python to run the help and source tests only. Native installation is blocked until ownership, inherited ACLs, executable resolution, process control and firewall rules are implemented and tested on each architecture. No Windows installer is certified.

## WSL2

Install Linux tools inside the distribution and keep both directories on its Linux filesystem. Disable Windows drive mounts and interop in the disposable environment. Validate host networking separately. WSL detection uses kernel release and environment markers and can miss sessions. Treat WSL as connected to its host until proven otherwise.
