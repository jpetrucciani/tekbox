# `tekbox` Documentation Index

`tekbox` compiles into a single **stripped static musl ELF** (`x86_64-linux` / `aarch64-linux`) with **zero dynamic dependencies** (plus native `aarch64-darwin`) — drop it into any Linux host, distroless image, or `FROM scratch` container and launch `/tekbox sh` for an interactive POSIX shell and 130-applet diagnostic & rescue toolkit.

For installation and quick-start commands, see [README.md](./README.md#install--build) or [docs/getting-started.md](./docs/getting-started.md).

## Canonical Documentation Map

- **[docs/applets.md](./docs/applets.md)** — Complete 130-applet reference matrix (tier, platform, supported flags, and caveats).
- **[docs/shell.md](./docs/shell.md)** — Injectable POSIX shell (`tekbox sh`), readline keybindings, `PATH=""` fallback, and `TEKBOX_STANDALONE=1`.
- **[docs/getting-started.md](./docs/getting-started.md)** — Installation, subcommand & BusyBox symlink usage, completions, manpage, and `FROM scratch` containers.
- **[docs/development.md](./docs/development.md)** — Contributor workflow: Nix devshell, formatting, lint, tests, static builds, and TLA+ verification.
- **[docs/BENCHMARKS.md](./docs/BENCHMARKS.md)** — Reproducible exact-parity comparative timings (`benches/compare_applets.py`) and `tektite bench` microbenchmarks.
- **[docs/VERIFICATION.md](./docs/VERIFICATION.md)** — Exhaustively model-checked TLA+ specs (`TarExtraction`, `ServeConfinement`, `CodecSafeReplace`) and mutation-kill checks (`./scripts/verify-tla.sh`).

## Architecture & `SysRaw` Capability Boundary

Every applet falls into one of three implementation tiers, with the `SysRaw` capability boundary enforced at compile time (`capabilities = ["sys_raw"]` + `trusted { ... }` in `src/main.tek`):

| Tier            | Count | Description                                                                                                                                                                                                                                                                   |
| :-------------- | ----: | :---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **Pure `.tek`** |   100 | Implemented directly in pure Tektite (`.tek`) compiled through the zero-lock `Buf`/`Arr`/`std::net` C11-IR backend. Two signal applets (`kill`, `pkill`) parse in `.tek` and invoke `SysRaw` only for `sys_kill`.                                                             |
| **Hybrid**      |    10 | Pure `.tek` fast path for standard usage, falling back to `SysRaw` for extended flags, live TTY loops, kernel writes, or non-`/proc` macOS queries (`tail`, `sort`, `grep`, `ls`, `find`, `mount`, `route`, `top`, `hostname`, `nproc`).                                      |
| **`SysRaw`**    |    20 | Irreducible OS/kernel/TTY/TLS/process-orchestration applets behind `needs { SysRaw }` (`sh`, `ip`, `ping`, `traceroute`, `curl`, `df`, `chown`, `umount`, `chroot`, `dmesg`, `uname`, `xargs`, `parallel`, `timeout`, `watch`, `chronic`, `ifne`, `pee`, `mispipe`, `nohup`). |

Calling privileged `sys_*`/`proc_*`/`swiss_*` intrinsics without `capabilities = ["sys_raw"]` + `trusted { ... }` is a compile-time error (`E0602`/`E0601`).

## Top-Level CLI Options

- `tekbox -V` / `tekbox --version` / `tekbox <applet> --version` — prints `tekbox <ver>` or `<applet> (tekbox <ver>)` (leading flag only; skips `echo`, `yes`, `printf`, `sh`, `test`, `[`, `expr`).
- `tekbox -l` / `tekbox --list` — prints all 130 available applets.
- `tekbox --install <dir>` — creates BusyBox-style `argv[0]` symlinks for all 130 applets in `<dir>`.
- `tekbox help <applet>` / `tekbox <applet> --help` — `Usage / Options` page for all 130 applets (`echo`, `yes`, `sh`, `test`, `[` pass `--help` through; `-h` also opens help except for `ls`, `du`, `df`, `tree`, `free`, `grep`, `echo`, `yes`, `printf`, `chown`, `sh`, `test`, `[`, `expr`).
- `tekbox --completions bash|zsh|fish|nushell|powershell` — generates shell completions (`bash`/`zsh`/`fish` include per-applet flags; `nushell`/`powershell` cover top-level subcommands and flags).
- `tekbox --manpage` — prints a roff `TEKBOX(1)` manpage.
- `tekbox --mcp-serve` — runs as a JSON-RPC 2.0 MCP tool server on stdio.
