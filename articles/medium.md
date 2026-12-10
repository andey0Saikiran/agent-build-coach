# Learning to build an AI agent live, with an AI coach

*A step-by-step coach for building and testing an AI agent in one hour, and why I open-sourced it.*

I wanted a repeatable way to learn one skill: take a written brief from a client, start from an empty folder, and have a working, tested AI agent within an hour. Reading about it did not teach it, and practising alone did not either. So I built a coach with Claude Code, used it on case after case, and turned it into an open-source project. This is what the problem was and what helped.

## Why live agent building is hard

Building an agent is not the hard part. With a good model and a tool library you can get something talking in ten minutes. The hard part is the hour around it.

You have a brief with rules, a few data tables, and no list of test cases. Somebody is watching the clock. You have to decide what the agent does, what the code enforces, how you will know it works, and what you say when it does not. Most people I know fail in the same three ways.

First, they start building before they understand. The brief says "verify the caller", and twenty minutes later nobody knows what happens after the second failed attempt.

Second, they put every rule in the prompt. It works in the first conversation and breaks in the fifth, because a model can skip a sentence. A rule such as "a parcel can be rescheduled only once" belongs in a tool that refuses, not in a polite request.

Third, they never prove anything. They chat with the agent a few times, say "looks good", and run out of time. Nobody watching can tell that from luck, and neither can you.

Practising alone makes this worse. Nobody asks you the question you forgot to ask, and nobody reads your spec and says "this rule has no check".

## The six-step method

I settled on one flow and kept it fixed, because a method you have to re-decide each time does not survive pressure.

**0. Set the stage.** An empty folder, a short `CLAUDE.md` with working rules, and the brief saved as `problem.md`.

**1. Understand.** Read the brief, ask the client what it leaves open, and write the answers down. About eight minutes.

**2. Spec.** One `SPEC.md`: each rule marked *code* or *prompt*, each tool, and for each scenario the end state you expect. The first gate: agreed by minute 15.

**3. Build small.** Write the tools first and test them without the model. Then write the agent. The second gate: first live call by minute 35.

**4. Prove it.** A simulated user, played by a cheaper model, follows a script against the agent. Code reads the data and the handover and prints one pass or fail table. The third gate: first table by minute 50.

**5. Fix one.** Pick one red row. Do not fix them all.

**6. Close.** Say what works, what you did not prove, and what you would do next.

The one rule I rely on most is the split between code and prompt: *code only if the model can't skip it.* If skipping a rule would change the data or leak something, enforce it in code. If it is about tone or order, put it in the prompt.

The fix step has its own rules. Decide first whether the agent is wrong or the test is wrong. If the simulated user wandered off its script, fix the user's lines instead of rerunning until it passes. After you change a test, read the diff and ask what the test no longer checks. And show the check turning red on the bug before it turns green.

## What the coach does differently

The first version of my coach was a long document with the full answer. I read it, felt prepared, and was not. Reading an answer is not building one.

So the coach changed in three ways.

**One step at a time.** Each message has a position line, one thing to do, and a closing line such as "Type done when Claude has stopped." No lectures, and a word limit that a small linter enforces.

**It checks your work.** After each step it reads your build folder: the files, the git log, the diff. It does not take your word that the tools pass. When it says a check is red, it has looked.

**It asks before it tells.** Before it explains why a rule belongs in code, it asks you where you would put it. Before it shows a gap in your spec, it asks which rule you think has no check. When you are wrong, you find out in your own words, which is the part that sticks.

It has three modes. Guided has no clock. Paced adds the minutes and the three gates. In drill the coach goes quiet and plays the client: it answers questions the way the client would, adds one curveball, does not help, and scores you at the end against a rubric you have not seen.

## The case generator

Four cases were not enough. By the third run I knew the rules of the courier case by heart and I was practising memory, not the method. So I added a generator.

You give it a paragraph of requirements, or ask for a random case with a difficulty and a channel. It writes a full case pack: a brief with rules and data tables, a list of what the brief leaves open, scenarios, and a hidden rubric. A validator rejects specs that have no code rule, no never-break rule, or too few scenarios.

The random mode matters most. A fresh case is the closest thing to an unseen brief.

## Try it

It runs in two ways. As a Claude Code plugin: clone the repo, open Claude Code in it, and say "coach me". Or as a local web page that uses your own Anthropic API key.

- Repo: https://github.com/andey0Saikiran/agent-build-coach
- Docs: https://andey0saikiran.github.io/agent-build-coach/

Start with the first bundled case in guided mode. Do not start the clock until you can finish a case without it.

## What I learned

Four things stayed with me.

The method matters more than the agent. Almost any model builds a reasonable agent. The difference is whether you can say why each rule is where it is, and show it holds.

Tests that read data beat tests that read words. Once I graded end states in code, the table was something I could trust and discuss.

Coaching is mostly restraint. The coach got better each time I removed something it said.

And a fixed flow lowers the stress. Under a clock you do not want to decide what to do next. You want to know.

A small example: in the courier case, a rule says a parcel can move to another delivery day only once. I wrote it in the prompt first, and a simulated caller who pushed twice got a second move. Putting the check in the tool fixed it, and the table showed the row going from red to green. That one row taught me more than an hour of reading.

The project is small and I expect to be wrong about some of it. If you try it and a step does not work for you, open an issue.
