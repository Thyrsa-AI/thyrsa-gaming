# context/

Session-to-session memory. An AI session ends; the next one starts here.

- `IN-FLIGHT.md`: the living handoff. Newest entry on top. Every entry has Goal, State, Next, Paths, Proof (seen vs reported), Lanes, Open items. `python3 tools/handoff_check.py` validates the top entry.
- `RESUME.md`: one short paragraph a brand-new session can act on, plus the line to paste to start it.
- `archive/`: older IN-FLIGHT entries. When `IN-FLIGHT.md` grows past about ten entries, move the oldest ones here (one file per month). Never delete them.

Write a handoff when the context is getting large **and nothing is running**.
