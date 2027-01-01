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

For Linux regression measurements, build the baseline and candidate the same
way. Prefer `nix-build --no-out-link -A pkg` in each checkout and pass each
result's `bin/tekbox` to the same benchmark command. For direct builds, run
the following build command in a fresh `nix-shell default.nix -A shell --pure`
in each checkout. Run the Python comparison on the same host with the same
reference tools.

Both shell entry points now enable musl hardening. Older revisions could
disable it in plain `nix-shell`, making a hardened candidate appear 15–30%
slower on `wc -l`, `base64` and `zstd -c`. When changing pins, compare the
wrapper flags in both build shells before attributing a difference to Tektite.
On x86_64 Linux, run

```bash
NIX_DEBUG=1 "$TEKTITE_CC_X86_64_UNKNOWN_LINUX_MUSL" -O2 -c -x c /dev/null -o /dev/null
```

### Direct build and benchmarks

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
pure Nix shell. At the time, the inherited shell and the pure shell
passed different hardening flags to the musl compiler wrapper. With identical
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

## Tektite 0.4.0 regression investigation (T-0574)

These x86_64 Linux measurements use the same source at `639f892` for
both compilers, then the revised applets on 0.4.0. All builds used
static musl and GCC 16.2. The development builds used the same shell
and wrapper. The Nix package comparison keeps package hardening enabled.

Median wall times in ms on a Ryzen 9 5950X. The first three rows use
`compare_applets.py` with two warmups and seven runs. All 19 workloads
passed host parity on each build. The remaining rows use 14 timed
pairs after two warmup pairs, alternating order and checking exact host
stdout and successful exit on every invocation.

| Build or paired comparison              |     sha512sum | cut -d, -f2 |        zcat |
| --------------------------------------- | ------------: | ----------: | ----------: |
| 0.3.2                                   |         15.14 |        5.67 |        4.08 |
| 0.4.0                                   |         16.85 |        7.04 |        5.00 |
| 0.4.0 revised                           |         16.75 |        6.21 |        2.71 |
| Paired 0.3.2 → 0.4.0                    | 15.37 → 16.73 | 5.66 → 6.96 | 4.11 → 5.01 |
| Paired 0.4.0 original → revised         | 16.72 → 16.71 | 6.93 → 6.19 | 5.05 → 2.89 |
| Paired 0.4.0 revised → original         | 16.59 → 16.62 | 6.18 → 6.96 | 2.93 → 4.96 |
| Paired 0.4.0 package original → revised | 18.80 → 19.16 | 6.85 → 6.27 | 4.89 → 2.90 |

The paired development runs recover about half the cut loss and more
than the zcat loss. SHA-512 regressed about 9% here, less than the
original 15.20 → 18.69 ms observation. Neither build shows a reliable
SHA-512 improvement from the applet changes.

### What changed

**cut.** The 0.3.2 C backend called `tk_buf_find_byte`, which scans
16 bytes at a time with SSE2 on this target. In 0.4.0 the three searches
in `tek_cut` became direct `memchr` calls on cached pointers. The new
`buf_find_byte_range` helper uses the vector scan and limits both field
searches to the current line. This also avoids repeatedly searching the
rest of the file on input with few delimiters. The newline search and
field selection logic are unchanged.

**zcat.** In the overlapping DEFLATE match loop, 0.4.0 emits a cached
byte read and refreshes input and output buffer metadata after every
push. Previously it emitted a get and a push. The revised decoder copies
up to the available prefix from the match start, doubling the available
length after each full copy. Each source range ends at or before the
current output end, even for distance one. Non-overlapping matches still
take one copy. The distance and output limit checks still precede the
copy and gzip CRC and size checks are unchanged.

### Compiler controls

With `TEKTITE_NO_SHARD=1`, 0.4.0 took 16.91, 6.98 and 5.02 ms for
sha512sum, cut and zcat respectively. Splitting the C compilation into
separate files was insufficient to explain the regression. In a local
diagnostic build, replacing the generated bodies of `tk_fn_tek_cut`,
`tk_fn_deflate_decompress_into` and `tk_fn_sha512_compress_block` in
that single file with their 0.3.2 equivalents moved paired cut from
7.07 to 5.90 ms and zcat from 4.96 to 4.32 ms. SHA-512 stayed at
16.90 to 16.91 ms.

