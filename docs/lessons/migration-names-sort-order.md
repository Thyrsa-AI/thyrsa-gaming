# Migration names must sort after everything already applied

## Problem

Database migrations here are files applied in name order, and a runner refuses a migration whose name sorts **before** one that is already applied (applying it late could change what an earlier one meant).

A branch carried a new migration named for "the next free slot" at the time the branch was cut. By the time it was ready to ship, a teammate had shipped a migration with a later name the same evening. Ours now sorted before theirs. The deploy refused it. We renamed it, and before that rename shipped, it happened again.

A second, smaller trap sat in the tests: one test asserted that the list of migrations **ended with** its own file. It passed until the next migration was added by anyone.

## What we ruled out

- **A problem in the migration's SQL.** The refusal was about the name's position, before any statement ran.
- **Reordering what was already applied.** Never an option: applied names are history.
- **Relaxing the runner's ordering rule.** The rule is what guarantees every database has run the same steps in the same order.

## Fix

- **Name a migration at merge time, not at branch time.** The name is the last thing to settle, against the main branch as it is *now*.
- **Check order after every merge from main,** not only at the start. One script: list the names already on the main branch, fail if any new file sorts at or before the newest of them.
- **Use names that are hard to collide:** a full timestamp to the second, not a date plus a counter someone has to pick.
- **Tests assert "includes", never "ends with".** A test about your own migration must stay true after the next person adds theirs.

```bash
newest_applied=$(git ls-tree --name-only origin/main migrations/ | sort | tail -1)
for f in $(git diff --name-only --diff-filter=A origin/main -- migrations/); do
  [[ "$f" > "$newest_applied" ]] || { echo "ORDER: $f sorts before $newest_applied"; exit 1; }
done
```

## How we proved it

- The order check fails on the branch with the old name and passes after the rename. It runs after every merge from the main branch, before anything touches a database.
- After the final rename the migration applied in order.
- The "ends with" test was changed to "includes", which is true no matter what is added after it.
