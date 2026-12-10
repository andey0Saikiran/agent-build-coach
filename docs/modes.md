---
layout: page
title: Modes
---

# Modes

| Mode | Clock | Coach role | Use it for |
|---|---|---|---|
| guided | none | Teacher: one beat at a time, explains why | Your first case |
| paced | minute markers and the three gates | Teacher with a clock | Second and third case |
| drill | 60 minutes | Interviewer: answers client questions, no hints | Rehearsal |

## Guided

Each message has a position line (for example `Step 2 of 6 · Spec · beat 12 of 37`), one thing to do, and a closing line. The coach asks before it tells and reads your build before it says anything about it.

## Paced

The same beats, with the minute and the next gate in the position line. After the third gate the line reads `gates done`.

## Drill

The coach is the interviewer. It gives you the brief, answers your questions the way the client would, throws one curveball, and does not help with the build. After the hour it scores you against a hidden rubric (bundled cases have one) and debriefs. The rubric is only loaded for the debrief.

Mode names and clock actions in the web UI: `POST /api/sessions` with `mode`, and `clock` with `start` or `gate`. See [web UI](web-ui.md).
