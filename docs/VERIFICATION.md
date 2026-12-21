# Formal Verification (`everystate` / TLA+)

`tekbox` models its highest-risk stateful security and durability protocols in TLA+ under `tla/` and verifies them exhaustively with [`everystate`](https://github.com/jpetrucciani/everystate) (no JVM required).

## Audited State Machines

| Spec                                                | Target Code                                                                     | Core Safety / Liveness Promise                                                                                                                                                                                            | Bounds                                                     |                        Verified States | Mutation-Kill Checks                                                                                                |
| :-------------------------------------------------- | :------------------------------------------------------------------------------ | :------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ | :--------------------------------------------------------- | -------------------------------------: | :------------------------------------------------------------------------------------------------------------------ |
| [TarExtraction.tla](../tla/TarExtraction.tla)       | `src/native_archive.tek` (`tar_sanitize_rel`, `tar_parent_confined`, `tek_tar`) | Extraction never writes bytes or symlinks outside `root_real` (including through pre-existing symlinks) and never leaks `tar_buf` on exit/abort.                                                                          | `MaxEntries = 3`, pre-existing symlink states in `BOOLEAN` |    48 distinct (96 generated, depth 6) | `TarExtractionBrokenNoRealpath.cfg` (exit 12, depth 3), `TarExtractionBrokenNoUnlinkSymlink.cfg` (exit 12, depth 3) |
| [ServeConfinement.tla](../tla/ServeConfinement.tla) | `src/native_net.tek` (`url_decode_path`, `tek_serve`)                           | Static HTTP/1.1 server never serves files outside `root_real` (including via symlinks or `404.html`), rejects non-`GET`/`HEAD`, respects `MaxReqs`, leaks no fds/buffers on exit, and eventually exits on shutdown.       | `MaxReqs = 3`, 7 request classes                           | 256 distinct (424 generated, depth 14) | `ServeConfinementBrokenNoRealpath.cfg` (exit 12, depth 4)                                                           |
| [CodecSafeReplace.tla](../tla/CodecSafeReplace.tla) | `src/native_archive.tek` (`tek_gzip`), `src/native_zstd.tek` (`tek_zstd`)       | In-place file compression/decompression never loses data: source files are deleted only after `buf_write_file` succeeds when `keep == 0`, `--keep`/`--stdout` never deletes sources, and buffers are freed on every path. | `Files = {f1, f2}`, `keep`, `to_stdout` in `BOOLEAN`       |   92 distinct (148 generated, depth 8) | `CodecSafeReplaceBrokenEarlyDelete.cfg` (exit 12, depth 4)                                                          |

## Code-to-Model Mappings & Scope

### 1. `TarExtraction` (`tla/TarExtraction.tla`)

- **`OpenArchive`** -> `tek_tar` (`src/native_archive.tek:1442-1469`): reads archive buffer and resolves `root_real`.
- **`ExtractTraversalEntry`** -> `tar_sanitize_rel` (`src/native_archive.tek:1122-1141`, `1551-1556`): strips leading `./` and rejects empty, absolute, or `..` segments.
- **`ExtractUnderSub`** -> `tar_parent_confined` + fail-closed `fs_realpath(parent)` check (`src/native_archive.tek:1098-1120`, `1599-1613`).
- **`ExtractRegularOverF1`** -> pre-existing symlink unlink before `buf_write_file` (`src/native_archive.tek:1614-1620`).
- **`ExtractUnsafeSymlink` / `ExtractSafeSymlink`** -> symlink target and parent confinement guards (`src/native_archive.tek:1571-1597`).
- **Assumptions & exclusions:** Models single-process extraction against arbitrary pre-existing symlinks in the target directory. Does not model concurrent OS-level TOCTOU symlink swaps by another process between `fs_realpath` and `buf_write_file` (which would require `openat2(..., RESOLVE_BENEATH)`).

### 2. `ServeConfinement` (`tla/ServeConfinement.tla`)

- **`BindListen`** -> `net_tcp_listen` + `buf_new(8192)` (`src/native_net.tek:793-830`).
- **`AcceptRequest` / `HandleRequest`** -> method guard (`GET`/`HEAD` only -> 405), NUL guard (`__BAD_NUL__` -> 400), `..` guard (-> 403), fail-closed `fs_realpath` confinement on target file and `404.html` (`src/native_net.tek:862-993`).
- **`FinishStreaming` / `CloseClient` / `ExitServer`** -> chunked send, `buf_free(fdata)`, `net_close(cfd)`, `buf_free(req_buf)`, `net_close(lfd)` (`src/native_net.tek:968-1010`).
- **Assumptions & exclusions:** Models sequential connection handling matching `tek_serve`'s single-threaded accept loop. Assumes kernel `net_tcp_accept` returns promptly or interrupts on `SIGINT`/`SIGTERM` (blocked syscalls without `SA_RESTART` interruption are outside the model).

### 3. `CodecSafeReplace` (`tla/CodecSafeReplace.tla`)

- **`ReadOk` / `ReadFail`** -> `buf_read_file(f)` (`src/native_archive.tek:1010`, `src/native_zstd.tek:1727`).
- **`TransformOk` / `TransformFail`** -> `gzip_*_buf` / `zstd_*_buf` with `max_out` cap and `buf_free(inp)` (`src/native_archive.tek:1017-1028`, `src/native_zstd.tek:1734-1745`).
- **`WriteStdout` / `WriteFileOk` / `WriteFileFail`** -> output dispatch and gated `fs_remove(f)` (`src/native_archive.tek:1029-1051`, `src/native_zstd.tek:1746-1775`).
- **Assumptions & exclusions:** Models file-level write success/failure and buffer ownership. Does not model power-loss mid-write fsync crash recovery (atomic temp-file + `rename` + directory `fsync` is not currently used by `buf_write_file`).

## Running Locally & in CI

```bash
./scripts/verify-tla.sh
```

The same script runs automatically in `.github/workflows/ci.yml` (`tla` job). Every normal `.cfg` must exit `0`, and every `*Broken*.cfg` mutation-kill check must fail with exit code `12` (invariant violation).
