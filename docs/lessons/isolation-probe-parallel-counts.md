# An isolation probe that breaks when probes run in parallel

## Problem

Another isolation check asked: "can a write from tenant A change tenant B's rows?". It recorded a snapshot of B's state, attempted the write as A, and compared. For speed, the probe ran several workers at once, one per tenant.

It reported that writes from several tenants, including signed-out ones, had changed another tenant's rows. Not one line said a write had been *accepted*: every attempted write had been refused. Only the before-and-after comparison disagreed.

The snapshot was **table-wide counts** for tenant B. And the other workers were, at that moment, planting and removing their own probe rows in that same tenant B as part of their own checks. Worker 1 counted, worker 3 planted a row, worker 1 counted again and blamed its own refused write.

## What we ruled out

- **A real cross-tenant write.** No line of the report said a write was accepted, and afterwards the database held none of the values the probes had tried to write and none of their probe rows.
- **Leftover rows from the probes.** The tables the probes wrote to were clean afterwards.

## Fix

A probe may only assert on **rows it owns**.

- **Assert on the specific row, by id.** Plant one row in B, remember its id and its content, attempt the write as A, then read that one row back. Other workers cannot touch it because they do not know its id.
- **Namespace what each worker plants** with the worker's own token, and count only rows carrying that token if a count is really needed.
- **Assert on the answer first.** "The write was refused" is the primary evidence. The state comparison is the second check, not the only one.
- If a check truly needs a table-wide view, it does not run in parallel with anything that writes to that table.

```python
mine = plant(tenant_b, token=worker_token)            # this worker's own row
answer = attempt_write(as_tenant=tenant_a, target=mine.id)
assert answer.status in (403, 404)                    # refused
assert read(tenant_b, mine.id) == mine                # and this exact row is untouched
```

## How we proved it

- Reading the report against the probe's code: the failing lines came only from the before-and-after comparison, the comparison used tenant-wide counts, and several workers were writing their own probe rows into that tenant at the same time.
- Reading the database afterwards: nothing a probe tried to write was there.
- The bar for the corrected probe is the same as for any probe: the same result with one worker and with many, and a deliberate hole in a test copy must be reported with a line that names an accepted write.
