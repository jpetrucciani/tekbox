"""Compare two tekbox builds on the SHA-512 and wc regression workloads."""

import argparse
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
        csv = str(make_corpora(Path(tmp), 8)["text_a"])
        print("Median ms (baseline, candidate, ratio)")
        for command in (["sha512sum"], ["wc", "-lwc"], ["wc", "-w"], ["wc", "-l"]):
            rc, expected, _ = run_cmd([*command, csv])
            if rc:
                raise SystemExit(f"Host command failed: {command}")
            samples = [[], []]
            for pair in range(16):
                for index in ((0, 1) if pair % 2 == 0 else (1, 0)):
                    cmd = [binaries[index], *command, csv]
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
