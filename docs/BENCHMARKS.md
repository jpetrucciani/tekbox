# Benchmarks

All comparative timings below are measured against a compiled **static musl release binary** (`tektite build --release --static --bin tekbox . -o target/release/tekbox`) with **exact byte-for-byte output parity** verified against the host reference tool before recording timings.

## Environment

- **Date:** 2026-12-21
- **Release:** `tekbox 0.2.0`
- **Host:** `Linux-6.6.87.2-microsoft-standard-WSL2-x86_64-with-glibc2.44` (`x86_64`, 48 CPUs)
- **Compiler:** `tektite 0.1.2` (`jpetrucciani/nix` pin `021a9f4c80a2`, musl static `gcc 16.2.0`)
- **Binary:** `target/release/tekbox` (`5,199,232 bytes`, `ELF 64-bit LSB executable, x86-64, statically linked, stripped`)
- **Methodology:** 2 warmup runs + 7 timed runs per workload via [`benches/compare_applets.py`](../benches/compare_applets.py)

## Comparative Results (All 19 Workloads — Verified Exact Parity)

| Workload                      | `tekbox` static median | `tekbox` p95 |      Host tool median | Speedup vs host | Parity |
| :---------------------------- | ---------------------: | -----------: | --------------------: | --------------: | :----- |
| `rev (8 MiB)`                 |           **12.49 ms** |     13.59 ms |      82.55 ms (`rev`) |       **6.61x** | exact  |
| `sed s/alpha/OMEGA/g (1 MiB)` |            **2.43 ms** |      2.78 ms |       6.20 ms (`sed`) |       **2.55x** | exact  |
| `zstd -c (1 MiB vs zstd -1)`  |            **0.90 ms** |      0.97 ms |      2.09 ms (`zstd`) |       **2.31x** | exact  |
| `wc -lwc (8 MiB)`             |            **4.67 ms** |      5.06 ms |       10.25 ms (`wc`) |       **2.20x** | exact  |
| `grep (literal, 8 MiB)`       |            **1.80 ms** |      2.56 ms |      2.78 ms (`grep`) |       **1.54x** | exact  |
| `zcat (1 MiB)`                |            **3.80 ms** |      7.02 ms |      4.93 ms (`zcat`) |       **1.30x** | exact  |
| `cut -d, -f2 (8 MiB)`         |            **5.94 ms** |      6.14 ms |       6.87 ms (`cut`) |       **1.16x** | exact  |
| `gzip -c (1 MiB)`             |            **1.41 ms** |      1.58 ms |      1.50 ms (`gzip`) |       **1.06x** | exact  |
| `md5sum (8 MiB)`              |               11.14 ms |     12.10 ms |    9.37 ms (`md5sum`) |           0.84x | exact  |
| `sha512sum (8 MiB)`           |               10.32 ms |     10.81 ms | 8.26 ms (`sha512sum`) |           0.80x | exact  |
| `zstdcat (1 MiB)`             |                2.96 ms |      3.26 ms |   2.25 ms (`zstdcat`) |           0.76x | exact  |
| `tac (8 MiB)`                 |               12.82 ms |     15.71 ms |       9.59 ms (`tac`) |           0.75x | exact  |
| `base64 (8 MiB)`              |               16.66 ms |     19.92 ms |   12.17 ms (`base64`) |           0.73x | exact  |
| `cmp (8 MiB x 2)`             |                3.59 ms |      4.24 ms |       2.47 ms (`cmp`) |           0.69x | exact  |
| `sha256sum (8 MiB)`           |               15.47 ms |     16.96 ms | 5.44 ms (`sha256sum`) |           0.35x | exact  |
| `sha1sum (8 MiB)`             |               16.78 ms |     16.93 ms |   5.04 ms (`sha1sum`) |           0.30x | exact  |
| `cksum (8 MiB)`               |                6.26 ms |      7.40 ms |     1.72 ms (`cksum`) |           0.27x | exact  |
| `jq -r select (5k users)`     |               34.45 ms |     38.09 ms |        6.60 ms (`jq`) |           0.19x | exact  |
| `awk sum col 3 (1 MiB)`       |               79.38 ms |     82.50 ms |       6.32 ms (`awk`) |           0.08x | exact  |

## Inline Tektite Microbenchmarks (`tektite bench`)

Measured via `tektite bench <module> --json` (5 iterations):

| Benchmark             | Module                   |  Median |     p95 |  Throughput |
| :-------------------- | :----------------------- | ------: | ------: | ----------: |
| `gzip_roundtrip_32kb` | `src/native_archive.tek` | 0.56 ms | 0.65 ms | 1,787 ops/s |
| `zstd_roundtrip_32kb` | `src/native_zstd.tek`    | 1.06 ms | 1.17 ms |   939 ops/s |

## Reproducing

```bash
tektite build --release --static --bin tekbox . -o target/release/tekbox

# Strict parity benchmark (asserts exact output parity on all 19 workloads)
python3 benches/compare_applets.py --tekbox target/release/tekbox --size-mb 8 --warmup 2 --runs 7

# Inline module microbenchmarks
tektite bench src/native_archive.tek --json
tektite bench src/native_zstd.tek --json
```

## Tektite 0.3 regression report

On 2026-12-25 we compared static x86_64 Linux builds of tekbox 0.2.1
on a Ryzen 9 5900X with musl GCC 16.2.0. The three original revisions
differ only in their Nix pin. Each row is a separate paired experiment.
Times are median milliseconds, baseline → candidate, including startup and
file I/O. The paired runner checks every exit status and every byte of
stdout against GNU coreutils on the same 8,387,302-byte CSV.

