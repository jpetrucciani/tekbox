# Changelog

All notable changes to `tekbox` are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

## [0.2.3] - 2027-01-01

### Changed

- **Reduced work in `cut` and `zcat`** (`src/native_text.tek`, `src/native_archive.tek`). `cut` now searches for field delimiters only within the current line, and `zcat` expands DEFLATE matches in chunks (#10).
- **Optimized `zstd` compression** (`src/native_zstd.tek`). Match scans now reuse the input buffer lookup (#16).
- **Expanded paired benchmarks** (`benches/paired_applets.py`, `docs/BENCHMARKS.md`). Added cases for startup time, `cut`, `base64`, `gzip`, `zcat`, and `zstd` and documented how compiler changes affected performance (#10, #12, #16).
- **Updated the pinned Tektite toolchain to 0.4.10** (`default.nix`) for Nix builds and the development shell.

## [0.2.2] - 2026-12-26

### Changed

- **Updated the pinned Tektite toolchain through 0.3.2** (`default.nix`). The explicit imports in `src/native_net.tek` and `src/native_proc.tek` keep downstream Nix builds free of import patches.
- **Investigated `sha512sum` and `wc` performance on Tektite 0.3.0** (`src/native_more.tek`, `src/native_text.tek`, `docs/BENCHMARKS.md`). Limited SHA-512 loop unrolling, streamlined byte reads in `wc`, and added paired benchmarks (#6).

### Fixed

- **Restored Tektite 0.4.0 compatibility** (`src/native_text.tek`). Removed four writes to the undeclared `from_start` variable in `tek_head` without changing how `head` or `tail` handles byte counts.
- **Corrected `wc` newline counts** (`src/native_text.tek`, `tests/smoke_binary.py`). A vertical tab immediately after a newline no longer counts as another newline (#7).

## [0.2.1] - 2026-12-24

### Added

- **Explicit module imports** (`src/native_lang.tek`, `src/native_net.tek`, `src/native_proc.tek`) declare direct dependencies required by Tektite 0.2.1.

### Changed

- **Upgraded the pinned Tektite toolchain to 0.2.1** (`default.nix`) for Nix builds and the development shell.

### Fixed

- **Tektite compatibility and lint issues across 13 `.tek` files** (`src/*.tek`). Applets now free local vectors and maps on scope exit. The fixes also clarify bitwise precedence, remove unused codec helpers, and simplify bindings, branches, and string construction.

## [0.2.0] - 2026-12-21

### Added

- **Pure-`.tek` ERE/BRE regex engine in `grep`** (`src/native_more.tek`): supports `^`, `$`, `.`, `*`, `+`, `?`, `[...]`, `(...)`, `|`, `\d`, `\w`, `\s`, combined flags (e.g., `-Ei`), and multiple `-e` patterns while retaining the fast literal path for `-F` and non-regex queries.
- **Complete 130/130 per-applet help pages** (`src/main.tek`): added `applet_help()` covering `zstd`, `unzstd`, `zstdcat`, and updated usage text for `tar`, `grep`, `diff`, `du`, `touch`, `ln`, `ps`, `split`, and `expr`.
- **Full 130-applet reference matrix & documentation site polish** (`docs/applets.md`, `docs/development.md`, `DOCS.md`): per-applet tier, platform, supported flags, and caveats table verified 130/130 against `tekbox --list`.
- **Expanded pre-release E2E & unit tests** (`tests/smoke_binary.py`, `src/main.tek`, `src/native_zstd.tek`, `src/native_net.tek`): dynamic `tektite.toml` version checks, 130/130 `tekbox help` validation, and end-to-end assertions for all fixed applets.

### Fixed

- **`uname`, `hostname`, and `nproc` cross-platform accuracy** (`src/main.tek`): `uname` now calls POSIX `uname(2)` via `SysRaw` instead of hardcoding `x86_64`/`GNU/Linux`, and `hostname`/`nproc` fall back to `SysRaw` on macOS when `/proc` is absent.
- **`zstd` / `unzstd` `-o` / `--output FILE`** (`src/native_zstd.tek`): writes compressed and decompressed output to the specified path while preserving `CodecSafeReplace` safe-replace semantics.
- **`ln` hard links & multi-source targets** (`src/native_sys.tek`): uses real `fs_link` instead of `fs_copy` when `-s` is omitted, and supports multiple sources into a target directory plus `--`.
- **`touch` timestamps & options** (`src/native_sys.tek`): updates real timestamps via `fs_utimes`, supports `-c`/`--no-create`, `-r`/`--reference`, `-d`/`--date @EPOCH`, `--`, and non-zero exit codes on errors.
- **`tail` follow routing & `-c +N`** (`src/main.tek`, `src/native_text.tek`): expands and routes combined follow flags (`-fn 20`, `-F`) to `tail_ext`, and adds `-c +N` offset support in static `.tek` mode.
- **`du` recursive directory listing** (`src/native_sys.tek`): emits bottom-up subdirectory totals by default, summarizes with `-s`, and supports `-d`/`--max-depth` and `-a`.
- **`md5sum`, `sha1sum`, and `b3sum` `--status` silence** (`src/native_crypto.tek`): separates `--quiet` from `--status` so `--status` suppresses all mismatch output.
- **`diff` LCS multi-hunk unified diff** (`src/native_more.tek`): computes real LCS hunks, honors `-U N` / `--unified=N` custom context, and exits `2` on missing files.
- **`tar` GNU LongName/LongLink, `-tvf`, and member filters** (`src/native_archive.tek`): writes GNU LongName (`L`) and LongLink (`K`) for >100-byte paths/symlinks, reads LongLink (`K`), prints verbose mode/size/name on `-tvf`, and honors positional member filters on `-x`/`-t`.
- **`ps` and `top` `/proc` parsing** (`src/native_proc.tek`): parses `comm` containing `)` via the last `)`, reads page-size-independent `VmRSS:` from `/proc/<pid>/status`, and adds `ps -o`/`--format` and `--sort`.
- **`cmp`, `split`, `printf`, `dd`, `dig`, and `serve` polish**: POSIX octal byte output in `cmp -l`, `-a`/`--suffix-length` and auto-widening suffixes in `split`, unsigned 64-bit `printf %u`, accurate partial record counts in `dd`, `SOA` and multi-chunk `TXT` decoding in `dig`, and sorted, URL-encoded auto-index links in `serve`.
- **Dead code & `SysRaw` surface cleanup**: removed shadowed dispatch branches and unused wrapper functions across `src/main.tek` and `src/*_applets.tek`, reducing `W006` `SysRaw` audit notes from 23 to 14.

## [0.1.0] - 2026-12-20

### Added

- **130-Applet Multi-Call Static Toolkit** (`src/main.tek`, `src/*.tek`):
  - Multi-call dispatch supporting direct subcommands (`tekbox <applet> ...`), BusyBox symlink invocation (`tekbox --install <dir>`), per-applet help (`tekbox help <applet>` / `<applet> --help`), shell completions (`--completions bash|zsh|fish`), and roff manpage generation (`--manpage`).
  - 111 applets implemented in pure Tektite (`.tek`) across crypto/encoding (`md5sum`, `sha1sum`, `sha256sum`, `sha512sum`, `b3sum`, `cksum`, `base64`, `base32`, `base58`), text/interpreters (`grep`, `sed`, `awk`, `jq`, `diff`, `wc`, `cut`, `tr`, `rev`, `tac`, `isutf8`, `strings`, `cmp`, `od`, `dd`, `jwt`, and more), compression/archives (`gzip`/`gunzip`/`zcat`, `zstd`/`unzstd`/`zstdcat`, hardened POSIX `tar`), networking (`dig`, hardened static HTTP/1.1 `serve`, `nc`), and filesystem/exploration (`fd`, `ncdu`, `/proc` tools, atomic `mktemp`).
  - Minimal capability-gated `SysRaw` boundary (`capabilities = ["sys_raw"]`) isolating the 19 OS/kernel/TTY/TLS applets (`sh`, `ip`, `ping`, `traceroute`, `curl`, `df`, `chown`, `umount`, `chroot`, `dmesg`, `xargs`, `parallel`, `timeout`, `watch`, `chronic`, `ifne`, `pee`, `mispipe`, `nohup`).
- **Nix Packaging & CI/Release Automation** (`default.nix`, `.github/workflows/ci.yml`, `.github/workflows/release.yml`):
  - Reproducible static musl Linux and native Apple Silicon macOS builds via `pkgs.buildTektite` (`nix-build -A pkg`).
  - CI running pinned Nix devshell checks (`fmt`, `check`, `lint`, `jfmt`, `test`) and `buildTektite` + E2E smoke builds on Linux/macOS, TLA+ formal verification, and `CHANGELOG.md` sync checks.
  - Automated `tektite.toml` version-bump GitHub Releases (`SHA256SUMS.txt`, tarballs with completions & manpage, standalone binaries) plus Cloudflare R2 `static.g7c.us/tekbox` mirror publishing.
- **Layered Tests, Comparative Benchmarks & TLA+ Formal Verification** (`tests/`, `benches/`, `tla/`, `scripts/verify-tla.sh`, `docs/BENCHMARKS.md`, `docs/VERIFICATION.md`):
  - Expanded Tektite integration and unit tests covering dispatch, crypto/encoding, text streams, compression/tar confinement, and HTTP/1.1 serving.
  - Reproducible comparative benchmark harness (`benches/compare_applets.py`) validating exact byte-for-byte output parity against GNU host tools.
  - Exhaustively model-checked TLA+ specifications (`TarExtraction`, `ServeConfinement`, `CodecSafeReplace`) with mutation-kill `.cfg` checks via `everystate`.
