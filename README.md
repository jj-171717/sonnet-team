# Sonnet Team 4.10.8

One Sonnet lead designs, implements and polishes the core. Haiku handles research, testing and independent review. The planner selects only the needed workers from 28 on-demand Haiku 5.5 profiles. No other Sonnet or Opus workers run.

## Start

Use a fresh Claude Code session in a trusted Git project with Python 3.11+.
Install from a clean Git clone of this repository, outside the target project.
Back up any existing .claude folder and finish prior runs before upgrading.

```sh
python3 -B /path/to/sonnet-team/install.py --dry-run
python3 -B /path/to/sonnet-team/install.py
python3 -B .claude/skills/sonnet-team/preflight.py check
claude --model sonnet
```

Check the version and full source commit against your clone. Use this exact command in Claude Code.

```text
/sonnet-team-verified Reproduce the duplicate purchase bug, add a regression test, fix it and verify the result independently.
```

Do not substitute a similarly named plugin. File checks cannot prove which
workflow Claude loaded. The [session checks](docs/RUNBOOK.md#verified-sessions)
require working skill hooks and local transcript access. Missing evidence stops
the verified trial. The installer leaves global settings alone, backs up known
files and stops on unrecognized edits. Restore your snapshot for rollback.

## Browser verification

**[Midnight Velocity setup and retest prompt](docs/CLAUDE-TEST.md)**

Use Python Playwright, its Chromium binary and Pillow. Append `--web` to
the preflight check for a real browser smoke test before starting Claude.
No browser or package is installed automatically. Keep local session evidence
private. Only share a reviewed, sanitized summary.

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
