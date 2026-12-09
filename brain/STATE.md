# State

Active project: **dune-runner** (see `projects/dune-runner/STATE.md` for its full NOW block)

Keep this file short. It answers one question for a new session: what are we doing right now?

## NOW

- **Goal:** <one sentence: what the current push is for>
- **Current state:** <what works, what does not, in two or three lines>
- **Last build:** <version, date, result; SEEN or REPORTED>
- **Scores:** <piece: average (all seen? yes/no)> - details in `projects/<game>/PLAN-9.5.md`
- **Next action:** <the single next step>
- **Waiting on the person:** <decisions or picks needed, or "nothing">

## Example (Dune Runner)

- **Goal:** Day/night cycle at 9.5 on every axis.
- **Current state:** Smooth dusk blend in (slider `sky/duskBlend`). Noon still a little harsh.
- **Last build:** 0.4.2, 2026-12-09, built OK (REPORTED by the log); check shots and time-lapse SEEN.
- **Scores:** sky 8.6 (all seen: yes)
- **Next action:** Twilight glow band behind slider `sky/glowBand`, rebuild, re-run the time-lapse.
- **Waiting on the person:** Pick A or B on the dusk colour sheet (`projects/dune-runner/concepts/README.md`).
