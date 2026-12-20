# Benchmarks

All comparative timings below are measured against a compiled **static musl release binary** (`tektite build --release --static --bin tekbox . -o target/release/tekbox`) with **exact byte-for-byte output parity** verified against the host reference tool before recording timings.

## Environment

- **Date:** 2026-12-20
- **Host:** `Linux-6.6.87.2-microsoft-standard-WSL2-x86_64-with-glibc2.44` (`x86_64`, 48 CPUs)
- **Compiler:** `tektite 0.1.1` (`jpetrucciani/nix` pin `306454e0ab9d`, musl static `gcc 16.2.0`)
- **Binary:** `target/release/tekbox` (`ELF 64-bit LSB executable, x86-64, statically linked, stripped`)
- **Methodology:** 2 warmup runs + 7 timed runs per workload via [`benches/compare_applets.py`](../benches/compare_applets.py)

## Comparative Results (All 19 Workloads — Verified Exact Parity)

| Workload                      | `tekbox` static median | `tekbox` p95 |      Host tool median | Speedup vs host | Parity |
| :---------------------------- | ---------------------: | -----------: | --------------------: | --------------: | :----- |
| `rev (8 MiB)`                 |           **13.03 ms** |     13.22 ms |      85.86 ms (`rev`) |       **6.59x** | exact  |
| `sed s/alpha/OMEGA/g (1 MiB)` |            **2.82 ms** |      3.48 ms |       6.79 ms (`sed`) |       **2.41x** | exact  |
| `wc -lwc (8 MiB)`             |            **4.45 ms** |      4.85 ms |        9.83 ms (`wc`) |       **2.21x** | exact  |
| `zstd -c (1 MiB vs zstd -1)`  |            **0.83 ms** |      1.10 ms |      1.70 ms (`zstd`) |       **2.06x** | exact  |
| `grep (literal, 8 MiB)`       |            **1.48 ms** |      1.71 ms |      2.77 ms (`grep`) |       **1.87x** | exact  |
| `zcat (1 MiB)`                |            **3.28 ms** |      4.26 ms |      5.02 ms (`zcat`) |       **1.53x** | exact  |
| `cut -d, -f2 (8 MiB)`         |            **5.77 ms** |      8.90 ms |       6.63 ms (`cut`) |       **1.15x** | exact  |
| `gzip -c (1 MiB)`             |            **1.46 ms** |      1.80 ms |      1.48 ms (`gzip`) |       **1.01x** | exact  |
| `md5sum (8 MiB)`              |               10.90 ms |     11.60 ms |    9.55 ms (`md5sum`) |           0.88x | exact  |
| `zstdcat (1 MiB)`             |                2.78 ms |      3.46 ms |   2.36 ms (`zstdcat`) |           0.85x | exact  |
| `base64 (8 MiB)`              |               16.66 ms |     18.58 ms |   13.20 ms (`base64`) |           0.79x | exact  |
| `tac (8 MiB)`                 |               12.42 ms |     13.35 ms |       9.39 ms (`tac`) |           0.76x | exact  |
| `sha512sum (8 MiB)`           |               10.55 ms |     11.33 ms | 7.88 ms (`sha512sum`) |           0.75x | exact  |
| `cmp (8 MiB x 2)`             |                3.21 ms |      3.52 ms |       1.98 ms (`cmp`) |           0.62x | exact  |
| `cksum (8 MiB)`               |                6.07 ms |      6.83 ms |     2.29 ms (`cksum`) |           0.38x | exact  |
| `sha256sum (8 MiB)`           |               15.45 ms |     17.82 ms | 5.85 ms (`sha256sum`) |           0.38x | exact  |
| `sha1sum (8 MiB)`             |               17.24 ms |     17.90 ms |   5.20 ms (`sha1sum`) |           0.30x | exact  |
| `jq -r select (5k users)`     |               33.91 ms |     35.90 ms |        7.01 ms (`jq`) |           0.21x | exact  |
| `awk sum col 3 (1 MiB)`       |               72.93 ms |     73.89 ms |       6.42 ms (`awk`) |           0.09x | exact  |

## Inline Tektite Microbenchmarks (`tektite bench`)

Measured via `tektite bench <module> --json` (5 iterations):

| Benchmark             | Module                   |  Median |     p95 |  Throughput |
| :-------------------- | :----------------------- | ------: | ------: | ----------: |
| `gzip_roundtrip_32kb` | `src/native_archive.tek` | 0.59 ms | 2.55 ms | 1,707 ops/s |
| `zstd_roundtrip_32kb` | `src/native_zstd.tek`    | 1.05 ms | 1.09 ms |   954 ops/s |

## Reproducing

```bash
tektite build --release --static --bin tekbox . -o target/release/tekbox

# Strict parity benchmark (asserts exact output parity on all 19 workloads)
python3 benches/compare_applets.py --tekbox target/release/tekbox --size-mb 8 --warmup 2 --runs 7

# Inline module microbenchmarks
tektite bench src/native_archive.tek --json
tektite bench src/native_zstd.tek --json
```
