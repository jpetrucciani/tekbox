#!/usr/bin/env python3
"""End-to-end smoke tests against a compiled static `tekbox` binary."""

from __future__ import annotations

import gzip
import hashlib
import http.client
import os
import platform
import socket
import subprocess
import sys
import tarfile
import tempfile
import time
import tomllib
from pathlib import Path


def expected_version() -> str:
    manifest = Path(__file__).resolve().parent.parent / "tektite.toml"
    data = tomllib.loads(manifest.read_text(encoding="utf-8"))
    return str(data["package"]["version"])


def run(
    cmd: list[str], *, input_bytes: bytes | None = None, check: bool = True
) -> subprocess.CompletedProcess[bytes]:
    proc = subprocess.run(cmd, input=input_bytes, capture_output=True)
    if check and proc.returncode != 0:
        raise AssertionError(
            f"command failed ({proc.returncode}): {cmd}\nstdout={proc.stdout!r}\nstderr={proc.stderr!r}"
        )
    return proc


def find_free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return int(s.getsockname()[1])


def test_cli_metadata(bin_path: str) -> None:
    expected_ver = expected_version()
    ver = run([bin_path, "--version"]).stdout.decode().strip()
    assert expected_ver in ver, f"unexpected --version: {ver}"
    short_ver = run([bin_path, "-V"]).stdout.decode().strip()
    assert short_ver == ver, f"unexpected -V: {short_ver}"

    for applet in ("ls", "tar", "wc", "gzip", "zstd", "jq"):
        aver = (
            run([bin_path, applet, "--version"], input_bytes=b"")
            .stdout.decode()
            .strip()
        )
        assert (
            aver == f"{applet} (tekbox {expected_ver})"
        ), f"unexpected {applet} --version: {aver!r}"
    assert run([bin_path, "echo", "--version"]).stdout == b"--version\n"

    applets = [
        line.strip()
        for line in run([bin_path, "--list"]).stdout.decode().splitlines()
        if line.strip()
    ]
    assert len(applets) == 130, f"expected 130 applets, got {len(applets)}"
    assert len(set(applets)) == 130, "duplicate applet in --list"

    for applet in applets:
        htxt = run([bin_path, "help", applet]).stdout.decode()
        assert (
            htxt.strip() and "no help available" not in htxt
        ), f"missing help text for {applet}: {htxt!r}"

    for shell in ("bash", "zsh", "fish"):
        comp = run([bin_path, "--completions", shell]).stdout.decode()
        assert "tekbox" in comp and len(comp) > 100, f"empty completions for {shell}"

    man = run([bin_path, "--manpage"]).stdout.decode()
    assert "TEKBOX" in man.upper(), "unexpected --manpage output"


def test_busybox_symlink_dispatch(bin_path: str, tmp: Path) -> None:
    link_dir = tmp / "bin"
    run([bin_path, "--install", str(link_dir)])
    sample = tmp / "hello.txt"
    sample.write_bytes(b"abc")

    out = run([str(link_dir / "sha256sum"), str(sample)]).stdout.decode().strip()
    expected = hashlib.sha256(b"abc").hexdigest()
    assert out.startswith(expected), f"sha256sum mismatch: {out}"

    wc_out = run([str(link_dir / "wc"), "-c", str(sample)]).stdout.decode().strip()
    assert wc_out.startswith("3"), f"wc mismatch: {wc_out}"

    expected_ver = expected_version()
    sym_ver = run([str(link_dir / "sha256sum"), "--version"]).stdout.decode().strip()
    assert (
        sym_ver == f"sha256sum (tekbox {expected_ver})"
    ), f"symlink --version mismatch: {sym_ver!r}"


