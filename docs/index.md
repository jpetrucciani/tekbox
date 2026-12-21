---
layout: home

hero:
  name: tekbox
  text: 130-applet static Unix toolkit
  tagline: Single ~5.1 MiB static musl binary and injectable POSIX shell written in Tektite (.tek) — drop straight into FROM scratch containers with zero dynamic dependencies.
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
    title: Single ~5.1 MiB Static Binary
    details: Zero dynamic dependencies on Linux (x86_64 & aarch64 musl) plus native aarch64-darwin. Drop straight into FROM scratch or distroless containers as a complete diagnostic and rescue toolkit.
    link: /getting-started
    linkText: Install & build
  - icon: 🛡️
    title: 111/130 Pure .tek & SysRaw Boundary
    details: Crypto, text streams, jq, sed, awk, gzip/zstd/tar, dig/serve/nc, fd, and ncdu run in pure Tektite. Only 19 kernel/TTY/TLS applets sit behind the compile-time SysRaw capability boundary.
    link: /applets
    linkText: Browse all 130 applets
  - icon: 🐚
    title: Injectable POSIX sh with Readline
    details: Interactive raw-termios editing, Ctrl-R incremental reverse search, context-aware Tab completion, persistent $HISTFILE, and automatic built-in applet fallback even with PATH="".
    link: /shell
    linkText: Explore the shell
  - icon: 🔗
    title: Subcommand & BusyBox Symlink Modes
    details: Run applets via tekbox <applet> or install BusyBox-style argv[0] symlinks with tekbox --install. Ships with per-applet --help, bash/zsh/fish flag completions, and a roff manpage.
    link: /getting-started#usage
    linkText: Usage & completions
  - icon: ⚡
    title: Exact-Parity Comparative Benchmarks
    details: Verified byte-for-byte parity across 19 workloads against GNU host tools, with wins up to 6.59x on rev, 2.41x on sed, 2.21x on wc, 2.06x on zstd, and 1.87x on grep.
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
# Prebuilt static binary (replace x86_64-linux with aarch64-linux or aarch64-darwin)
VER="$(curl -fsSL https://static.g7c.us/tekbox/latest)"
curl -fsSL "https://static.g7c.us/tekbox/${VER}/bin/x86_64-linux/tekbox" -o tekbox && chmod +x tekbox

# Subcommand mode
./tekbox --list
./tekbox sha256sum tektite.toml
./tekbox sh

# BusyBox symlink mode (dispatches on argv[0])
./tekbox --install ~/.local/bin
```

### Container Rescue (`FROM scratch`)

```bash
# Drop the static binary into a minimal container image and launch an interactive shell
# All 130 applets resolve automatically even when PATH=""
/tekbox sh
```

[Read the Getting Started guide →](/getting-started)
