---
layout: page
title: Case generator
---

# Case generator

## From requirements

```bash
agent-coach new-case --from-requirements my-requirements.md --slug pharmacy-refills
```

`--from-requirements -` reads from stdin. The requirements can be a paragraph: the business, who calls, which actions the agent may take, what must never happen.

## Random

```bash
agent-coach new-case --random --seed 7 --difficulty hard --channel voice
```

`--seed` repeats a case. `--difficulty` is `easy`, `medium` or `hard`. `--channel` is `voice` or `chat`.

## Options

| Flag | Meaning |
|---|---|
| `--domain TEXT` | For example `hotel bookings` |
| `--difficulty D` | `easy`, `medium`, `hard`, or the aliases `S`, `M`, `L` |
| `--channel C` | `voice`, `chat`, `email`, or the aliases `phone` (for voice) |
| `--rules N` | Number of rules |
| `--tools N` | Number of tools |
| `--tests` / `--no-tests` | The brief brings a test list (default), or the scenarios go to the coach notes only |
| `--random` | Pick domain, company, agent and channel from lists |
| `--seed N` | Repeat a `--random` case |
| `--from-requirements FILE` | Requirements text from a file, or `-` for stdin |
| `--slug S` | Folder name, lowercase letters, digits and hyphens |
| `--out DIR` | Parent folder. The pack is written to `DIR/<slug>` (default: `cases/`) |
| `--overwrite` | Replace an existing case pack (only a folder that has a `case.yaml`) |

## What you get

A case pack: `case.yaml`, `problem.md` with rules and data tables, optional `problem.xlsx`, coach-only notes and a hidden rubric. The generator asks Claude for a structured spec, validates it (at least one code rule and one never-break rule, at least three open questions, at least six scenarios, three riskiest scenarios), then writes the files.

## No key?

The command exits with code 2 and points you to the `new-case` plugin skill (`/agent-coach:new-case`), which does the same inside Claude Code. In the web UI, use the generate tab, which shows a preview before saving.