def test_text_crypto_and_lang_applets(bin_path: str, tmp: Path) -> None:
    data = b"alpha,10\nbeta,20\ngamma,30\n"
    f = tmp / "rows.csv"
    f.write_bytes(data)

    assert run([bin_path, "cut", "-d,", "-f2", str(f)]).stdout == b"10\n20\n30\n"
    rows = b"plain\na,,c\nx,y,\nlast,z"
    assert run([bin_path, "cut", "-d,", "-f2"], input_bytes=rows).stdout == (
        b"plain\n\ny\nz\n"
    )
    assert run([bin_path, "cut", "-s", "-d,", "-f1,3"], input_bytes=rows).stdout == (
        b"a,c\nx,\nlast\n"
    )
    assert run([bin_path, "grep", "beta", str(f)]).stdout == b"beta,20\n"
    assert (
        run([bin_path, "sed", "s/beta/BETA/g", str(f)]).stdout
        == b"alpha,10\nBETA,20\ngamma,30\n"
    )
    assert (
        run([bin_path, "awk", "-F,", "{s+=$2} END {print s}", str(f)]).stdout.strip()
        == b"60"
    )
    assert (
        run([bin_path, "tr", "a-z", "A-Z"], input_bytes=b"tekbox\n").stdout
        == b"TEKBOX\n"
    )
    assert run([bin_path, "rev"], input_bytes=b"abcdef\n").stdout == b"fedcba\n"
    assert run([bin_path, "tac", str(f)]).stdout == b"gamma,30\nbeta,20\nalpha,10\n"
    assert run([bin_path, "wc", "-lwc", str(f)]).stdout.decode().split()[:3] == [
        "3",
        "3",
        str(len(data)),
    ]

    # Place LF + VT at every offset in an eight-byte scan, including across blocks.
    samples = [b" " * offset + b"\n\vaaaaaa" for offset in range(8)]
    samples.extend([b"\n\v\v\x8a" * 64 + b"\n", b"\n" * 257])
    for sample in samples:
        lines = sample.count(b"\n")
        assert int(run([bin_path, "wc", "-l"], input_bytes=sample).stdout) == lines
        counts = run([bin_path, "wc", "-lwc"], input_bytes=sample).stdout.split()
        assert list(map(int, counts)) == [lines, len(sample.split()), len(sample)]

    # Exercise all tail lengths after the four-byte word scan.
    for tail in (b"", b"x", b" x", b"x y"):
        sample = b"a\tb\nc\vd\fe\rf " + tail
        counts = run([bin_path, "wc", "-lwc"], input_bytes=sample).stdout.split()
        assert list(map(int, counts)) == [1, len(sample.split()), len(sample)]

    # Cover the padding boundary, full blocks and a partial final block.
    for size in (0, 111, 112, 127, 128, 129, 257):
        sample = (bytes(range(256)) * 2)[:size]
        digest = run([bin_path, "sha512sum"], input_bytes=sample).stdout
        assert digest == f"{hashlib.sha512(sample).hexdigest()}  -\n".encode()

    b64 = run([bin_path, "base64"], input_bytes=b"hello tekbox").stdout
    assert run([bin_path, "base64", "-d"], input_bytes=b64).stdout == b"hello tekbox"

    jq_out = run(
        [bin_path, "jq", "-r", ".name"], input_bytes=b'{"name":"tekbox","count":130}\n'
    ).stdout
    assert jq_out == b"tekbox\n", f"jq mismatch: {jq_out!r}"

    # POSIX shell pipeline
    sh_out = (
        run([bin_path, "sh", "-c", "printf 'one\\ntwo\\nthree\\n' | wc -l"])
        .stdout.decode()
        .strip()
    )
    assert sh_out == "3", f"sh pipeline mismatch: {sh_out!r}"


