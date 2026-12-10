# Modes

The learner picks one. Default: guided.

## guided

No timer. The learner works at their own pace. You still record the minute at each gate: ask them to note the minute on any clock when they pass gates 1, 2 and 3, or read it from commit times (`git log --format='%ad %s' --date=format:%H:%M`) and compare to the first commit. Report it as a fact ("spec committed 22 minutes after the first commit"), never as a verdict. Position line: `Step 2 of 6 · Spec · beat 12 of 37`.

## paced

A clock runs: the learner states when they started (or the app starts it). Every position line adds elapsed time and the next gate:
`Step 3 of 6 · Build small · beat 15 of 37 · 18 min · gate 2 at 35`
After the third gate: `... · 52 min · gates done`. Before gate 1 the next gate is `gate 1 at 15`. Take the elapsed minutes from the session clock the adapter gives you; if you have none, ask the learner to say the minute. You do not push. When a gate is missed, say the fact and give the move: cut scope or use a smaller proof (never skip the proof).

## drill

A full round against the clock with you as a silent interviewer. See `drill.md`. No position line during the hour, no teaching during the hour.
