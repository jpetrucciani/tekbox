---- MODULE CodecSafeReplace ----
\* Models safe in-place file replacement across `tek_gzip` (`src/native_archive.tek:790-871`)
\* and `tek_zstd` (`src/native_zstd.tek:1483-1565`):
\*   - Each input file is read into `inp`, compressed/decompressed into `res`, and `inp` is freed.
\*   - On read failure or invalid/oversized stream, the loop sets `rc = 1`, frees buffers, and
\*     skips deletion of the source file.
\*   - On non-stdout file output, `buf_write_file(out_p, res)` MUST succeed (`== 1`) before
\*     `fs_remove(f)` is called when `keep == 0`.

CONSTANTS
  Files,                  \* Finite set of input files, e.g. {f1, f2}
  DeleteBeforeWriteCheck  \* FALSE in code; TRUE models buggy early deletion before checking write result

VARIABLES
  keep,        \* BOOLEAN: `-k` / `--keep` flag (zstd defaults TRUE, gzip defaults FALSE)
  to_stdout,   \* BOOLEAN: `-c` / `--stdout` or `"-"` input
  src_present, \* [Files -> BOOLEAN]: original source file still intact on disk
  dst_valid,   \* [Files -> BOOLEAN]: valid transformed output file flushed to disk
  processed,   \* SUBSET Files: files already processed
  cur,         \* Files \cup {"none"}: file currently being processed
  stage,       \* "idle" | "read_ok" | "transform_ok" | "done"
  inp_alloc,   \* BOOLEAN: `inp` buffer allocated
  res_alloc,   \* BOOLEAN: `res` buffer allocated
  rc           \* {0, 1}: process exit status

vars == <<keep, to_stdout, src_present, dst_valid, processed, cur, stage, inp_alloc, res_alloc, rc>>

TypeOK ==
  /\ keep \in BOOLEAN
  /\ to_stdout \in BOOLEAN
  /\ src_present \in [Files -> BOOLEAN]
  /\ dst_valid \in [Files -> BOOLEAN]
  /\ processed \subseteq Files
  /\ cur \in (Files \cup {"none"})
  /\ stage \in {"idle", "read_ok", "transform_ok", "done"}
  /\ inp_alloc \in BOOLEAN
  /\ res_alloc \in BOOLEAN
  /\ rc \in {0, 1}

Init ==
  /\ keep \in BOOLEAN
  /\ to_stdout \in BOOLEAN
  /\ src_present = [f \in Files |-> TRUE]
  /\ dst_valid = [f \in Files |-> FALSE]
  /\ processed = {}
  /\ cur = "none"
  /\ stage = "idle"
  /\ inp_alloc = FALSE
  /\ res_alloc = FALSE
  /\ rc = 0

\* `buf_read_file(f)` succeeds (`src/native_archive.tek:827`, `src/native_zstd.tek:1521`).
ReadOk(f) ==
  /\ stage = "idle"
  /\ f \in (Files \ processed)
  /\ cur' = f
  /\ inp_alloc' = TRUE
  /\ stage' = "read_ok"
  /\ UNCHANGED <<keep, to_stdout, src_present, dst_valid, processed, res_alloc, rc>>

\* `buf_read_file(f) == 0` -> sets `rc = 1`, skips file without deleting source.
ReadFail(f) ==
  /\ stage = "idle"
  /\ f \in (Files \ processed)
  /\ rc' = 1
  /\ processed' = processed \cup {f}
  /\ UNCHANGED <<keep, to_stdout, src_present, dst_valid, cur, stage, inp_alloc, res_alloc>>

\* Compress or decompress succeeds (`res != 0`) and frees `inp` (`src/native_archive.tek:845`).
TransformOk ==
  /\ stage = "read_ok"
  /\ inp_alloc' = FALSE
  /\ res_alloc' = TRUE
  /\ stage' = "transform_ok"
  /\ UNCHANGED <<keep, to_stdout, src_present, dst_valid, processed, cur, rc>>

\* Invalid or oversized stream (`res == 0`) -> frees `inp`, sets `rc = 1`, preserves source
\* (`src/native_archive.tek:836-841`, `src/native_zstd.tek:1530-1535`).
TransformFail ==
  /\ stage = "read_ok"
  /\ inp_alloc' = FALSE
  /\ rc' = 1
  /\ processed' = processed \cup {cur}
  /\ cur' = "none"
  /\ stage' = "idle"
  /\ UNCHANGED <<keep, to_stdout, src_present, dst_valid, res_alloc>>

\* `to_stdout == 1` -> writes `res` to stdout, frees `res`, never deletes source.
WriteStdout ==
  /\ stage = "transform_ok"
  /\ to_stdout
  /\ res_alloc' = FALSE
  /\ processed' = processed \cup {cur}
  /\ cur' = "none"
  /\ stage' = "idle"
  /\ UNCHANGED <<keep, to_stdout, src_present, dst_valid, inp_alloc, rc>>

\* `buf_write_file(out_p, res) == 1` -> records valid output, deletes source only if `keep == 0`, frees `res`
\* (`src/native_archive.tek:853-868`, `src/native_zstd.tek:1547-1562`).
WriteFileOk ==
  /\ stage = "transform_ok"
  /\ ~to_stdout
  /\ dst_valid' = [dst_valid EXCEPT ![cur] = TRUE]
  /\ src_present' = IF keep THEN src_present ELSE [src_present EXCEPT ![cur] = FALSE]
  /\ res_alloc' = FALSE
  /\ processed' = processed \cup {cur}
  /\ cur' = "none"
  /\ stage' = "idle"
  /\ UNCHANGED <<keep, to_stdout, inp_alloc, rc>>

\* `buf_write_file(out_p, res) == 0` -> sets `rc = 1`, frees `res`, preserves source unless buggy mutation enabled.
WriteFileFail ==
  /\ stage = "transform_ok"
  /\ ~to_stdout
  /\ rc' = 1
  /\ src_present' =
       IF DeleteBeforeWriteCheck /\ ~keep
       THEN [src_present EXCEPT ![cur] = FALSE]
       ELSE src_present
  /\ res_alloc' = FALSE
  /\ processed' = processed \cup {cur}
  /\ cur' = "none"
  /\ stage' = "idle"
  /\ UNCHANGED <<keep, to_stdout, dst_valid, inp_alloc>>

\* All files processed -> function returns `rc`.
FinishAll ==
  /\ stage = "idle"
  /\ processed = Files
  /\ stage' = "done"
  /\ UNCHANGED <<keep, to_stdout, src_present, dst_valid, processed, cur, inp_alloc, res_alloc, rc>>

Next ==
  \/ \E f \in Files : ReadOk(f) \/ ReadFail(f)
  \/ TransformOk
  \/ TransformFail
  \/ WriteStdout
  \/ WriteFileOk
  \/ WriteFileFail
  \/ FinishAll

Spec == Init /\ [][Next]_vars

\* Safety promise 1: no input file is ever lost — either original source or valid output is intact on disk.
NoDataLoss ==
  \A f \in Files : src_present[f] \/ dst_valid[f]

\* Safety promise 2: `--keep` or `--stdout` NEVER removes any source file.
KeepOrStdoutPreservesSource ==
  (keep \/ to_stdout) => (\A f \in Files : src_present[f])

\* Safety promise 3: buffers are always freed between iterations and on completion.
NoBufferLeakWhenIdleOrDone ==
  (stage \in {"idle", "done"}) => (~inp_alloc /\ ~res_alloc)

====
