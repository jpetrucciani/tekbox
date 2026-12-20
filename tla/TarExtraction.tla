---- MODULE TarExtraction ----
\* Models hardened POSIX `tar -x` extraction confinement in `src/native_archive.tek`:
\*   - `tar_sanitize_rel` (lines 942-961): strips leading `./`, rejects absolute paths and `..`
\*   - `tar_parent_confined` (lines 917-940): walks ancestor directories and checks `fs_realpath`
\*   - `tek_tar` extract loop (lines 1169-1314): checks checksum/size, verifies parent realpath
\*     confinement before directory/symlink/file creation, unlinks any pre-existing symlink at
\*     `out_path` before writing a regular file, and frees `tar_buf` on every exit path.

EXTENDS Naturals

CONSTANTS
  UseSanitize,              \* TRUE in code: `tar_sanitize_rel` rejects `..` and leading `/`
  UseRealpathCheck,         \* TRUE in code: `tar_parent_confined` + `fs_realpath(parent)` guard
  UnlinkPreexistingSymlink, \* TRUE in code: `if fs_stat_is_symlink(out_path) == 1 { fs_remove(out_path) }`
  MaxEntries                \* Upper bound on archive entries processed

VARIABLES
  pc,                       \* "init" | "loop" | "done" | "aborted"
  tar_buf_alloc,            \* BOOLEAN: `tar_buf` currently allocated
  entries_done,             \* 0..MaxEntries
  sub_is_escape_link,       \* BOOLEAN: `root/sub` is a symlink pointing outside `root_real`
  f1_is_outside_symlink,    \* BOOLEAN: `root/f1` is a pre-existing symlink pointing outside `root_real`
  outside_written           \* BOOLEAN: TRUE if any write landed outside `root_real`

vars == <<pc, tar_buf_alloc, entries_done, sub_is_escape_link, f1_is_outside_symlink, outside_written>>

TypeOK ==
  /\ pc \in {"init", "loop", "done", "aborted"}
  /\ tar_buf_alloc \in BOOLEAN
  /\ entries_done \in 0..MaxEntries
  /\ sub_is_escape_link \in BOOLEAN
  /\ f1_is_outside_symlink \in BOOLEAN
  /\ outside_written \in BOOLEAN

\* Extraction target directory may already contain arbitrary pre-existing symlinks.
Init ==
  /\ pc = "init"
  /\ tar_buf_alloc = FALSE
  /\ entries_done = 0
  /\ sub_is_escape_link \in BOOLEAN
  /\ f1_is_outside_symlink \in BOOLEAN
  /\ outside_written = FALSE

\* `tek_tar` (src/native_archive.tek:1140-1168): open archive and resolve `root_real`.
OpenArchive ==
  /\ pc = "init"
  /\ pc' = "loop"
  /\ tar_buf_alloc' = TRUE
  /\ UNCHANGED <<entries_done, sub_is_escape_link, f1_is_outside_symlink, outside_written>>

\* Safe regular file `safe.txt` inside `root_real` (src/native_archive.tek:1280-1308).
ExtractSafeRegular ==
  /\ pc = "loop"
  /\ entries_done < MaxEntries
  /\ entries_done' = entries_done + 1
  /\ UNCHANGED <<pc, tar_buf_alloc, sub_is_escape_link, f1_is_outside_symlink, outside_written>>

\* ZipSlip / absolute path entry `../escape.txt` or `/etc/pwn` (src/native_archive.tek:1236-1241).
ExtractTraversalEntry ==
  /\ pc = "loop"
  /\ entries_done < MaxEntries
  /\ IF UseSanitize
     THEN /\ pc' = "aborted"
          /\ tar_buf_alloc' = FALSE
          /\ UNCHANGED <<entries_done, sub_is_escape_link, f1_is_outside_symlink, outside_written>>
     ELSE /\ outside_written' = TRUE
          /\ entries_done' = entries_done + 1
          /\ UNCHANGED <<pc, tar_buf_alloc, sub_is_escape_link, f1_is_outside_symlink>>

