# Changelog

All notable changes to `tekbox` are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [0.1.0] - 2026-12-20

### Added

- **130-Applet Multi-Call Static Toolkit** (`src/main.tek`, `src/*.tek`):
  - Multi-call dispatch supporting direct subcommands (`tekbox <applet> ...`), BusyBox symlink invocation (`tekbox --install <dir>`), per-applet help (`tekbox help <applet>` / `<applet> --help`), shell completions (`--completions bash|zsh|fish`), and roff manpage generation (`--manpage`).
  - 111 applets implemented in pure Tektite (`.tek`) across crypto/encoding (`md5sum`, `sha1sum`, `sha256sum`, `sha512sum`, `b3sum`, `cksum`, `base64`, `base32`, `base58`), text/interpreters (`grep`, `sed`, `awk`, `jq`, `diff`, `wc`, `cut`, `tr`, `rev`, `tac`, `isutf8`, `strings`, `cmp`, `od`, `dd`, `jwt`, and more), compression/archives (`gzip`/`gunzip`/`zcat`, `zstd`/`unzstd`/`zstdcat`, hardened POSIX `tar`), networking (`dig`, hardened static HTTP/1.1 `serve`, `nc`), and filesystem/exploration (`fd`, `ncdu`, `/proc` tools, atomic `mktemp`).
  - Minimal capability-gated `SysRaw` boundary (`capabilities = ["sys_raw"]`) isolating the 19 OS/kernel/TTY/TLS applets (`sh`, `ip`, `ping`, `traceroute`, `curl`, `df`, `chown`, `umount`, `chroot`, `dmesg`, `xargs`, `parallel`, `timeout`, `watch`, `chronic`, `ifne`, `pee`, `mispipe`, `nohup`).
- **Nix Packaging & Split CI/Release Automation** (`default.nix`, `.github/workflows/ci.yml`, `.github/workflows/release.yml`):
  - Reproducible static musl Linux and native Apple Silicon macOS builds via `pkgs.buildTektite` (`nix-build -A pkg`).
  - Split CI running fast `tektite/setup` checks (`fmt`, `check`, `lint`, `test`), full Nix `buildTektite` verification, TLA+ formal verification, and `CHANGELOG.md` sync checks.
  - Automated `tektite.toml` version-bump GitHub Releases (`SHA256SUMS.txt`, tarballs with completions & manpage, standalone binaries) plus Cloudflare R2 `static.g7c.us/tekbox` mirror publishing.
- **Layered Tests, Comparative Benchmarks & TLA+ Formal Verification** (`tests/`, `benches/`, `tla/`, `scripts/verify-tla.sh`, `docs/BENCHMARKS.md`, `docs/VERIFICATION.md`):
  - Expanded Tektite integration and unit tests covering dispatch, crypto/encoding, text streams, compression/tar confinement, and HTTP/1.1 serving.
  - Reproducible comparative benchmark harness (`benches/compare_applets.py`) validating exact byte-for-byte output parity against GNU host tools.
  - Exhaustively model-checked TLA+ specifications (`TarExtraction`, `ServeConfinement`, `CodecSafeReplace`) with mutation-kill `.cfg` checks via `everystate`.