**SHA-512.** The generated compression bodies differ only in 32 load
bounds checks. Substituting the 0.4.0 body into the 0.3.2 C file with
both linked against the 0.4.0 runtime gave 15.20 → 15.28 ms. The
strongest effect came from code placement. Relinking the same 0.4.0
shard objects with the 0x2232-byte compression function at offsets
0, 16, 32 and 48 modulo 64 gave paired candidate medians of 16.58,
16.36, 15.29 and 16.22 ms. Reversing the comparison gave 15.30 ms
at offset 32 versus 16.68 at 0. The original 0.4.0 build had offset 0.
Layout alone accounts for a gap comparable to the one reproduced here.
The best placement may vary with CPU, compiler and hardening, so the
SHA-512 source and build flags are unchanged.

To repeat the layout control, log the final musl CC link arguments
during the 0.4.0 build via a wrapper around
`TEKTITE_CC_X86_64_UNKNOWN_LINUX_MUSL`. Replay them against the same
cached objects, changing the output path, omitting `-Wl,--strip-all`
for symbol inspection and adding `-Wl,-T,place.ld`. Use this GNU ld
fragment with the first offset set to 0, 16, 32 or 48. The fixed section
size keeps the subsequent text at the same address. Check each address
with `x86_64-unknown-linux-musl-nm -S` and time with the paired harness.

```ld
SECTIONS {
  .test : ALIGN(64) {
    . += 0;
    *(.text.tk_fn_sha512_compress_block)
    . = 0x2300;
  }
} INSERT BEFORE .text;
```

### Reproduction

Use the historical pin to locate 0.3.2, then invoke both compilers in
the current development shell. Run with the host tools listed above on PATH.

```bash
mkdir -p tmp
work=$(mktemp -d "$PWD/tmp/regression.XXXXXX")
mkdir "$work/base" "$work/old-pin"
git archive 639f892 | tar -x -C "$work/base"
git archive b318ad3 | tar -x -C "$work/old-pin"
old=$(nix-shell "$work/old-pin/default.nix" -A shell --pure --run 'command -v tektite')
"$old" --version
tektite --version
(cd "$work/base" && "$old" build --release --static -o "$work/old")
(cd "$work/base" && tektite build --release --static -o "$work/new")
tektite build --release --static -o "$work/fixed"
for bin in old new fixed; do
  python3 -B benches/compare_applets.py --tekbox "$work/$bin" --size-mb 8 --warmup 2 --runs 7
done
python3 -B benches/paired_applets.py "$work"/{old,new}
python3 -B benches/paired_applets.py "$work"/{new,fixed}
before=$(nix-build "$work/base/default.nix" -A pkg --no-out-link)
after=$(nix-build -A pkg --no-out-link)
python3 -B benches/paired_applets.py "$before/bin/tekbox" "$after/bin/tekbox"
```

## Tektite 0.4.1 regression investigation (T-0611)

These x86_64 Linux measurements build the source at `fb730b1` with
Tektite 0.4.0 and 0.4.1 in the same development shell, using static musl
and GCC 16.2 on a Ryzen 9 5900X. The package row compares the Nix packages
at `fb730b1` and `6d1238d` with package hardening enabled. Times are median
wall ms from [`paired_applets.py`](../benches/paired_applets.py): 14 timed
pairs after two warmup pairs, alternating order, pinned to one CPU with
`taskset`. Every invocation must exit successfully and reproduce the
reference stdout. All 19 `compare_applets.py` workloads passed host
parity on the 0.4.1 development and package builds.

