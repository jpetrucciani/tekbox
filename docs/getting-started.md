# Getting Started

This guide covers installing `tekbox`, using subcommand and BusyBox symlink modes, generating shell completions and manpages, and building or verifying from source.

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

### Local Static Musl Build

The repository ships a `nixup`-managed `default.nix` and `.envrc` pinning the Tektite compiler and static musl toolchain:

```bash
direnv allow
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
tekbox jq -r '.name' data.json
tekbox sh
```

### BusyBox Symlink Mode

`tekbox` dispatches on `argv[0]` when invoked through a symlink. Install symlinks for every applet into any directory:

```bash
tekbox --install ~/.local/bin
```

### Help, Completions & Manpage

```bash
tekbox --version
tekbox --list
tekbox help tar
tekbox tar --help
tekbox --completions bash > tekbox.bash
tekbox --completions zsh > _tekbox
tekbox --completions fish > tekbox.fish
tekbox --manpage > tekbox.1
```

---

## Container Drop-In (`FROM scratch`)

On Linux (`x86_64` and `aarch64`), `tekbox` links statically against musl with zero dynamic dependencies (`ldd` reports a static binary). You can copy it directly into a `FROM scratch` or distroless image:

```dockerfile
FROM scratch
COPY tekbox /tekbox
ENTRYPOINT ["/tekbox", "sh"]
```

Inside `/tekbox sh`, all 130 built-in applets are available automatically even with `PATH=""` and no `/bin` symlinks installed. See [Injectable POSIX Shell](/shell) for details.

---

## Test, Benchmark & Verify

Run the full validation suite inside the pinned Nix devshell (`direnv allow` or `nix-shell default.nix --pure`):

```bash
# Static checks, formatting, lint, and Tektite unit/integration tests
tektite check . && tektite lint . && tektite test . && jfmt --ci

# Build static musl release binary and run E2E binary smoke tests
tektite build --release --static --bin tekbox . -o target/release/tekbox
python3 tests/smoke_binary.py target/release/tekbox

# Comparative exact-parity benchmarks against host tools
python3 benches/compare_applets.py --tekbox target/release/tekbox --size-mb 8

# Exhaustive TLA+ model checking + mutation-kill verification
./scripts/verify-tla.sh
```

---

## Next Steps

- [All 130 Applets](/applets) — complete applet reference and `SysRaw` capability boundary
- [Injectable POSIX Shell](/shell) — readline shortcuts, Tab completion, `PATH=""` fallback, and POSIX scripting
- [Benchmarks](/BENCHMARKS) — exact-parity timings across 19 workloads and inline microbenchmarks
- [Formal Verification (TLA+)](/VERIFICATION) — `everystate` state-machine proofs and mutation-kill checks
