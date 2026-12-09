# JSON key order makes the same value look like a change

## Problem

Live config keeps a history: every change stores the value before and after, and a change can be reverted. Sending a config key again with exactly the same value should do nothing: no history row, no new version, no changed ETag for the games that poll.

For JSON values it did not do nothing. The sender sent `{"min": 2, "max": 8}`. The database stored it in a binary JSON column, which does not keep key order, and handed back `{"max": 8, "min": 2}`. Compared as text, the stored value and the incoming value differed, so the same value looked like a change every time it was sent.

## What we ruled out

- **The sender.** It sent the same value both times; the difference appeared only after the round trip through the database.
- **Storing JSON as plain text to keep the order.** Then the database cannot query inside the value, and the next code path that rebuilds the object reorders it anyway.

## Fix

Compare JSON values in a **canonical form**: serialise with every object's keys sorted, recursively, and compare that text.

```python
import json
def canonical(v):
    return json.dumps(v, sort_keys=True, separators=(",", ":"), ensure_ascii=False)

def same(a, b):
    return canonical(a) == canonical(b)
```

- **Key order is not meaning; list order is.** Sort object keys, never list items: `[1, 2]` and `[2, 1]` are different values (override order decides which override wins).
- **Use the same canonical text for the ETag.** Then "nothing changed" is one definition, used for the history, the version counter and the cache.
- In a language without a sorting serialiser, write the ten-line recursive version; do not reach for a string replace.

## How we proved it

- `tests/test_studio.py`: `same` holds for two nested objects that differ only in key order and fails for two lists in different order.
- Over HTTP against the reference server: the same key is posted twice with its fields in a different order. The second answer is `"changed": []` and the history holds one row for it.
