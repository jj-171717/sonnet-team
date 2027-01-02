# Sonnet Team 4.10.9

One Sonnet lead owns the core implementation. Haiku handles research, checks and independent review. The planner selects the roles needed for each task from 28 profiles.

## Install

Use Python 3.11+ and Claude Code with skill hooks and local transcript access. Clone this repository outside the target project. From the target Git root, back up any existing .claude folder, finish active runs and run these commands.

```sh
python3 -B /path/to/sonnet-team/install.py --dry-run
python3 -B /path/to/sonnet-team/install.py
python3 -B .claude/skills/sonnet-team/preflight.py check
claude --model sonnet
```

The installer adds one worker receipt hook to project `.claude/settings.json`. Review the changes and keep backup files private. An identical existing hook is reused.

Check the version and commit against the clean source clone. Start a fresh Claude Code session. Use **`/sonnet-team`** followed by your request. Require the versioned project check and registered agents. Stop if a lite plugin answers instead.

Browser work requires Pillow, Python Playwright and its Chromium binary. Run the preflight command with `--web` before starting Claude. The installer leaves global settings alone and does not install dependencies.

## Use

- [Start a verified session and manage usage](docs/RUNBOOK.md#verified-sessions)
- [Research a task once](docs/RESEARCH.md)
- [Coordinate work and file ownership](docs/COORDINATION.md)
- [Verify a browser build](docs/WEB-GAMES.md)

Keep project evidence private. Only release a clean revision after its required checks and independent review pass.
