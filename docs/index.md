---
layout: home

hero:
  name: tekbox
  text: 130-applet static Unix toolkit
  tagline: Single ~5.0 MiB static musl binary and injectable POSIX shell written in Tektite (.tek) — drop straight into FROM scratch containers with zero dynamic dependencies.
  image:
    src: /tekbox.svg
    alt: tekbox
  actions:
    - theme: brand
      text: Get Started
      link: /getting-started
    - theme: alt
      text: All 130 Applets
      link: /applets
    - theme: alt
      text: POSIX Shell
      link: /shell
    - theme: alt
      text: Benchmarks
      link: /BENCHMARKS
    - theme: alt
      text: View on GitHub
      link: https://github.com/jpetrucciani/tekbox

features:
  - icon: 📦
    title: Single ~5.0 MiB Static Binary
    details: Zero dynamic dependencies on Linux (x86_64 & aarch64 musl) plus native aarch64-darwin. Drop straight into FROM scratch or distroless containers as a complete diagnostic and rescue toolkit.
    link: /getting-started
    linkText: Install & build
  - icon: 🛡️
    title: 110/130 Pure/Hybrid .tek & SysRaw Boundary
    details: Crypto, text streams, jq, sed, awk, gzip/zstd/tar, dig/serve/nc, fd, and ncdu run in pure Tektite. Only 20 kernel/TTY/TLS applets sit behind the compile-time SysRaw capability boundary.
    link: /applets
    linkText: Browse all 130 applets
  - icon: 🐚
    title: Injectable POSIX sh with Readline
    details: Interactive raw-termios editing, Ctrl-R incremental reverse search, context-aware Tab completion, persistent $HISTFILE, and automatic built-in applet fallback even with PATH="".
    link: /shell
    linkText: Explore the shell
  - icon: 🔗
    title: Subcommand & BusyBox Symlink Modes
    details: Run applets via tekbox <applet> or install BusyBox-style argv[0] symlinks with tekbox --install. Ships with 130/130 per-applet --help, shell completions, a roff manpage, and an MCP stdio server.
    link: /getting-started#usage
    linkText: Usage & completions
  - icon: ⚡
    title: Exact-Parity Comparative Benchmarks
    details: Verified byte-for-byte parity across 19 workloads against GNU host tools, with wins up to 6.61x on rev, 2.55x on sed, 2.31x on zstd, 2.20x on wc, and 1.54x on grep.
    link: /BENCHMARKS
    linkText: View benchmark report
  - icon: 🧪
    title: Exhaustive TLA+ Formal Verification
    details: High-risk stateful protocols (tar confinement, HTTP/1.1 serve confinement, and safe codec replacement) are exhaustively model-checked with everystate and backed by mutation-kill checks.
    link: /VERIFICATION
    linkText: Verification ledger
---

### Quick Start

```bash
VER="$(curl -fsSL https://static.g7c.us/tekbox/latest)"
curl -fsSL "https://static.g7c.us/tekbox/${VER}/bin/x86_64-linux/tekbox" -o tekbox && chmod +x tekbox
./tekbox --list && ./tekbox sh
```

See [Getting Started](/getting-started) for `aarch64-linux` / `aarch64-darwin` downloads, Nix builds, BusyBox `--install` symlinks, and `FROM scratch` containers.