def test_codecs_and_tar_confinement(bin_path: str, tmp: Path) -> None:
    payload = b"tekbox compression parity payload\n" * 64
    gz = run([bin_path, "gzip", "-c"], input_bytes=payload).stdout
    assert run([bin_path, "zcat"], input_bytes=gz).stdout == payload

    # Overlapping DEFLATE matches with short periods and a partial final copy.
    repeated = b"a" * 65537 + b"abcde" * 14001
    assert (
        run([bin_path, "zcat"], input_bytes=gzip.compress(repeated)).stdout == repeated
    )

    zst = run([bin_path, "zstd", "-c"], input_bytes=payload).stdout
    assert run([bin_path, "zstdcat"], input_bytes=zst).stdout == payload

    # Build a malicious tar containing `../escape.txt` and ensure tekbox tar refuses it
    evil_tar = tmp / "evil.tar"
    with tarfile.open(evil_tar, "w") as tf:
        info = tarfile.TarInfo(name="../escape.txt")
        evil_data = b"pwn"
        info.size = len(evil_data)
        import io

        tf.addfile(info, io.BytesIO(evil_data))

    jail = tmp / "jail"
    jail.mkdir()
    res = run([bin_path, "tar", "-xf", str(evil_tar), "-C", str(jail)], check=False)
    assert res.returncode != 0, "tekbox tar failed to reject ZipSlip archive"
    assert not (tmp / "escape.txt").exists(), "ZipSlip escaped extraction root"


