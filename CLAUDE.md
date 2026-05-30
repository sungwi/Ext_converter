# Multiagent Development Rules

## 1. Shared File Coordination

Before editing any file that another agent may be concurrently working on, you must get explicit permission from the user.

Files considered shared / high-contention (always ask before editing):
- `api/index.py` — touched by both bot and CLI wiring tasks
- `core/formats.py` — imported by every other module
- `core/converter.py` — imported by both CLI and LINE bot
- `requirements.txt` — any agent adding a dependency must confirm no conflict
- `vercel.json` — deployment config shared across all interface work

For any other file: if you are unsure whether another agent is actively editing it, ask before writing.

## 2. Branch Policy

Never commit to or push from `main`. All work must be done on a feature branch.

Branch naming convention: `feature/<short-description>`

Examples:
- `feature/core-formats`
- `feature/converter-logic`
- `feature/cli-interface`
- `feature/line-bot`
- `feature/vercel-deploy`

Create your branch before making any commits:
```
git checkout -b feature/<short-description>
```

Open a PR / merge to `main` only after the user reviews and approves.
