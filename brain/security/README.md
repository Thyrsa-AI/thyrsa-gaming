# security/

Rules for keeping secrets and private details out of git. Full guide: `docs/07-security.md`.

## Never in git

- Keys, tokens, passwords, private keys, dotenv (environment) files.
- `journal.db` (it holds requests and history).
- Real names and contact details of people you work with; hostnames, IP addresses, usernames, absolute paths.
- Large binaries and assets you may not publish.

This folder holds **rules only**. Never put a key, a password or a denylist in it.

## Key handling

- Each key lives in its own file **outside** the repo, readable only by you (`chmod 600`), e.g. `~/.config/<your-tool>/token`.
- Processes read the key at start-up from that file or from an environment variable (`$THYRSA_TOKEN`). Nothing prints or logs it.
- The Unity journal client reads `THYRSA_API` and `THYRSA_TOKEN` from the environment at run time; nothing is saved in the project.
- Rotate a key at once if it may have been seen: in a screenshot, a log, a commit, a chat.

## Checks

- `tools/leak_check.sh` before every commit (`tools/install_hooks.sh` makes it automatic).
- A private denylist of your own names and hostnames, kept outside the repo (`$THYRSA_DENYLIST`).
- Review the file list by eye before the first push of any new repo.
