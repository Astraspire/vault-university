# .status — Private Working Folder

This folder is the AI agent's private workspace for organizing work. It is
**gitignored** (`.gitignore` → `.status/`) and never committed or pushed.

It holds the thinking, tracking, and coordination scaffolding for ongoing work —
not final deliverables. Everything here is scratch/working material.

```
.status/
├── README.md            # This file — folder conventions
├── status.md            # Living status tracker (current work in progress)
└── plans/               # Implementation plans (multi-step work before touching code)
├── subagents/           # Subagent instruction templates & task briefs
└── tests/               # Notes/scratch on test design (final tests go in repo/tests/)
```

## Conventions

- **status.md** — one file, always current. Top = what's happening now.
  - `## Now` — current focus (what I'm actively working on)
  - `## Blocked / Open Questions` — anything needing Danny or stuck
  - `## Done` — completed and verified work, most recent last
  - `## Next` — what comes next, in order
- **plans/** — one file per major task. Written before coding (writing-plans skill).
- **subagents/** — a task brief for any delegated sub-agent, plus a reusable template.
- **tests/** — scratch notes on test design. Actual committed tests live in `repo/tests/`.

## Rules

- Keep it neat: one status file, one plan per task, one brief per subagent task.
- Update status.md the moment something changes.
- Never commit this folder. If it ever appears in `git status`, remove it from tracking.
