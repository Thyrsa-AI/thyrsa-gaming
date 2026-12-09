# Security

## Reporting a problem

If you find a secret, a private detail, or a security bug in this repo or its tools:

- Open a GitHub security advisory on this repository ("Security" tab, "Report a vulnerability"). Please do not open a public issue for it.
- Say which file and line, and what you think the risk is. Do not paste the secret itself.
- We aim to reply within a week. A leaked key is rotated first and removed from history second.

## What this repo never contains

- API keys, tokens, passwords, private keys or dotenv (environment) files.
- Real people's names, email addresses, client or company names, hostnames, IP addresses or absolute paths from anyone's machine.
- Game assets: models, textures, audio, `.blend`, `.fbx`, archives or databases (including `journal.db`).
- Material from existing commercial games or franchises. Examples use a made-up game, "Dune Runner".

## How that is enforced

- `tools/leak_check.sh` runs three checks and refuses to say CLEAN if any fails:
  1. **gitleaks** scans the working tree (and history, once there is one) for keys and tokens.
  2. **A private denylist** of names, hostnames and paths, one regex per line, kept **outside** the repo (default `~/.config/thyrsa-public/denylist.txt`, or `$THYRSA_DENYLIST`). The list itself is private, so it never ships.
  3. **Size and type**: no file over 5 MB, no 3D models, archives, databases or env files.
- `tools/install_hooks.sh` makes the leak check run before every commit and every push in your clone.
- CI (`.github/workflows/leak-check.yml`) runs gitleaks over the full history and the tests on every push and pull request.

## Keys

- Keys live in files **outside** the repo (for example `~/.config/<your-tool>/token`) and are read into the process at start-up, or passed as environment variables such as `$THYRSA_TOKEN`.
- They are never printed, never logged, never written to the journal and never committed.
- The HTTP API refuses to start without a token of 24+ characters and listens on localhost by default.
- The Unity journal client reads `THYRSA_API` and `THYRSA_TOKEN` from the environment at run time. Nothing is stored in the Unity project.

If a key ever lands in a commit: rotate it first, then rewrite history. Treat the old key as public from the moment it was pushed.