| Paired comparison                  |        true |       wc -l |       wc -w |     wc -lwc |        base64 |     zstd -c |     gzip -c |        zcat | cut -d, -f2 |
| ---------------------------------- | ----------: | ----------: | ----------: | ----------: | ------------: | ----------: | ----------: | ----------: | ----------: |
| Development, 0.4.0 → 0.4.1         | 0.50 → 0.67 | 1.26 → 1.42 | 3.78 → 4.57 | 4.46 → 5.26 |   8.47 → 8.67 | 0.89 → 1.06 | 1.68 → 1.86 | 2.34 → 2.53 | 5.48 → 4.18 |
| 0.4.1 → 0.4.1 with fast strings on | 0.66 → 0.50 | 1.43 → 1.26 | 4.57 → 4.40 | 5.27 → 5.10 |   8.80 → 8.62 | 1.06 → 0.89 | 1.85 → 1.68 | 2.52 → 2.36 | 4.22 → 4.05 |
| 0.4.0 → 0.4.1 with fast strings on | 0.49 → 0.50 | 1.26 → 1.26 | 3.81 → 4.42 | 4.49 → 5.11 |   8.62 → 8.65 | 0.88 → 0.89 | 1.68 → 1.68 | 2.35 → 2.36 | 5.51 → 4.05 |
| Nix packages, 0.4.0 → 0.4.1        | 0.47 → 0.63 | 1.57 → 1.75 | 3.77 → 3.93 | 4.78 → 4.95 | 10.81 → 10.98 | 0.99 → 1.14 | 1.75 → 1.91 | 2.31 → 2.48 | 5.49 → 4.21 |

Every applet pays the same 0.16 to 0.18 ms at startup, which is about a
third of `true`, 19% of `zstd -c` on 1 MiB and 2% of `base64` on 8 MiB. Only the
word-counting rows of the development build lose more. `cut` keeps its
0.4.1 speedup in both builds. The larger T-0608 figures for `wc -l`
(1.45 → 2.09 ms) and `base64` (9.43 → 13.17 ms) did not reproduce. In
unpinned seven-run comparisons on this shared host, repeated runs of one
binary differed by more than those gaps.

### What changed

Both compilers emit byte-identical C shards for this source. The
differences are the runtime archive and two helpers in the generated
`tk_common.h`.

**Startup.** 0.4.1 changed `TK_RT_STR_FAST_OK` in
`libtektite_runtime_core.a` from an initialized 1 (`.data`) to 0
(`.bss`). Its changelog says the flag was cleared because the core tier
does not populate `TK_RT_STR_CHUNKS`. The generated header also tests
the same flag before using the lock-free string arena in
`tk_fstr_new_view` and `tk_fstr_new_utf8`, which does not depend on that
table. With the flag clear each of the 1,342 literals registered by
`tk_init_lits` goes through `tk_rt_str_new_utf8` and `insert_str_global`
with a heap allocation, as does every string created later. `tekbox true`
went from 9 to 34 `mmap` calls. The linked 0.4.1 binary contains no
store to the flag.

The control in the second and third rows links the unchanged 0.4.1
objects and runtime with one extra object whose constructor stores 1 in
the flag. It restores 0.4.0 timings on every row except word counting.
This is a diagnostic only. tekbox has no supported way to set a runtime
flag or add link inputs, and the flag is not a public interface, so no
source or build change is made here.

**Word counting.** `tk_fn_count_words` has identical instructions in
both development builds. Other functions changed size with the new
`tk_buf_push_buf` and `tk_buf_copy_range` helpers, and its address moved
from offset 0 to 48 modulo 64. Relinking the 0.4.1 objects with the
function at offsets 0, 16, 32 and 48 gave `wc -w` medians of 4.10, 4.11,
4.10 and 4.70 ms over 100 alternating pairs, against 3.92 for 0.4.0 and
4.74 for the default 0.4.1 link. The first three equal 0.4.0 plus the
startup cost. The package build shows no such loss. As with SHA-512 in
T-0574, the best placement can vary with CPU and flags, so the applet
source is unchanged.

**cut.** The speedup follows the generated code. 0.4.1 objects linked
with the 0.4.0 runtime took 4.23 ms and 0.4.0 objects with the 0.4.1
runtime took 5.95 ms. The header's only functional change is the inline
copy of at most 16 bytes in `tk_buf_push_buf` and `tk_buf_copy_range`.

### Upstream reproducer

Any program that links the core runtime tier shows the string slowdown.
Build this file with each compiler in the same shell.

