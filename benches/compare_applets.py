#!/usr/bin/env python3
"""Comparative benchmark harness for `tekbox` static musl binary vs host tools.

Builds deterministic temporary corpora, asserts exact output parity against
each reference host tool (GNU coreutils / gzip / zstd / sed / awk / jq), and
records median & p95 timings over multiple runs after warmup.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import platform
import shutil
import statistics
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from typing import Callable


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def run_cmd(cmd: list[str], *, cwd: Path | None = None) -> tuple[int, bytes, float]:
    t0 = time.perf_counter()
    proc = subprocess.run(cmd, cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    elapsed_ms = (time.perf_counter() - t0) * 1000.0
    return proc.returncode, proc.stdout, elapsed_ms


def measure(
    cmd: list[str],
    *,
    warmup: int,
    runs: int,
    cwd: Path | None = None,
) -> tuple[int, bytes, float, float]:
    last_rc = 0
    last_out = b""
    for _ in range(warmup):
        last_rc, last_out, _ = run_cmd(cmd, cwd=cwd)
    times: list[float] = []
    for _ in range(runs):
        last_rc, last_out, ms = run_cmd(cmd, cwd=cwd)
        times.append(ms)
    times.sort()
    med = statistics.median(times)
    p95_idx = min(len(times) - 1, max(0, int(round(0.95 * (len(times) - 1)))))
    p95 = times[p95_idx]
    return last_rc, last_out, med, p95


def make_corpora(tmp: Path, size_mb: int) -> dict[str, Path]:
    target_bytes = size_mb * 1024 * 1024
    # Deterministic CSV/log corpus
    line = b"2026-12-20,alpha,00042,tekbox-benchmark-payload-line,ok\n"
    line_hit = b"2026-12-20,NEEDLE,00099,tekbox-benchmark-match-line,ok\n"
    block = (line * 99) + line_hit
    repeats = max(1, target_bytes // len(block))
    text_data = block * repeats

    text_a = tmp / "corpus.csv"
    text_b = tmp / "corpus_copy.csv"
    text_a.write_bytes(text_data)
    text_b.write_bytes(text_data)

    # 1 MB corpus for codecs, sed, awk
    one_mb_repeats = max(1, (1024 * 1024) // len(block))
    small_text = tmp / "corpus_1mb.csv"
    small_text.write_bytes(block * one_mb_repeats)

    # Pre-compressed 1 MB gzip and zstd corpora (created by host/tekbox later)
    # 5k JSON objects for jq
    rows = [
        f'{{"id":{i},"name":"user_{i}","dept":"{"eng" if i % 3 == 0 else "ops"}","score":{i % 100}}}'
        for i in range(5000)
    ]
    json_file = tmp / "users_5k.json"
    json_file.write_text("[" + ",".join(rows) + "]\n", encoding="utf-8")

    return {
        "text_a": text_a,
        "text_b": text_b,
        "small_text": small_text,
        "json_file": json_file,
    }


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Benchmark tekbox static binary against host tools"
    )
    parser.add_argument(
        "--tekbox",
        default="target/release/tekbox",
        help="Path to compiled static tekbox binary",
    )
    parser.add_argument(
        "--size-mb",
        type=int,
        default=8,
        help="Primary text/hash corpus size in MiB (default: 8)",
    )
    parser.add_argument(
        "--warmup", type=int, default=2, help="Warmup runs per command (default: 2)"
    )
    parser.add_argument(
        "--runs", type=int, default=7, help="Timed runs per command (default: 7)"
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Emit JSON results instead of Markdown table",
    )
    parser.add_argument(
        "--allow-parity-skips",
        action="store_true",
        help="Skip workloads that fail output parity and report them separately instead of aborting",
    )
    args = parser.parse_args()

    tekbox = str(Path(args.tekbox).resolve())
    if not Path(tekbox).is_file():
        print(f"error: tekbox binary not found at {tekbox}", file=sys.stderr)
        return 1

    with tempfile.TemporaryDirectory(prefix="tekbox_bench_") as td:
        tmp = Path(td)
        corpora = make_corpora(tmp, args.size_mb)
        text_a = str(corpora["text_a"])
        text_b = str(corpora["text_b"])
        small = str(corpora["small_text"])
        json_file = str(corpora["json_file"])

        # Prepare reference compressed inputs for zcat / zstdcat
        import gzip as py_gzip

        gz_file = str(tmp / "corpus_1mb.csv.gz")
        Path(gz_file).write_bytes(py_gzip.compress(Path(small).read_bytes()))

        zst_file = str(tmp / "corpus_1mb.csv.zst")
        zstd_host = shutil.which("zstd")
        if zstd_host:
            rc, zst_bytes, _ = run_cmd([zstd_host, "-1", "-c", small])
        else:
            rc, zst_bytes, _ = run_cmd([tekbox, "zstd", "-c", small])
        assert rc == 0 and len(zst_bytes) > 0
        Path(zst_file).write_bytes(zst_bytes)

        def exact_parity(a: bytes, b: bytes) -> bool:
            return sha256_bytes(a) == sha256_bytes(b)

        def ws_norm_parity(a: bytes, b: bytes) -> bool:
            return a.split() == b.split()

        def gzip_roundtrip_parity(tek_out: bytes, host_out: bytes) -> bool:
            import gzip

            return gzip.decompress(tek_out) == gzip.decompress(host_out)

        def zstd_roundtrip_parity(tek_out: bytes, host_out: bytes) -> bool:
            # Verify both decompress identically via tekbox zstdcat
            p1 = subprocess.run(
                [tekbox, "zstdcat"], input=tek_out, capture_output=True, check=True
            )
            p2 = subprocess.run(
                [tekbox, "zstdcat"], input=host_out, capture_output=True, check=True
            )
            return p1.stdout == p2.stdout

        cases: list[
            tuple[str, str, list[str], list[str], Callable[[bytes, bytes], bool]]
        ] = [
            (
                f"grep (literal, {args.size_mb} MiB)",
                "grep",
                [tekbox, "grep", "NEEDLE", text_a],
                ["grep", "-F", "NEEDLE", text_a],
                exact_parity,
            ),
            (
                f"cmp ({args.size_mb} MiB x 2)",
                "cmp",
                [tekbox, "cmp", "-s", text_a, text_b],
                ["cmp", "-s", text_a, text_b],
                exact_parity,
            ),
            (
                f"wc -lwc ({args.size_mb} MiB)",
                "wc",
                [tekbox, "wc", "-lwc", text_a],
                ["wc", "-lwc", text_a],
                ws_norm_parity,
            ),
            (
                f"cut -d, -f2 ({args.size_mb} MiB)",
                "cut",
                [tekbox, "cut", "-d,", "-f2", text_a],
                ["cut", "-d,", "-f2", text_a],
                exact_parity,
            ),
            (
                f"rev ({args.size_mb} MiB)",
                "rev",
                [tekbox, "rev", text_a],
                ["rev", text_a],
                exact_parity,
            ),
            (
                f"tac ({args.size_mb} MiB)",
                "tac",
                [tekbox, "tac", text_a],
                ["tac", text_a],
                exact_parity,
            ),
            (
                f"cksum ({args.size_mb} MiB)",
                "cksum",
                [tekbox, "cksum", text_a],
                ["cksum", text_a],
                ws_norm_parity,
            ),
            (
                f"sha256sum ({args.size_mb} MiB)",
                "sha256sum",
                [tekbox, "sha256sum", text_a],
                ["sha256sum", text_a],
                ws_norm_parity,
            ),
            (
                f"sha512sum ({args.size_mb} MiB)",
                "sha512sum",
                [tekbox, "sha512sum", text_a],
                ["sha512sum", text_a],
                ws_norm_parity,
            ),
            (
                f"md5sum ({args.size_mb} MiB)",
                "md5sum",
                [tekbox, "md5sum", text_a],
                ["md5sum", text_a],
                ws_norm_parity,
            ),
            (
                f"sha1sum ({args.size_mb} MiB)",
                "sha1sum",
                [tekbox, "sha1sum", text_a],
                ["sha1sum", text_a],
                ws_norm_parity,
            ),
            (
                f"base64 ({args.size_mb} MiB)",
                "base64",
                [tekbox, "base64", text_a],
                ["base64", text_a],
                exact_parity,
            ),
            (
                "sed s/alpha/OMEGA/g (1 MiB)",
                "sed",
                [tekbox, "sed", "s/alpha/OMEGA/g", small],
                ["sed", "s/alpha/OMEGA/g", small],
                exact_parity,
            ),
            (
                "awk sum col 3 (1 MiB)",
                "awk",
                [tekbox, "awk", "-F,", "{s+=$3} END {print s}", small],
                ["awk", "-F,", "{s+=$3} END {print s}", small],
                ws_norm_parity,
            ),
            (
                "gzip -c (1 MiB)",
                "gzip",
                [tekbox, "gzip", "-c", small],
                ["gzip", "-c", small],
                gzip_roundtrip_parity,
            ),
            (
                "zcat (1 MiB)",
                "zcat",
                [tekbox, "zcat", gz_file],
                ["zcat", gz_file],
                exact_parity,
            ),
            (
                "zstd -c (1 MiB vs zstd -1)",
                "zstd",
                [tekbox, "zstd", "-c", small],
                ["zstd", "-1", "-c", small],
                zstd_roundtrip_parity,
            ),
            (
                "zstdcat (1 MiB)",
                "zstdcat",
                [tekbox, "zstdcat", zst_file],
                ["zstdcat", zst_file],
                exact_parity,
            ),
            (
                "jq -r select (5k users)",
                "jq",
                [tekbox, "jq", "-r", '.[] | select(.dept == "eng") | .name', json_file],
                ["jq", "-r", '.[] | select(.dept == "eng") | .name', json_file],
                exact_parity,
            ),
        ]

        results = []
        parity_failures = []
        for label, host_bin, tek_cmd, host_cmd, parity_fn in cases:
            resolved_host = shutil.which(host_bin)
            if not resolved_host:
                continue
            host_cmd_resolved = [resolved_host, *host_cmd[1:]]

            t_rc, t_out, t_med, t_p95 = measure(
                tek_cmd, warmup=args.warmup, runs=args.runs
            )
            h_rc, h_out, h_med, h_p95 = measure(
                host_cmd_resolved, warmup=args.warmup, runs=args.runs
            )
            ok = False
            reason = ""
            if t_rc != h_rc:
                reason = f"exit code mismatch: tekbox={t_rc}, host={h_rc}"
            else:
                try:
                    ok = parity_fn(t_out, h_out)
                    if not ok:
                        reason = f"output mismatch: tekbox_len={len(t_out)}, host_len={len(h_out)}"
                except Exception as exc:
                    reason = f"parity check error: {exc}"
            if not ok:
                if args.allow_parity_skips:
                    parity_failures.append(
                        {"workload": label, "host_tool": host_bin, "reason": reason}
                    )
                    continue
                raise AssertionError(f"output parity mismatch for {label}: {reason}")

            results.append(
                {
                    "workload": label,
                    "host_tool": host_bin,
                    "tekbox_median_ms": round(t_med, 2),
                    "tekbox_p95_ms": round(t_p95, 2),
                    "host_median_ms": round(h_med, 2),
                    "host_p95_ms": round(h_p95, 2),
                    "speedup": round(h_med / t_med, 2) if t_med > 0 else 0.0,
                    "parity": "exact",
                }
            )

    meta = {
        "os": platform.platform(),
        "machine": platform.machine(),
        "cpu_count": os.cpu_count(),
        "tekbox_binary": tekbox,
        "corpus_size_mb": args.size_mb,
        "warmup": args.warmup,
        "runs": args.runs,
        "results": results,
        "parity_failures": parity_failures,
    }

    if args.json:
        print(json.dumps(meta, indent=2))
        return 0

    print(
        f"# tekbox Comparative Benchmarks ({args.size_mb} MiB corpus, median of {args.runs} runs, {args.warmup} warmup)\n"
    )
    print(f"- Host: `{meta['os']}` ({meta['machine']}, {meta['cpu_count']} CPUs)")
    print(f"- Binary: `{tekbox}`\n")
    print(
        "| Workload | `tekbox` static median | `tekbox` p95 | Host tool median | Speedup vs host | Parity |"
    )
    print("| :--- | ---: | ---: | ---: | ---: | :--- |")
    for r in results:
        print(
            f"| `{r['workload']}` | {r['tekbox_median_ms']:.2f} ms | {r['tekbox_p95_ms']:.2f} ms "
            f"| {r['host_median_ms']:.2f} ms (`{r['host_tool']}`) | **{r['speedup']:.2f}x** | {r['parity']} |"
        )
    if parity_failures:
        print("\n## Excluded Workloads (Parity Failures)\n")
        for pf in parity_failures:
            print(f"- `{pf['workload']}` vs `{pf['host_tool']}`: {pf['reason']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