def test_serve_confinement(bin_path: str, tmp: Path) -> None:
    root = tmp / "www"
    root.mkdir()
    (root / "hello.txt").write_text("hello from tekbox serve\n", encoding="utf-8")
    outside = tmp / "secret.txt"
    outside.write_text("TOP_SECRET\n", encoding="utf-8")
    os.symlink(outside, root / "escape.txt")

    port = find_free_port()
    srv = subprocess.Popen(
        [
            bin_path,
            "serve",
            "-l",
            "127.0.0.1",
            "-p",
            str(port),
            "-n",
            "5",
            "-q",
            str(root),
        ],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    try:
        # Wait briefly for listener to bind
        for _ in range(40):
            try:
                with socket.create_connection(("127.0.0.1", port), timeout=0.1):
                    break
            except OSError:
                time.sleep(0.025)

        def req(method: str, path: str) -> tuple[int, bytes]:
            conn = http.client.HTTPConnection("127.0.0.1", port, timeout=2)
            conn.request(method, path)
            resp = conn.getresponse()
            body = resp.read()
            conn.close()
            return resp.status, body

        # Note: the readiness probe above consumed 1 of 5 requests
        st, body = req("GET", "/hello.txt")
        assert st == 200 and body == b"hello from tekbox serve\n", (st, body)

        st, body = req("GET", "/%2e%2e/secret.txt")
        assert st == 403 and b"TOP_SECRET" not in body, (st, body)

        st, body = req("GET", "/escape.txt")
        assert st == 403 and b"TOP_SECRET" not in body, (st, body)

        st, _ = req("POST", "/hello.txt")
        assert st == 405, st

        rc = srv.wait(timeout=5)
        assert rc == 0, f"tekbox serve exited with {rc}"
    finally:
        if srv.poll() is None:
            srv.terminate()
            srv.wait(timeout=5)


def test_prerelease_fixes(bin_path: str, tmp: Path) -> None:
    # 1. uname reports real host OS and machine arch
    assert run([bin_path, "uname", "-s"]).stdout.decode().strip() == platform.system()
    assert run([bin_path, "uname", "-m"]).stdout.decode().strip() == platform.machine()

    # 2. zstd -o writes to custom output file
    src = tmp / "payload.txt"
    src.write_bytes(b"hello custom zstd output\n" * 16)
    z_out = tmp / "custom_out.zst"
    dec_out = tmp / "custom_dec.txt"
    run([bin_path, "zstd", "-o", str(z_out), str(src)])
    assert z_out.is_file() and not (tmp / "payload.txt.zst").exists()
    run([bin_path, "zstd", "-d", "-o", str(dec_out), str(z_out)])
    assert dec_out.read_bytes() == src.read_bytes()

    # 3. ln without -s creates a real hard link (same inode, nlink == 2)
    h_dst = tmp / "hardlink.txt"
    run([bin_path, "ln", str(src), str(h_dst)])
    assert os.stat(src).st_ino == os.stat(h_dst).st_ino
    assert os.stat(src).st_nlink == 2

    # 4. touch updates mtime via fs_utimes and respects -c / -d / -r
    t1 = tmp / "touched.txt"
    t2 = tmp / "touched_ref.txt"
    missing = tmp / "never_created.txt"
    run([bin_path, "touch", "-c", str(missing)])
    assert not missing.exists()
    run([bin_path, "touch", "-d", "@1700000000", str(t1)])
    assert int(os.stat(t1).st_mtime) == 1700000000
    run([bin_path, "touch", "-r", str(t1), str(t2)])
    assert int(os.stat(t2).st_mtime) == 1700000000

    # 5. grep -Ei combined regex, BRE anchor, -F literal, multiple -e
    gf = tmp / "lines.txt"
    gf.write_text("alpha one\nbeta two\ngamma three\n^literal\n", encoding="utf-8")
    assert run([bin_path, "grep", "-Ei", "ALPHA|GAMMA", str(gf)]).stdout == (
        b"alpha one\ngamma three\n"
    )
    assert run([bin_path, "grep", "^beta", str(gf)]).stdout == b"beta two\n"
    assert run([bin_path, "grep", "-F", "^literal", str(gf)]).stdout == b"^literal\n"
    assert run([bin_path, "grep", "-e", "alpha", "-e", "gamma", str(gf)]).stdout == (
        b"alpha one\ngamma three\n"
    )

    # 6. head counts bytes, while tail treats +N as a one-based offset.
    for args in (["-c", "4"], ["-c4"], ["-c", "+4"], ["-c+4"]):
        assert run([bin_path, "head", *args], input_bytes=b"abcdef").stdout == b"abcd"
    for args in (["-c", "+4"], ["-c+4"]):
        assert run([bin_path, "tail", *args], input_bytes=b"abcdef").stdout == b"def"

    # 7. du lists subdirectories without -s and summarizes with -s
    du_root = tmp / "du_tree"
    (du_root / "sub").mkdir(parents=True)
    (du_root / "sub" / "a.bin").write_bytes(b"x" * 2048)
    du_full = run([bin_path, "du", str(du_root)]).stdout.decode().splitlines()
    du_sum = run([bin_path, "du", "-s", str(du_root)]).stdout.decode().splitlines()
    assert len(du_full) == 2 and len(du_sum) == 1, (du_full, du_sum)

    # 8. md5sum / sha1sum / b3sum --status stays silent on mismatch
    bad_md5 = tmp / "bad.md5"
    bad_md5.write_text(f"{'0' * 32}  {src}\n", encoding="utf-8")
    r_md5 = run([bin_path, "md5sum", "-c", "--status", str(bad_md5)], check=False)
    assert r_md5.returncode == 1 and r_md5.stdout == b""
    bad_sha1 = tmp / "bad.sha1"
    bad_sha1.write_text(f"{'0' * 40}  {src}\n", encoding="utf-8")
    r_sha1 = run([bin_path, "sha1sum", "-c", "--status", str(bad_sha1)], check=False)
    assert r_sha1.returncode == 1 and r_sha1.stdout == b""
    bad_b3 = tmp / "bad.b3"
    bad_b3.write_text(f"{'0' * 64}  {src}\n", encoding="utf-8")
    r_b3 = run([bin_path, "b3sum", "-c", "--status", str(bad_b3)], check=False)
    assert r_b3.returncode == 1 and r_b3.stdout == b""

    # 9. diff multi-hunk unified diff and missing file exit 2
    d1 = tmp / "d1.txt"
    d2 = tmp / "d2.txt"
    lines_a = [f"line{i}" for i in range(1, 21)]
    lines_b = list(lines_a)
    lines_b[1] = "LINE2_CHANGED"
    lines_b[18] = "LINE19_CHANGED"
    d1.write_text("\n".join(lines_a) + "\n", encoding="utf-8")
    d2.write_text("\n".join(lines_b) + "\n", encoding="utf-8")
    rd = run([bin_path, "diff", "-U", "1", str(d1), str(d2)], check=False)
    assert rd.returncode == 1
    assert rd.stdout.decode().count("@@ ") == 2, rd.stdout.decode()
    rmiss = run([bin_path, "diff", str(d1), str(tmp / "no_such_file")], check=False)
    assert rmiss.returncode == 2

    # 10. cmp -l outputs POSIX octal byte values
    c1 = tmp / "c1.bin"
    c2 = tmp / "c2.bin"
    c1.write_bytes(b"A")
    c2.write_bytes(b"B")
    rcmp = run([bin_path, "cmp", "-l", str(c1), str(c2)], check=False)
    assert (
        rcmp.returncode == 1 and rcmp.stdout.decode().strip() == "1 101 102"
    ), rcmp.stdout

    # 11. printf %u formats negative as unsigned 64-bit
    assert (
        run([bin_path, "printf", "%u", "-1"]).stdout.decode() == "18446744073709551615"
    )

    # 12. dd reports partial records
    rdd = run([bin_path, "dd", f"if={c1}", "bs=4"])
    assert b"0+1 records in" in rdd.stderr and b"0+1 records out" in rdd.stderr

    # 13. split widens suffixes past 100 numeric chunks without overwriting
    sp_in = tmp / "split_105.txt"
    sp_in.write_text("".join(f"row{i}\n" for i in range(105)), encoding="utf-8")
    sp_dir = tmp / "sp_out"
    sp_dir.mkdir()
    run([bin_path, "split", "-d", "-l", "1", str(sp_in), str(sp_dir / "p_")])
    assert (sp_dir / "p_00").read_text() == "row0\n"
    assert (sp_dir / "p_104").read_text() == "row104\n"

    # 14. tar -c preserves >100-byte paths via GNU LongName, -tvf works, member filter works
    long_dir = tmp / "tar_long_src"
    deep = long_dir / ("a" * 40) / ("b" * 40) / ("c" * 40)
    deep.mkdir(parents=True)
    long_file = deep / "deep_payload.txt"
    long_file.write_text("deep-ok\n", encoding="utf-8")
    other_file = long_dir / "keep_out.txt"
    other_file.write_text("other\n", encoding="utf-8")
    tarch = tmp / "long.tar"
    run(
        [
            bin_path,
            "tar",
            "-cf",
            str(tarch),
            "-C",
            str(long_dir),
            "a" * 40,
            "keep_out.txt",
        ]
    )
    tv = run([bin_path, "tar", "-tvf", str(tarch)]).stdout.decode()
    assert "deep_payload.txt" in tv and "keep_out.txt" in tv
    tx_dir = tmp / "tar_long_dst"
    tx_dir.mkdir()
    run([bin_path, "tar", "-xf", str(tarch), "-C", str(tx_dir), "a" * 40])
    assert (
        tx_dir / ("a" * 40) / ("b" * 40) / ("c" * 40) / "deep_payload.txt"
    ).read_text() == "deep-ok\n"
    assert not (tx_dir / "keep_out.txt").exists()

    # 15. ps -o and --sort on Linux
    if platform.system() == "Linux":
        ps_out = run([bin_path, "ps", "-o", "pid,comm", "--sort=-pid"]).stdout.decode()
        assert "PID" in ps_out and "COMM" in ps_out


def main() -> int:
    if len(sys.argv) != 2:
        print(
            f"usage: {sys.argv[0]} <path-to-tekbox-binary>",
            file=sys.stderr,
        )
        return 2
    bin_path = str(Path(sys.argv[1]).resolve())
    with tempfile.TemporaryDirectory(prefix="tekbox_smoke_") as td:
        tmp = Path(td)
        test_cli_metadata(bin_path)
        test_busybox_symlink_dispatch(bin_path, tmp)
        test_text_crypto_and_lang_applets(bin_path, tmp)
        test_codecs_and_tar_confinement(bin_path, tmp)
        test_serve_confinement(bin_path, tmp)
        test_prerelease_fixes(bin_path, tmp)
    print(f"smoke_binary: all E2E binary checks passed for {bin_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