```tektite
fn main() -> i64 {
    let argv0 = cli_argv0()
    let b = buf_new(64)
    var total = argv0.len() - argv0.len()
    var i = 0
    while i < 2000000 {
        let _ = buf_resize(b, 0)
        let _ = buf_push_i64(b, i)
        let s = buf_to_str(b, 0, buf_len(b))
        total = total + s.len()
        i = i + 1
    }
    let _ = stdout_write(f"{total}\n")
    return 0
}
```

```bash
tektite build --release --static main.tek -o repro
time ./repro
strace -c -e trace=mmap,brk ./repro
```

Both builds print `12888890`. Over 20 pairs 0.4.0 took a median of 65.9 ms with 109
`mmap` and 3 `brk` calls. 0.4.1 took 192.4 ms with 5,246 and 1,704.
Without the `cli_argv0()` call the program links no runtime archive and
both versions take about 65 ms.

### Reproduction

Run in the development shell with `strace` and `taskset` available. Capture the 0.4.1 link arguments with a wrapper around
`TEKTITE_CC_X86_64_UNKNOWN_LINUX_MUSL` to replay them for the controls.

```bash
mkdir -p tmp
work=$(mktemp -d "$PWD/tmp/regression.XXXXXX")
mkdir "$work/base" "$work/head"
git archive fb730b1 | tar -x -C "$work/base"
git archive 6d1238d | tar -x -C "$work/head"
old=$(nix-shell "$work/base/default.nix" -A shell --pure --run 'command -v tektite')
(cd "$work/base" && "$old" build --release --static -o "$work/old")
(cd "$work/base" && tektite build --release --static -o "$work/new")
taskset -c 7 python3 -B benches/paired_applets.py "$work"/{old,new}
before=$(nix-build "$work/base/default.nix" -A pkg --no-out-link)
after=$(nix-build "$work/head/default.nix" -A pkg --no-out-link)
taskset -c 7 python3 -B benches/paired_applets.py "$before/bin/tekbox" "$after/bin/tekbox"
strace -c -e trace=mmap "$work/old" true
strace -c -e trace=mmap "$work/new" true
```

For the fast string control, compile this file with the musl compiler
and append the object to the replayed link arguments.

```c
#include <stdatomic.h>
#include <stdint.h>
extern _Atomic uint64_t TK_RT_STR_FAST_OK;
__attribute__((constructor)) static void fast_ok(void) { atomic_store(&TK_RT_STR_FAST_OK, 1); }
```

For the placement control, replay the link with `-Wl,-T,place.ld` and
without `-Wl,--strip-all`, setting the first offset to 0, 16, 32 or 48.
Confirm each address with `x86_64-unknown-linux-musl-nm`.

```ld
SECTIONS {
  .test : ALIGN(64) {
    . += 0;
    *(.text.tk_fn_count_words)
    . = 0x500;
  }
} INSERT BEFORE .text;
```

## Tektite 0.4.3 and 0.4.4 zstd compression (T-0680)

The 1 MiB `zstd -c FILE` slowdown persisted on 0.4.4. The three original
revisions differ only in the Nix pin. Extracting the two identical match
scans into `zstd_match_len` in `src/native_zstd.tek` cut the 0.4.4 package
median by 46% on CPU 7 and 45% on CPU 11.

Each row is a separate run of [paired_applets.py](../benches/paired_applets.py)
on an x86_64 Linux Ryzen 9 5950X, CPU 7. Times are median wall ms for 14
pairs after two warmup pairs, alternating order. Compare within rows as
host speed varied. The runner checks exit status and exact stdout on every
invocation. For compression the reference is the first binary's frame.

| Baseline → candidate                       |        true |     zstd -c |
| ------------------------------------------ | ----------: | ----------: |
| Package 0.4.2 → 0.4.4                      | 0.70 → 0.52 | 1.29 → 1.89 |
| Package 0.4.2 → 0.4.3                      | 0.70 → 0.51 | 1.16 → 1.71 |
| Package 0.4.4 → revised 0.4.4              | 0.46 → 0.46 | 1.71 → 0.93 |
| Package 0.4.2 → revised 0.4.4              | 0.62 → 0.47 | 1.17 → 0.92 |
| Direct static release 0.4.2 → 0.4.4        | 0.64 → 0.49 | 1.02 → 1.38 |
| Direct 0.4.4 → force inline buffer reads   | 0.50 → 0.50 | 1.38 → 0.99 |
| Direct 0.4.2 → prevent inline buffer reads | 0.65 → 0.65 | 1.03 → 1.48 |

