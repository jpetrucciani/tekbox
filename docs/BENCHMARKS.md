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
