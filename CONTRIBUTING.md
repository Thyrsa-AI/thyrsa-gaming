# Contributing to Thyrsa Gaming

Thanks for helping. This project grows from real production use, so the best contributions come with evidence.

## Where to start

- **New here?** Pick an issue labelled [`good first issue`](https://github.com/Thyrsa-AI/thyrsa-gaming/issues?q=is%3Aissue+is%3Aopen+label%3A%22good+first+issue%22). Each one has acceptance criteria.
- **Have a production war story?** Lessons are the most valued contribution. Follow *Problem / What we ruled out / Fix / How to prove it*.
- **Want to build something bigger?** Comment on a `roadmap` issue first so we can plan it together.

## Ground rules

1. **Open an issue first** for anything bigger than a typo, so we can agree on the direction before you build.
2. **Keep it general.** Examples use the made-up game *Dune Runner*. No real game IP, client data, names, hostnames or keys.
3. **Prove it.** Say what you saw (a test run, a screenshot, a log line you read) separately from what you expect.
4. **No one-way changes.** The journal has no delete, on purpose; please keep it that way.

## Before you open a pull request

```bash
python -m unittest discover -s tests      # all tests pass
tools/install_hooks.sh                    # once per clone
tools/leak_check.sh                       # must print: leak_check: CLEAN
```

- Python: standard library first; new dependencies need a reason in the PR.
- C#: Unity 6 APIs, namespace `Thyrsa.Gaming`, no editor code in `Runtime/`.
- Docs: short, concrete sentences. A lesson follows *Problem / What we ruled out / Fix / How to prove it*.

## Commit messages

Imperative and specific: `journal: add scores average for one build`, not `updates`.

## Licence

By contributing you agree your work is released under the [MIT licence](LICENSE).
