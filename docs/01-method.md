# 1. The method

This is the whole workflow in one page. The other docs fill in the details.

## Who does what

- **The human directs and judges.** They say what they want, pick between concepts, and decide when a piece is good enough. They are the only one who can approve a one-way change.
- **The AI conducts.** A strong model (for example Claude in Claude Code) plans, writes the hard code, reviews other workers' output, runs the build loop and reports honestly.
- **Cheaper workers do the bulk work.** Batch asset scripts, first drafts of boilerplate, frame-by-frame review, renaming hundreds of files. The conductor checks their output before it counts.

Write down which worker gets which kind of job, and the budget for each, in `brain/runbooks/MODEL-LANES.md`.

## The loop

1. **Log the request word for word** in the journal. The quote is what the result is judged against.
2. **Search the journal** for the area: open issues, rejected causes, lessons. Do not repeat a ruled-out fix.
3. **Say what "done" means** and which check proves it (a screenshot of a pose, a pop test, a frame-time number).
4. **Concepts first** if the answer is visual or open: 2 to 4 options as pictures. The person picks one. Build only the pick.
5. **Make a restore point** (`tools/restore_point.sh save 0.4.2 "dusk blend"`).
6. **Build the change behind a named slider**, so the old behaviour is one value away.
7. **Run the one build script.** It refuses to build on compile errors and pulls the real error lines into a file and the journal.
8. **Look at the result.** Check shots, time-lapse, pop test, play it. Record evidence as `seen`, `reported` or `failed`.
9. **Score the piece** on its axes and write the next step for each axis.
10. **Repeat** until every axis is at 9.5, or the person says stop.

## Concepts first

Building the wrong thing well is the most expensive mistake. For a sky, a building or a menu, render 2 to 4 options side by side on one sheet. Label them A, B, C. The person picks. Note the pick in `brain/projects/<game>/concepts/README.md`. Do not blend options and do not add a surprise extra.

## One build script

Every build goes through the same script (`tools/unity_build.sh`). Nobody builds by hand "just this once". The script owns the compile gate, the lock, error extraction, the build stamp and the journal entry. If the build process changes, the script changes.

## Evidence: seen vs reported

- **Seen**: you opened the screenshot, watched the video, read the row, played the build.
- **Reported**: a log line, an exit code, a worker's summary, "Build succeeded".
- **Failed**: you looked and it was wrong.

A green exit code is reported evidence. It does not close a check. Every report and every handoff splits the two.

## Rejected causes

When you rule out a cause, write it in the issue's `rejected` field straight away: "not the bounds: drew a debug box, it is correct". The next session (or the next model) searches the journal, sees it, and does not spend an hour on it again.

## Revertible changes

- A restore point before each build (git commit + tag over the project paths).
- New behaviour behind a named slider: `Tune.T("sky", "duskBlend", "0 = old switch, 1 = smooth blend", 1, 0, 1)`. Reverting is setting the value back.
- No one-way change to chase a score. If it cannot be undone, the human confirms it first.

## Handoffs between AI sessions

Long sessions get slow and forgetful as the context fills up. When that happens:

1. Wait until nothing is running: no build, no render, no worker job.
2. Write a new entry at the top of `brain/context/IN-FLIGHT.md`: Goal, State, Next, Paths, Proof (seen vs reported), Lanes, Open items.
3. Update `brain/context/RESUME.md` with the one paragraph a new session needs.
4. Run `python3 tools/handoff_check.py` until it exits 0. It checks every field is filled and every listed path exists.
5. Start the new session with "Read brain/START-HERE.md".

Do not hand off in the middle of a build. The new session cannot see the old one's running processes.
