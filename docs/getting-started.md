# Getting Started

Install `tekbox`, run applets in subcommand or BusyBox symlink mode, generate shell completions and manpages, or drop the static binary into a `FROM scratch` container.

## Install

### Prebuilt Static Binaries

Prebuilt static binaries are published for `x86_64-linux`, `aarch64-linux`, and `aarch64-darwin` via `static.g7c.us` and [GitHub Releases](https://github.com/jpetrucciani/tekbox/releases) (with `SHA256SUMS.txt`, tarballs, shell completions, and manpage):

```bash
# Replace x86_64-linux with aarch64-linux or aarch64-darwin
VER="$(curl -fsSL https://static.g7c.us/tekbox/latest)"
curl -fsSL "https://static.g7c.us/tekbox/${VER}/bin/x86_64-linux/tekbox" -o tekbox
chmod +x tekbox
```

### Reproducible Nix Build (`pkgs.buildTektite`)

```bash
git clone https://github.com/jpetrucciani/tekbox.git
cd tekbox
nix-build -A pkg
./result/bin/tekbox --version
```

### Local Build Inside the Pinned Devshell

The repository ships a `nixup`-managed `default.nix` and `.envrc` pinning the Tektite compiler and static musl toolchain:

```bash
direnv allow
# Linux (static musl ELF); on macOS omit `--static`
tektite build --release --static --bin tekbox . -o target/release/tekbox
```

---

## Usage

### Subcommand Mode

Invoke any of the 130 applets directly as a subcommand:

```bash
tekbox ls -la
tekbox wc -l src/main.tek
tekbox sha256sum tektite.toml
printf '{"name":"tekbox"}\n' | tekbox jq -r '.name'
tekbox sh
```

### BusyBox Symlink Mode

`tekbox` dispatches on `argv[0]` when invoked through a symlink. Install symlinks for every applet into any directory:

```bash
tekbox --install ~/.local/bin
```

### Help, Completions, Manpage & MCP Server

```bash
tekbox -V                               # or: --version
tekbox -l                               # or: --list
tekbox help tar
tekbox tar --help
tekbox --completions bash > tekbox.bash # also: zsh, fish, nushell, powershell
tekbox --completions zsh > _tekbox
tekbox --completions fish > tekbox.fish
tekbox --manpage > tekbox.1
tekbox --mcp-serve                      # JSON-RPC 2.0 MCP tool server on stdio
```

---

## Container Drop-In (`FROM scratch`)

On Linux (`x86_64` and `aarch64`), `tekbox` links statically against musl with zero dynamic dependencies (`ldd` reports a static binary). Copy it directly into a `FROM scratch` or distroless image:

```dockerfile
FROM scratch
COPY tekbox /tekbox
ENTRYPOINT ["/tekbox", "sh"]
```

Inside `/tekbox sh`, all 130 built-in applets are available automatically even with `PATH=""` and no `/bin` symlinks installed. See [Injectable POSIX Shell](/shell) for details.

---

## Next Steps

- [All 130 Applets](/applets) — complete applet reference, flags, and caveats
- [Injectable POSIX Shell](/shell) — readline shortcuts, Tab completion, `PATH=""` fallback, and POSIX scripting
- [Development & Verification](/development) — running formatters, lint, tests, benchmarks, and TLA+ checks
- [Benchmarks](/BENCHMARKS) — exact-parity timings across 19 workloads and inline microbenchmarks
- [Formal Verification (TLA+)](/VERIFICATION) — `everystate` state-machine proofs and mutation-kill checks