On CPU 11 the package comparisons gave 1.22 → 1.79 ms for 0.4.2 → 0.4.4,
1.21 → 1.76 for 0.4.2 → 0.4.3 and 1.76 → 0.96 for 0.4.4 → revised.
The package amplified a regression also present in direct builds.
Startup improved. Passing the same file eight times to one 0.4.4 process
still gave 9.28 → 3.24 ms after the change (CPU 7, 31 timed pairs).

### Where the time went

The runner's 1,047,013-byte CSV repeats a block of 100 lines. Long LZ77
matches spend much of the scan comparing two words per eight input bytes.
In the original 0.4.3 and 0.4.4 packages, both candidate loops call
`tk_buf_read_u64_le` twice per step. Each read calls `tk_buf_lookup` to
validate the same handle again. The packaged reader also has stack
protection and extra copy checks. In 0.4.2 GCC inlined the reads.
Changing only inlining in the compression translation unit moved timings
in both directions with the same CLI, file I/O and runtime (last two rows).

The shared read-only helper lets Tektite cache the input pointer and
length once per match. The generated loop still checks bounds. The
four-byte prefix, mismatch bit count, byte tail and candidate selection
are unchanged. The inline `zstd_roundtrip_32kb` benchmark builds a smaller
buffer in memory and includes decoding. Its reported improvement did
not recur here (0.70, 0.73 and 0.74 ms on the three original pins,
five iterations each). It measures a different mix of work.

### Reproduction

Run from the revised checkout in the Linux development shell with
`taskset`. Use an available CPU and repeat with a second CPU.

```bash
mkdir -p tmp
work=$(mktemp -d "$PWD/tmp/zstd.XXXXXX")
for rev in af43b3e 019b519 90a67e6 HEAD; do
  mkdir "$work/$rev"
  git archive "$rev" | tar -x -C "$work/$rev"
  nix-build "$work/$rev/default.nix" -A pkg -o "$work/$rev/pkg"
done
paired() { taskset -c 7 python3 -B benches/paired_applets.py "$@"; }
paired "$work"/{af43b3e,90a67e6}/pkg/bin/tekbox
paired "$work"/{af43b3e,019b519}/pkg/bin/tekbox
paired "$work"/{90a67e6,HEAD}/pkg/bin/tekbox
paired "$work"/{af43b3e,HEAD}/pkg/bin/tekbox
for rev in af43b3e 019b519 90a67e6; do
  tk=$(nix-shell "$work/$rev/default.nix" -A shell --pure --run 'command -v tektite')
  (cd "$work/90a67e6" && "$tk" build --release --static -o "$work/$rev/direct")
  (cd "$work/90a67e6" && taskset -c 7 "$tk" bench src/native_zstd.tek --json)
done
paired "$work"/{af43b3e,90a67e6}/direct
python3 tests/smoke_binary.py "$work/HEAD/pkg/bin/tekbox"
```

For the inlining controls, wrap `TEKTITE_CC_X86_64_UNKNOWN_LINUX_MUSL`
during the direct builds to save the generated C files, `tk_common.h`
and link arguments. Find the shard defining `tk_fn_zstd_compress_buf`
and its object with `x86_64-unknown-linux-musl-nm`. Recompile that shard
with the same musl compiler and `-O3 -funroll-loops -ffunction-sections
-fdata-sections`, once unchanged and once with only the definitions of
`tk_buf_read_u64_le` and `tk_buf_lookup` in its private header copy
marked `TK_TINY_INLINE` (0.4.4) or `static __attribute__((noinline))`
(0.4.2). Substitute each object in the original link and pair the results.
Inspect the object with `x86_64-unknown-linux-musl-objdump -dr`, including
the `.cold` part of the compressor. In stripped packages look for the
two calls to the same reader just before the XOR and bit scan in each
match loop.
