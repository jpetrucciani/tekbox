"""Compare two tekbox builds on the regression workloads from docs/BENCHMARKS.md.

Rows with a host reference require its exact stdout. The `true` row is the
per-process startup floor. The compressor rows have no byte-exact host
reference, so both builds must reproduce the baseline build's stdout.
"""

import argparse
import gzip
import statistics
import tempfile
from pathlib import Path

from compare_applets import make_corpora, run_cmd


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("baseline", type=Path)
    parser.add_argument("candidate", type=Path)
    args = parser.parse_args()
    binaries = [str(args.baseline.resolve()), str(args.candidate.resolve())]
    with tempfile.TemporaryDirectory() as tmp:
        corpora = make_corpora(Path(tmp), 8)
        csv = str(corpora["text_a"])
        compressed = Path(tmp) / "corpus_1mb.csv.gz"
        compressed.write_bytes(gzip.compress(corpora["small_text"].read_bytes()))
        print("Median ms (baseline, candidate, ratio)")
        small = str(corpora["small_text"])
        for command, source, host in (
            (["true"], None, True),
            (["sha512sum"], csv, True),
            (["wc", "-lwc"], csv, True),
            (["wc", "-w"], csv, True),
            (["wc", "-l"], csv, True),
            (["cut", "-d,", "-f2"], csv, True),
            (["base64"], csv, True),
            (["zcat"], str(compressed), True),
            (["gzip", "-c"], small, False),
            (["zstd", "-c"], small, False),
        ):
            operands = [source] if source else []
            reference = command if host else [binaries[0], *command]
            rc, expected, _ = run_cmd([*reference, *operands])
            if rc:
                raise SystemExit(f"Reference command failed: {reference}")
            samples = [[], []]
            for pair in range(16):
                for index in ((0, 1) if pair % 2 == 0 else (1, 0)):
                    cmd = [binaries[index], *command, *operands]
                    rc, output, elapsed = run_cmd(cmd)
                    if rc or output != expected:
                        raise SystemExit(f"Parity failure (exit {rc}): {cmd}")
                    if pair >= 2:
                        samples[index].append(elapsed)
            before, after = map(statistics.median, samples)
            print(
                f"{' '.join(command):12} {before:7.2f} {after:7.2f} {after / before:.2f}x"
            )


if __name__ == "__main__":
    main()
