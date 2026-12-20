#!/usr/bin/env python3
"""End-to-end smoke tests against a compiled static `tekbox` binary."""

from __future__ import annotations

import hashlib
import http.client
import os
import socket
import subprocess
import sys
import tarfile
import tempfile
import time
from pathlib import Path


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
    ver = run([bin_path, "--version"]).stdout.decode().strip()
    assert "0.1.0" in ver, f"unexpected --version: {ver}"
    short_ver = run([bin_path, "-V"]).stdout.decode().strip()
    assert short_ver == ver, f"unexpected -V: {short_ver}"

    for applet in ("ls", "tar", "wc", "gzip", "zstd", "jq"):
        aver = (
            run([bin_path, applet, "--version"], input_bytes=b"")
            .stdout.decode()
            .strip()
        )
        assert (
            aver == f"{applet} (tekbox 0.1.0)"
        ), f"unexpected {applet} --version: {aver!r}"
    assert run([bin_path, "echo", "--version"]).stdout == b"--version\n"

    applets = [
        line.strip()
        for line in run([bin_path, "--list"]).stdout.decode().splitlines()
        if line.strip()
    ]
    assert len(applets) == 130, f"expected 130 applets, got {len(applets)}"
    assert len(set(applets)) == 130, "duplicate applet in --list"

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

    sym_ver = run([str(link_dir / "sha256sum"), "--version"]).stdout.decode().strip()
    assert (
        sym_ver == "sha256sum (tekbox 0.1.0)"
    ), f"symlink --version mismatch: {sym_ver!r}"


def test_text_crypto_and_lang_applets(bin_path: str, tmp: Path) -> None:
    data = b"alpha,10\nbeta,20\ngamma,30\n"
    f = tmp / "rows.csv"
    f.write_bytes(data)

    assert run([bin_path, "cut", "-d,", "-f2", str(f)]).stdout == b"10\n20\n30\n"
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
    print(f"smoke_binary: all E2E binary checks passed for {bin_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
