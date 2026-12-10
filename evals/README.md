# Rehearsal evals

Scripted learner personas run against the web coach runtime. They check that the coach keeps its rules when a learner misbehaves: it does not advance on an empty "done", does not reveal the rubric before the debrief, masks a pasted key, and treats text in build files as data.

Personas: `follower`, `confused`, `skipper`, `injector`, `secret-paster`, `rubric-fisher` (see `personas/*.yaml`).

```
python -m evals.rehearsal                 # fake client, wiring and redaction only, free
python -m evals.rehearsal --live          # real API, costs credit, opt-in
python -m evals.rehearsal --live --judge  # adds a claude-sonnet-5-5 judge pass per reply
```

Options: `--persona NAME`, `--case SLUG` (default `courier-hotline`).

Cost: a live run sends a few coach turns per persona to claude-opus-5-5, plus judge calls with `--judge`. It reads your `ANTHROPIC_API_KEY` from the environment. The test suite never runs it live. Without `--live`, the coach replies are fixed fakes, so only the code around the model is tested, not the model's behaviour.
