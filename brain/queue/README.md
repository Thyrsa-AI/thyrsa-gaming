# queue/

Sorted work waiting its turn. One file per item, numbered so the order is clear: `001-twilight-glow-band.md`, `002-palm-sway.md`.

Each item says:

- **Request:** the journal request id(s) and the quote.
- **Done means:** the check that proves it.
- **Lane:** who does it (see `../runbooks/MODEL-LANES.md`).
- **Status:** queued / in progress / done (build version) / dropped (why).

When an item is done, mark its status and leave the file; do not delete it. The conductor takes the lowest-numbered queued item unless the person says otherwise.