\* Regular file `sub/file.txt` where `sub` may be a symlink escaping `root_real`
\* (src/native_archive.tek:1281-1296).
ExtractUnderSub ==
  /\ pc = "loop"
  /\ entries_done < MaxEntries
  /\ IF sub_is_escape_link /\ UseRealpathCheck
     THEN /\ pc' = "aborted"
          /\ tar_buf_alloc' = FALSE
          /\ UNCHANGED <<entries_done, sub_is_escape_link, f1_is_outside_symlink, outside_written>>
     ELSE /\ outside_written' = (outside_written \/ sub_is_escape_link)
          /\ entries_done' = entries_done + 1
          /\ UNCHANGED <<pc, tar_buf_alloc, sub_is_escape_link, f1_is_outside_symlink>>

\* Regular file `f1` targeting a path where a pre-existing symlink may point outside `root_real`
\* (src/native_archive.tek:1297-1304).
ExtractRegularOverF1 ==
  /\ pc = "loop"
  /\ entries_done < MaxEntries
  /\ IF f1_is_outside_symlink
     THEN IF UnlinkPreexistingSymlink
          THEN /\ f1_is_outside_symlink' = FALSE
               /\ entries_done' = entries_done + 1
               /\ UNCHANGED <<pc, tar_buf_alloc, sub_is_escape_link, outside_written>>
          ELSE /\ outside_written' = TRUE
               /\ entries_done' = entries_done + 1
               /\ UNCHANGED <<pc, tar_buf_alloc, sub_is_escape_link, f1_is_outside_symlink>>
     ELSE /\ entries_done' = entries_done + 1
          /\ UNCHANGED <<pc, tar_buf_alloc, sub_is_escape_link, f1_is_outside_symlink, outside_written>>

\* Malicious symlink entry (`tflag == 50`) targeting `/outside` or `../outside`
\* (src/native_archive.tek:1256-1262).
ExtractUnsafeSymlink ==
  /\ pc = "loop"
  /\ entries_done < MaxEntries
  /\ pc' = "aborted"
  /\ tar_buf_alloc' = FALSE
  /\ UNCHANGED <<entries_done, sub_is_escape_link, f1_is_outside_symlink, outside_written>>

\* Safe relative symlink entry (`tflag == 50`) inside `root_real` (src/native_archive.tek:1263-1279).
ExtractSafeSymlink ==
  /\ pc = "loop"
  /\ entries_done < MaxEntries
  /\ IF sub_is_escape_link /\ UseRealpathCheck
     THEN /\ pc' = "aborted"
          /\ tar_buf_alloc' = FALSE
          /\ UNCHANGED <<entries_done, sub_is_escape_link, f1_is_outside_symlink, outside_written>>
     ELSE /\ outside_written' = (outside_written \/ sub_is_escape_link)
          /\ entries_done' = entries_done + 1
          /\ UNCHANGED <<pc, tar_buf_alloc, sub_is_escape_link, f1_is_outside_symlink>>

\* All-zero EOF block or end of archive (src/native_archive.tek:1182-1184, 1311-1313).
FinishArchive ==
  /\ pc = "loop"
  /\ pc' = "done"
  /\ tar_buf_alloc' = FALSE
  /\ UNCHANGED <<entries_done, sub_is_escape_link, f1_is_outside_symlink, outside_written>>

Next ==
  \/ OpenArchive
  \/ ExtractSafeRegular
  \/ ExtractTraversalEntry
  \/ ExtractUnderSub
  \/ ExtractRegularOverF1
  \/ ExtractUnsafeSymlink
  \/ ExtractSafeSymlink
  \/ FinishArchive

Spec == Init /\ [][Next]_vars

\* Safety promise 1: extraction NEVER writes bytes or links outside `root_real`.
NoOutsideWrite == ~outside_written

\* Safety promise 2: `tar_buf` is freed on every terminal path (normal completion or error abort).
NoBufferLeakOnExit == (pc \in {"done", "aborted"}) => ~tar_buf_alloc

====
