# 7. Security

How to keep a public repo (this one, or one you make from your own project) free of anything private.

## What never goes public

- Keys, tokens, passwords, private keys, dotenv (environment) files.
- Names and contact details of real people, clients and companies you work with.
- Hostnames, IP addresses, usernames and absolute paths from your machines.
- Your journal (`journal.db`) and your real brain files. They hold requests, names and history.
- Game assets you do not have the right to publish, and anything from existing commercial games.
- Large binaries (models, textures, builds, archives).

## A private denylist, kept outside the repo

The words that would leak are specific to you: your name, your clients, your machine names, your private project names. Put one regex per line in a file **outside** the repo:

```
# ~/.config/thyrsa-public/denylist.txt  (never committed)
my-surname
my-client-studio
my-build-box\.local
/home/my-user
secret-project-codename
```

`tools/leak_check.sh` reads it (or `$THYRSA_DENYLIST`) and fails on any match in file names or contents. Because the list is private, it never ships, and nobody learns what you were hiding from the list itself.

If a line is a false positive (for example a `.gitignore` pattern), a human may add the marker `leak-ok` to that line after checking it.

## Hooks

```bash
tools/install_hooks.sh
```

This makes `leak_check.sh` run before every commit and every push in your clone. Maintainers set `THYRSA_REQUIRE_DENYLIST=1` so a missing denylist blocks instead of warning.

## CI scan

`.github/workflows/leak-check.yml` runs gitleaks over the full git history and runs the tests on every push and pull request. It catches what a local hook missed (for example a commit made with `--no-verify`).

## Before the first push

1. Run `tools/leak_check.sh` and read every line of output.
2. **Review the file list by eye**: `git ls-files` (or `find . -type f` before the first commit). Look for anything you did not mean to include: a stray screenshot, a local config, an export.
3. Open a few files at random and read them as a stranger would.
4. Only then push.

If something private is ever pushed: rotate any key at once, then rewrite history, and assume the old content is public.
