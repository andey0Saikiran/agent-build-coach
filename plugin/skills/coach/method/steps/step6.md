# Step 6 · Close

The one rule: what works, what I assumed, what production needs. In a round: minutes 55 to 60. Ends with five lines, a spoken close, one question back.

## Beat 33 · The close prompt

In the BUILD pane, send:

```text
Compare what we built with SPEC.md and problem.md: what's covered, what's missing, what's risky. Five lines. Then update the acceptance table in SPEC.md with the results. Change no code.
```

Say aloud: "I stop building here. I'd rather show you what stands than start something I can't finish."
You check: five lines came back; `git status --short` lists `SPEC.md` as the only spec or code file changed (saved calls do not count); its acceptance table has a result in every row. If the answer names nothing missing or risky, the learner asks: "What are the two weakest points? Two lines."

## Beat 34 · The learner says the close

THINK. Ask the learner to type the close as they would say it, in three parts: what works (with their own count), what I assumed and would confirm with you (three things from the Assumptions part of their spec), what production needs. Reply as `Interviewer:` in one line. Then, as the coach: two things that match the reference, each with its evidence, one thing to sharpen, and the reference for comparison. The reference close, from the case notes: {reference_close} If the case has none, give this shape and label it "my reading, not an answer key":
- What works: "{agent_name} verifies, answers, changes data only after a read-back and a yes, and hands over with one reason. [N of N] scenarios pass as simulated calls, graded in code. Wording and tone are not checked by code. I read one call for that."
- What I assumed: "Three things I would confirm with you: [three from the spec's Assumptions]."
- What production needs: "The real {channel} layer, the real backend in place of data in memory, monitoring of live conversations, and many more scenarios taken from real calls and run several times. [N] scenarios run once are an acceptance check. A benchmark needs far more."

## Beat 35 · One question back, and the trail

Say aloud: "How close is this to how you test an agent before it goes live?" In the BUILD pane, send:

```text
Commit with the message "Step 6: close". Then show me git log --oneline.
```

Teach: the list of commits is the order of work, and it is the file trail from `core.md`.

## Beat 36 · From memory

THINK. Ask the learner to type, without looking: the six steps (understand, spec, build small, prove it, fix one, close), the three gates, the file trail. Check against `core.md` and correct only what is wrong. Step 0, set the stage, is a correct extra if they name it.

## Beat 37 · What changes in the next build

Five lines: another client and other rules, so the six gaps find other questions and the prompts stay the same. If the brief brings its own test scenarios, they are the acceptance table. Claude writes other file and function names, so look for the same facts. Every number and name said aloud was {agent_name}'s. And with a clock, the three gates matter. Say how long this build took if you know it (from commit times or the recorded gate minutes). Say what a drill needs: 60 minutes on the clock, plus the setup before it and the debrief after it. Ask, as the last line: "A timed drill on a new case now, or after a break?" Do not push either way: both are sound, and the choice is the learner's. When they have answered, say how a drill starts: a new coach session, mode drill, a case they have not built (pick one from the list, or generate one with the new-case skill).
