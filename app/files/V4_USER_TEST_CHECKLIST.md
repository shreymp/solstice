# CloudProbe v4: real-user test checklist (prepared, NOT run)

No user has tested v4. Every box below is empty on purpose. Do not fill any of it from the agent's own reading of the app.

## Before the session
- [ ] Serve the app locally (`python3 serve.py`) and open `#/study`.
- [ ] Pick a viewer who has not seen CloudProbe. Record their role (operator, student, other) and how much solar experience they have.
- [ ] Get permission to take notes. Write the viewer's words down; do not paraphrase.

## Tasks (ask the viewer to think aloud)
1. Open the Maryland case. **Before revealing**, ask: "Is this alert fixed?" Write the answer and the reason.
2. Reveal the retest. Ask what changed their mind, if anything.
3. Press the scramble button. Ask what they think it shows.
4. Open the Georgia miss. Ask: "Why can two good days not exclude a random restart?"
5. Open `#/study`. Ask them to find: (a) what the control is, (b) how many repeat stops the app accepts per 100, (c) what has not been tested.
6. Give one case they have not seen. Ask them to choose the next action and say what remains unknown.

## Record
| Item | Viewer's answer | Observed mistake | What we changed |
|---|---|---|---|
| Decision before reveal | | | |
| Reason for decision | | | |
| Explained scramble | | | |
| Explained Georgia miss | | | |
| Found the limits on `#/study` | | | |
| Next action on unseen case | | | |
| What remains unknown (their words) | | | |

## After
- [ ] Revise **one** part of the demo from what was seen. Write what and why in `PROGRESS.md`.
- [ ] Do not describe this as validation unless at least several independent viewers have done it. One viewer is a pilot.
- [ ] A human closes every alert. If a viewer thinks the app closes alerts by itself, that is a defect to fix.
