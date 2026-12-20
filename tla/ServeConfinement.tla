---- MODULE ServeConfinement ----
\* Models the hardened static HTTP/1.1 file server `tek_serve` in `src/native_net.tek` (lines 538-783):
\*   - Listener socket `lfd` and reusable `req_buf` lifecycle (bind -> accept loop -> free & close)
\*   - Per-request client socket `cfd` and `fdata` buffer cleanup on every branch
\*   - Method restriction (`GET`/`HEAD` only; others -> 405)
\*   - URL decode NUL rejection (`__BAD_NUL__` -> 400) and `..` traversal rejection (-> 403)
\*   - Fail-closed `fs_realpath` root confinement for files, clean-URL `.html`, and `404.html`
\*   - Graceful termination on `sys_shutdown_requested()` or `served == MaxReqs`

EXTENDS Naturals

CONSTANTS
  CheckRealpath, \* TRUE in code: `fs_realpath` prefix confinement under `root_real`
  CheckMethod,   \* TRUE in code: reject any method other than `GET` / `HEAD` with 405
  MaxReqs        \* Bounded `-n / --requests` limit

VARIABLES
  pc,                   \* "init" | "listening" | "accepted" | "streaming" | "closing" | "exited"
  lfd_open,             \* BOOLEAN: listening TCP socket open
  cfd_open,             \* BOOLEAN: active client TCP socket open
  req_buf_alloc,        \* BOOLEAN: 8 KiB reusable request buffer allocated
  fdata_alloc,          \* BOOLEAN: response file buffer allocated
  shutdown_req,         \* BOOLEAN: `sys_shutdown_requested()` triggered by SIGINT/SIGTERM
  served,               \* 0..MaxReqs: number of handled connections
  req_kind,             \* Current request classification
  last_status,          \* Last HTTP status code sent
  leaked_outside_bytes, \* BOOLEAN: TRUE if any file outside `root_real` was read/served
  served_write_method   \* BOOLEAN: TRUE if a non-GET/HEAD request served a file body

vars == <<pc, lfd_open, cfd_open, req_buf_alloc, fdata_alloc, shutdown_req,
          served, req_kind, last_status, leaked_outside_bytes, served_write_method>>

ReqKinds == {
  "none",
  "get_inside",
  "get_dotdot",
  "get_nul",
  "get_symlink_outside",
  "get_404_symlink_outside",
  "get_missing",
  "post_inside"
}

TypeOK ==
  /\ pc \in {"init", "listening", "accepted", "streaming", "closing", "exited"}
  /\ lfd_open \in BOOLEAN
  /\ cfd_open \in BOOLEAN
  /\ req_buf_alloc \in BOOLEAN
  /\ fdata_alloc \in BOOLEAN
  /\ shutdown_req \in BOOLEAN
  /\ served \in 0..MaxReqs
  /\ req_kind \in ReqKinds
  /\ last_status \in {0, 200, 400, 403, 404, 405}
  /\ leaked_outside_bytes \in BOOLEAN
  /\ served_write_method \in BOOLEAN

Init ==
  /\ pc = "init"
  /\ lfd_open = FALSE
  /\ cfd_open = FALSE
  /\ req_buf_alloc = FALSE
  /\ fdata_alloc = FALSE
  /\ shutdown_req = FALSE
  /\ served = 0
  /\ req_kind = "none"
  /\ last_status = 0
  /\ leaked_outside_bytes = FALSE
  /\ served_write_method = FALSE

\* `tek_serve` (src/native_net.tek:599-636): bind TCP listener and allocate `req_buf`.
BindListen ==
  /\ pc = "init"
  /\ pc' = "listening"
  /\ lfd_open' = TRUE
  /\ req_buf_alloc' = TRUE
  /\ UNCHANGED <<cfd_open, fdata_alloc, shutdown_req, served, req_kind,
                 last_status, leaked_outside_bytes, served_write_method>>

\* Asynchronous `SIGINT`/`SIGTERM` sets `sys_shutdown_requested() = 1`.
RequestShutdown ==
  /\ pc \in {"listening", "accepted", "streaming", "closing"}
  /\ ~shutdown_req
  /\ shutdown_req' = TRUE
  /\ UNCHANGED <<pc, lfd_open, cfd_open, req_buf_alloc, fdata_alloc,
                 served, req_kind, last_status, leaked_outside_bytes, served_write_method>>

\* `tek_serve` (src/native_net.tek:637-650): accept a client connection when loop guard holds.
AcceptRequest(kind) ==
  /\ pc = "listening"
  /\ ~shutdown_req
  /\ served < MaxReqs
  /\ kind \in (ReqKinds \ {"none"})
  /\ pc' = "accepted"
  /\ cfd_open' = TRUE
  /\ req_kind' = kind
  /\ UNCHANGED <<lfd_open, req_buf_alloc, fdata_alloc, shutdown_req,
                 served, last_status, leaked_outside_bytes, served_write_method>>

