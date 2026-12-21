<div align="center">
  <img src="./docs/public/tekbox.svg" width="128" alt="tekbox logo" />
  <h1>tekbox</h1>
  <p><strong>130-applet static Unix toolkit &amp; injectable POSIX shell written in Tektite (<code>.tek</code>).</strong></p>
  <p>
    <a href="https://tekbox.gemologic.dev">Docs</a> ·
    <a href="./DOCS.md">Applet Reference</a> ·
    <a href="./docs/BENCHMARKS.md">Benchmarks</a> ·
    <a href="./docs/VERIFICATION.md">Formal Verification</a> ·
    <a href="./CHANGELOG.md">Changelog</a>
  </p>
</div>

- **Single ~5.1 MiB static binary:** Zero dynamic dependencies on Linux (`x86_64` & `aarch64` musl) plus native `aarch64-darwin` — drop straight into `FROM scratch` or distroless containers.
- **111/130 pure `.tek` applets:** Crypto, text streams, `jq`, `sed`, `awk`, `gzip`/`zstd`/`tar`, `dig`/`serve`/`nc`, `fd`, and `ncdu` run in pure Tektite; only 19 kernel/TTY/TLS applets (plus `sys_kill` in `kill`/`pkill`) sit behind the `SysRaw` capability boundary.
- **Injectable POSIX `sh`:** Built-in interactive readline (`Ctrl-R`, Tab completion, `$HISTFILE`) and automatic built-in applet fallback even with `PATH=""`.
- **Tested & formally verified:** Layered unit/E2E tests, byte-parity comparative benchmarks, and exhaustively model-checked TLA+ specs (`everystate`).

## Install & Build

```bash
# Prebuilt static binary (replace x86_64-linux with aarch64-linux or aarch64-darwin)
VER="$(curl -fsSL https://static.g7c.us/tekbox/latest)"
curl -fsSL "https://static.g7c.us/tekbox/${VER}/bin/x86_64-linux/tekbox" -o tekbox && chmod +x tekbox
# Releases & checksums: https://github.com/jpetrucciani/tekbox/releases

# Reproducible Nix sandbox build (pkgs.buildTektite)
nix-build -A pkg

# Local static musl build inside the pinned devshell (`direnv allow`)
tektite build --release --static --bin tekbox . -o target/release/tekbox
```

## Usage

```bash
# Subcommand mode
tekbox ls -la
tekbox wc -l src/main.tek
tekbox sha256sum tektite.toml
tekbox sh                             # interactive POSIX shell + 130 built-in applets

# BusyBox symlink mode (dispatches on argv[0])
tekbox --install ~/.local/bin

# Help, completions & manpage
tekbox --list
tekbox help tar
tekbox --completions zsh > _tekbox    # also: bash, fish
tekbox --manpage > tekbox.1
```

## Test, Benchmark & Verify

```bash
# Run inside the pinned Nix devshell (`direnv allow` or `nix-shell default.nix --pure`)
tektite check . && tektite lint . && tektite test . && jfmt --ci
tektite build --release --static --bin tekbox . -o target/release/tekbox
python3 tests/smoke_binary.py target/release/tekbox
python3 benches/compare_applets.py --tekbox target/release/tekbox --size-mb 8
./scripts/verify-tla.sh
```
