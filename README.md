# Sonnet Team 4.10.0

One Sonnet lead designs, implements and polishes the core. Haiku handles research, testing and independent review. The planner selects only the needed workers from 28 on-demand Haiku 5.5 profiles. No other Sonnet or Opus workers run.

## Start

Requires Python 3.11+ and Claude Code with access to the configured models and per-agent effort settings. From the Git project where you want the team, run:

```sh
python3 /path/to/sonnet-team/install.py --dry-run
python3 /path/to/sonnet-team/install.py
claude --model sonnet
```

The installer uses no API keys and leaves global settings alone. Back up the project's `.claude/` first. Upgrades replace recognized files and keep backups; a modified file stops preflight. Rerun an interrupted upgrade. Restore your snapshot for rollback.

Restart an existing session after installing. Check `/agents` for `st-scout` and `st-builder`, then try:

```text
/sonnet-team Reproduce the duplicate purchase bug, add a regression test, fix it and verify the result independently.
```

## How it works

1. **Research once.** One scout checks the task and records the sources, recommended approach and a concrete check. Keep one task ID across retries.
2. **Plan and dispatch.** The lead assigns the smallest suitable team, using Balanced by default. Launch only approved planner waves, check actual model assignments in `/tasks`, and stop if a budget or model check blocks dispatch.
3. **Implement and verify.** Reproduce bugs before changing code. Run the focused check and regression suite on each repair. Each pinned check requires a separate reviewer’s JSON verdict. A repair blocks acceptance even when tests pass and a failed test blocks acceptance. Resume interrupted checks from the recorded state rather than launching them twice.
4. **Report the next step.** Give the result, checks run, gaps and next action. Keep private records local. No automatic schedules, publishing or paid runs.

Budget reservations are local estimates, not a billing cap. The target is comparable quality at less than half the measured cost per accepted task against a matched Opus Team baseline. Live quality and cost savings are unverified.

## Reference guides

| Need | Read |
| --- | --- |
| Scout handoff and evidence | [Research](RESEARCH.md) |
| Role selection, budgets and recovery | [Runbook](RUNBOOK.md) |
| Checkpoints and file ownership | [Coordination](COORDINATION.md) |
| Regression tests and installation checks | [Testing](TESTING.md) |
| Browser games and blind playtests | [Web games](WEB-GAMES.md) |
| Claude Code retest prompt | [Copy the prompt](CLAUDE-TEST.md) |
| Matched benchmarks and cost evidence | [Evaluation](EVALUATION.md) |