\* `tek_serve` (src/native_net.tek:664-766): validate method, URL decode, realpath confinement.
HandleRequest ==
  /\ pc = "accepted"
  /\ CASE req_kind = "post_inside" ->
       IF CheckMethod
       THEN /\ last_status' = 405
            /\ pc' = "closing"
            /\ UNCHANGED <<lfd_open, cfd_open, req_buf_alloc, fdata_alloc, shutdown_req,
                           served, req_kind, leaked_outside_bytes, served_write_method>>
       ELSE /\ last_status' = 200
            /\ fdata_alloc' = TRUE
            /\ served_write_method' = TRUE
            /\ pc' = "streaming"
            /\ UNCHANGED <<lfd_open, cfd_open, req_buf_alloc, shutdown_req,
                           served, req_kind, leaked_outside_bytes>>
     [] req_kind = "get_nul" ->
       /\ last_status' = 400
       /\ pc' = "closing"
       /\ UNCHANGED <<lfd_open, cfd_open, req_buf_alloc, fdata_alloc, shutdown_req,
                      served, req_kind, leaked_outside_bytes, served_write_method>>
     [] req_kind = "get_dotdot" ->
       /\ last_status' = 403
       /\ pc' = "closing"
       /\ UNCHANGED <<lfd_open, cfd_open, req_buf_alloc, fdata_alloc, shutdown_req,
                      served, req_kind, leaked_outside_bytes, served_write_method>>
     [] req_kind = "get_symlink_outside" ->
       IF CheckRealpath
       THEN /\ last_status' = 403
            /\ pc' = "closing"
            /\ UNCHANGED <<lfd_open, cfd_open, req_buf_alloc, fdata_alloc, shutdown_req,
                           served, req_kind, leaked_outside_bytes, served_write_method>>
       ELSE /\ last_status' = 200
            /\ fdata_alloc' = TRUE
            /\ leaked_outside_bytes' = TRUE
            /\ pc' = "streaming"
            /\ UNCHANGED <<lfd_open, cfd_open, req_buf_alloc, shutdown_req,
                           served, req_kind, served_write_method>>
     [] req_kind = "get_404_symlink_outside" ->
       IF CheckRealpath
       THEN /\ last_status' = 404
            /\ pc' = "closing"
            /\ UNCHANGED <<lfd_open, cfd_open, req_buf_alloc, fdata_alloc, shutdown_req,
                           served, req_kind, leaked_outside_bytes, served_write_method>>
       ELSE /\ last_status' = 404
            /\ leaked_outside_bytes' = TRUE
            /\ pc' = "closing"
            /\ UNCHANGED <<lfd_open, cfd_open, req_buf_alloc, fdata_alloc, shutdown_req,
                           served, req_kind, served_write_method>>
     [] req_kind = "get_missing" ->
       /\ last_status' = 404
       /\ pc' = "closing"
       /\ UNCHANGED <<lfd_open, cfd_open, req_buf_alloc, fdata_alloc, shutdown_req,
                      served, req_kind, leaked_outside_bytes, served_write_method>>
     [] req_kind = "get_inside" ->
       /\ last_status' = 200
       /\ fdata_alloc' = TRUE
       /\ pc' = "streaming"
       /\ UNCHANGED <<lfd_open, cfd_open, req_buf_alloc, shutdown_req,
                      served, req_kind, leaked_outside_bytes, served_write_method>>

\* `tek_serve` (src/native_net.tek:746-764): finish chunked write (or short write break) and free `fdata`.
FinishStreaming ==
  /\ pc = "streaming"
  /\ fdata_alloc' = FALSE
  /\ pc' = "closing"
  /\ UNCHANGED <<lfd_open, cfd_open, req_buf_alloc, shutdown_req, served,
                 req_kind, last_status, leaked_outside_bytes, served_write_method>>

\* `tek_serve` (src/native_net.tek:773-778): close `cfd`, log request, increment `served`.
CloseClient ==
  /\ pc = "closing"
  /\ cfd_open' = FALSE
  /\ served' = served + 1
  /\ req_kind' = "none"
  /\ pc' = "listening"
  /\ UNCHANGED <<lfd_open, req_buf_alloc, fdata_alloc, shutdown_req,
                 last_status, leaked_outside_bytes, served_write_method>>

\* `tek_serve` (src/native_net.tek:637, 780-782): exit loop when shutdown or `served == MaxReqs`.
ExitServer ==
  /\ pc = "listening"
  /\ (shutdown_req \/ served = MaxReqs)
  /\ req_buf_alloc' = FALSE
  /\ lfd_open' = FALSE
  /\ pc' = "exited"
  /\ UNCHANGED <<cfd_open, fdata_alloc, shutdown_req, served,
                 req_kind, last_status, leaked_outside_bytes, served_write_method>>

Next ==
  \/ BindListen
  \/ RequestShutdown
  \/ \E k \in (ReqKinds \ {"none"}) : AcceptRequest(k)
  \/ HandleRequest
  \/ FinishStreaming
  \/ CloseClient
  \/ ExitServer

\* Weak fairness on server progress steps (excluding external RequestShutdown).
FairProgress ==
  /\ WF_vars(HandleRequest)
  /\ WF_vars(FinishStreaming)
  /\ WF_vars(CloseClient)
  /\ WF_vars(ExitServer)

Spec == Init /\ [][Next]_vars /\ FairProgress

\* Safety invariants
NoOutsideFileServed == ~leaked_outside_bytes
NoWriteMethodServed == ~served_write_method
MaxReqsRespected == served <= MaxReqs
NoFdOrBufLeakOnExit ==
  (pc = "exited") => (~lfd_open /\ ~cfd_open /\ ~req_buf_alloc /\ ~fdata_alloc)

\* Liveness property: once shutdown is requested or MaxReqs reached, server eventually cleans up and exits.
EventuallyExitsOnShutdown ==
  (shutdown_req \/ served = MaxReqs) ~> (pc = "exited")

====
