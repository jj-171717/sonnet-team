# Sonnet Team 4.10.7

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

## Browser verification

Visual checks require Pillow. Browser game approvals also require desktop and
phone frame samples. See [capture instructions](docs/WEB-GAMES.md#frame-sampling).
Finish active runs before upgrading. No browser or package is installed automatically.

## Parallel checks

Run independent checks together within the mode limit. Use `--max-parallel 1`
for sequential work. [Usage tracking](docs/RUNBOOK.md#host-results) can import
separate Claude result files and block further work after an overrun.

## Acceptance

One scout researches each task. Retries reuse valid findings and flag changed sources. Sonnet builds and repairs. Haiku runs tests
and reviews independently. A failed test or repair verdict blocks acceptance. The scout predicts an edge
case before implementation. Its protected test must match twice.
Existing pinned test plans need a [challenge entry](docs/TESTING.md) for new runs.
The cost target is below half the matched Opus Team cost per accepted task.
Live savings remain unverified.

## Learning from verified runs

Add `--learn SOURCE` to the [release command](docs/RUNBOOK.md#reversible-regression-reminders)
to remember one changed file locally. When the scout cites that file again,
the planner can suggest one replay. This adds no worker and skips no checks.

## Before v5

Finish active loops before upgrading. Use the scout note for retries and
`loop.py release` for approval. The manual event log and duplicate lookup
cache commands have been retired. Existing local records stay untouched.
For static HTML use [the visual run option](docs/WEB-GAMES.md#play-report).

The remaining evidence is a [blind solo Sonnet comparison](docs/EVALUATION.md#matched-rematch)
and an [independently reviewed Opus Team comparison](docs/EVALUATION.md#benchmark-replay).
Offline tests verify the workflow only.

## Repository

[Skill](skill/) · [Documentation](docs/) · [Tests](tests/) · [Benchmarks](benchmarks/)

Run `python3 -B -m unittest discover` from the repository root.

## Reference guides

| Need | Read |
| --- | --- |
| Scout handoff and evidence | [Research](docs/RESEARCH.md) |
| Role selection, budgets and recovery | [Runbook](docs/RUNBOOK.md) |
| Checkpoints and file ownership | [Coordination](docs/COORDINATION.md) |
| Regression tests and installation checks | [Testing](docs/TESTING.md) |
| Browser games | [Web games](docs/WEB-GAMES.md) |
| Claude Code retest prompt | [Copy the prompt](docs/CLAUDE-TEST.md) |
| Blind playtests, benchmarks and cost evidence | [Evaluation](docs/EVALUATION.md) |