| Comparison                                  |     sha512sum |     wc -lwc |       wc -w |       wc -l |
| ------------------------------------------- | ------------: | ----------: | ----------: | ----------: |
| Original T-0432 observation, 0.2.2 → 0.3.0  | 16.97 → 42.23 | 6.11 → 8.29 |           — |           — |
| Same development environment, 0.2.2 → 0.3.0 | 17.14 → 39.53 | 6.43 → 6.81 | 5.79 → 5.67 | 1.72 → 1.73 |
| Same 0.3.0 build with fortification added   | 39.76 → 42.19 | 6.21 → 7.45 | 5.36 → 6.78 | 1.76 → 1.97 |
| Nix packages, 0.2.2 → 0.3.0                 | 41.54 → 42.14 | 8.52 → 9.06 | 7.40 → 7.37 | 2.14 → 2.18 |
| Development 0.3.0, original → fixed         | 40.19 → 15.27 | 6.48 → 6.06 | 5.40 → 4.77 | 1.69 → 1.75 |
| Nix package 0.3.2, original → fixed         | 42.36 → 18.17 | 8.18 → 6.32 | 6.95 → 4.98 | 2.12 → 2.18 |

### What changed

**SHA-512.** The Tektite release C backend changed how it emits the
fully unrolled compression function. With 0.2.2 the 16 word readers
were expanded in the caller, which cached the block pointer and length.
With 0.3.0 and 0.3.2 the generated C retained 16 calls to
`tk_fn_buf_read_u64_be_tek` and all 736 calls to `tk_fn_rotr64` (333
rotation calls remained in 0.2.2). GCC did inline these calls, but produced
much larger code. In the development builds the compression symbol grew
from 0x5002 to 0x15e3c bytes, with 600 → 2,622 frame-relative memory
references in the disassembly. These are static counts across all paths.
Exposing the checked loads directly brought 0.3.2 from 42.35 to 17.83 ms
in a development build, but still took about 38 ms with package hardening.

The fix keeps the checked loads together and processes the first 16 rounds
followed by four iterations of the same 16-round expansion and compression.
After 16 rounds the state variables and schedule indices are back in
the same order. This bounds code growth and uses the existing constant
table instead of embedding a second copy. All 80 rounds still run.

**Word counting.** The original comparison ran the second build in a
pure Nix shell. In this worker the inherited shell and the pure shell
pass different hardening flags to the musl compiler wrapper. With identical
flags the large `wc` difference disappeared. The generated four-byte scan
in both versions calls `tk_buf_read_u32_le`, which validates a buffer handle
and uses `memcpy` for each four bytes. The fortified musl headers add
source/destination overlap checks. Disassembly shows those comparisons
and branches in the inner loop. Enabling just fortification on 0.3.0
reproduced most of the gap, especially for `-w`. The original run did
not record the full compiler command, so its precise flag mix is uncertain.

The new read-only helper lets Tektite cache the input and whitespace
table pointers and lengths. Four checked byte reads avoid the copy
and preserve the same byte classification and word state through the
tail. The line-only path is unchanged. No package flags were changed.

### Reproduction for the Tektite C backend

Run from the fixed checkout on x86_64 Linux. Each comparison uses two
warmup pairs followed by 14 timed pairs, reversing order on each pair.
The original observation is historical. The other rows use
[`paired_applets.py`](../benches/paired_applets.py), which imports the
corpus generator and timer from `compare_applets.py`.

```bash
mkdir -p tmp
work=$(mktemp -d "$PWD/tmp/paired.XXXXXX")
for rev in dd6e8b3 03c5273 b05d005 HEAD; do
  mkdir "$work/$rev"
  git archive "$rev" | tar -x -C "$work/$rev"
  pkg=$(nix-build "$work/$rev/default.nix" -A pkg --no-out-link)
  ln -s "$pkg/bin/tekbox" "$work/$rev/tekbox"
done
python3 -B benches/paired_applets.py "$work"/{dd6e8b3,03c5273}/tekbox
python3 -B benches/paired_applets.py "$work"/{b05d005,HEAD}/tekbox
```

For the development comparison use the same musl GCC wrapper for both
compilers. The following commands reproduce the worker's flag difference
in separate diagnostic builds. Keep the package hardening defaults for
distribution.

```bash
for rev in dd6e8b3 03c5273; do
  compiler=$(nix-shell "$work/$rev/default.nix" -A shell --pure --run 'command -v tektite')
  (cd "$work/$rev" && NIX_HARDENING_ENABLE_x86_64_unknown_linux_musl='' \
    "$compiler" build --release --static -o direct)
done
(cd "$work/03c5273" && NIX_HARDENING_ENABLE_x86_64_unknown_linux_musl='fortify fortify3' \
  "$compiler" build --release --static -o fortified)
(cd "$work/HEAD" && NIX_HARDENING_ENABLE_x86_64_unknown_linux_musl='' \
  "$compiler" build --release --static -o direct)
python3 -B benches/paired_applets.py "$work"/{dd6e8b3,03c5273}/direct
python3 -B benches/paired_applets.py "$work"/03c5273/{direct,fortified}
python3 -B benches/paired_applets.py "$work"/{03c5273,HEAD}/direct
```

To inspect the stripped builds, copy `direct.rel.c` during compilation,
then compile that copy with the same wrapper and flags
(`-O3 -funroll-loops -ffunction-sections -fdata-sections -fno-ipa-cp -c`).
Use `x86_64-unknown-linux-musl-nm -S` and
`x86_64-unknown-linux-musl-objdump -dr` on the object. Inspect
`tk_fn_sha512_compress_block.isra.0` and the word scan in `tk_fn_tek_wc`.
On the revised 0.3.0 development build the compression symbol measured
0x278b bytes with 351 frame-relative references.
