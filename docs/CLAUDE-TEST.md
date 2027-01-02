# Midnight Velocity · verified trial

Use Claude Code in a terminal. A chat-only plugin cannot run this trial.
Use Python 3.11+, Pillow, Python Playwright with its Chromium binary, Git
and Claude Code with access to Sonnet and the configured Haiku model.
Keep transcripts and the project private. This setup creates a new local
folder, installs the project skill and starts Claude only if checks pass.
Review the public repository first. No remote project or paid API is needed.

## 1. In a terminal

From a parent directory where you want the new game folder, run this Bash block.
Use a new folder name if midnight-test already exists.

```bash
(
  set -eu
  command -v claude >/dev/null || { echo "Claude Code is required"; exit 1; }
  mkdir midnight-test
  cd midnight-test
  git clone --depth 1 https://github.com/jj-171717/sonnet-team.git toolkit
  git -C toolkit rev-parse HEAD
  grep -Fx "VERSION = '4.10.8'" toolkit/skill/roster.py
  git init -q game
  cd game
  python3 -B ../toolkit/install.py
  python3 -B .claude/skills/sonnet-team/preflight.py check --web
  claude --model sonnet
)
```

Check the printed SHA against the published 4.10.8 commit. If main has moved,
use the exact reviewed checkout. A browser error means fix the local Python
environment first. Reuse the existing game folder and repeat the check before
starting Claude. Do not send the game brief to a different chatbot as a fallback.

## 2. In fresh Claude Code

Paste the whole block as one command. If the command is missing, the wrong
version appears or the check fails, stop. Do not switch to /sonnet-team.

```text
/sonnet-team-verified Run Midnight Velocity with project v4.10.8 only.
Before any build, show version, toolkit SHA and the result of ready SID --web.
Check Agent exposes st-scout, st-runner and st-critical. No substitutes.
Stop on missing hooks, wrong identity, missing browser or unavailable allowance.
Use one Sonnet writer, Balanced, --max-parallel 1, one low-effort Haiku scout,
one runner and fresh critic per candidate. No Opus, paid APIs, remote tools,
hosting, publishing or pushes. Local commits in this fresh project are OK.

Use one RUN and --game-minutes 60. Have st-scout predict one edge case.
Record --new-entry index.html and replan before creating files. Confirm the
real scout receipt. Freeze its challenge, feature list and trusted tests.
Start the installed loop with --web-run RUN and repeat --feature per promise.
Follow the Verified browser session section of WEB-GAMES.md exactly.
If start fails, STOP before production edits. Never simulate a missing receipt.

Build an original single-file offline 3D Japanese coastal night racer.
Wet neon streets, a tunnel, a mountain pass and an unmistakable skyline.
Give the cars distinctive silhouettes. Prioritize readable bends and steering
feel. Three laps, five AI rivals, drift, nitro, collisions, recovery, engine
audio, mute, pause, restart, finish order, keyboard and multitouch controls.

First playable by minute 18. Test at 1366x800 and 360x740. Aim for 60 and
30 callback FPS respectively and report p95, hardware and emulation honestly.
Check every control, simultaneous inputs, fair starts, lap boundaries, HUD
overlap and a complete race. Retest after final edits. Keep replay scripts.
Give st-critical the current diff, test results and both screenshots to open.
Fix reviewer findings within the time and usage limits. Report every omission.

Require verify, release with the original hook review, then --verified with
the same report and a complete decision. Otherwise label INCOMPLETE.
Return index.html locally, the private report.json location and a short verdict.
Do not start a comparison or claim savings.
```

## 3. Check what actually ran

After Claude stops, inspect report.json in the printed evidence directory.
Require the correct commit, observed Sonnet lead and separate Haiku scout,
runner and critic, release_bound and browser_complete both true, feature
observations and both timing summaries. Review all omissions. Missing data
stays unknown. Share a sanitized report only. One trial cannot establish
a win over solo Sonnet or the Opus Team. See [evaluation](EVALUATION.md).
