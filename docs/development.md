# Development & Verification

This guide covers building, formatting, linting, testing, benchmarking, and formally verifying `tekbox` from a source checkout.

## Pinned Nix Devshell

Enter the pinned toolchain environment (`tektite`, static musl `gcc` on Linux, `everystate`, `jfmt`, `python3`, `nodejs_22`, `pnpm`) with either `direnv` or `nix-shell`:

```bash
direnv allow
# or without direnv:
nix-shell default.nix --pure
```

## Full Validation Suite

```bash
# 1. Check Tektite formatting, typecheck, lint (0 warnings/errors), doc formatting, and tests
for f in src/*.tek tests/*.tek; do tektite fmt --check "$f"; done
tektite check .
tektite lint --json .
jfmt --ci
tektite test .

# 2. Build release binary (omit `--static` on macOS, or run `nix-build -A pkg`)
tektite build --release --static --bin tekbox . -o target/release/tekbox

# 3. End-to-end binary smoke tests (130 applets, symlinks, confinement, pre-release checks)
python3 tests/smoke_binary.py target/release/tekbox

# 4. Comparative exact-parity benchmarks against host tools
python3 benches/compare_applets.py --tekbox target/release/tekbox --size-mb 8 --warmup 2 --runs 7

# 5. Exhaustive TLA+ model checking + mutation-kill checks
./scripts/verify-tla.sh
```

## Documentation Site (VitePress)

```bash
pnpm --dir docs install --frozen-lockfile
pnpm --dir docs run dev     # local preview
pnpm --dir docs run build   # production build into docs/.vitepress/dist
```

## Related Pages

- [Getting Started](/getting-started) — end-user installation and usage
- [Benchmarks](/BENCHMARKS) — recorded timings and inline `tektite bench` commands
- [Formal Verification (TLA+)](/VERIFICATION) — `everystate` specs and code-to-model mappings
