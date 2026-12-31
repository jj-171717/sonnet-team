# Sonnet Team 3

One Sonnet lead, three optional Sonnet specialists and 25 on-demand Haiku 5.5 agents. Requires Python 3.11+ and
current Claude Code with access to those models and per-agent effort settings.
No dependencies or API keys in the installer.

## Start
Extract the archive. From the project where you want the team, run the following
with the actual path to the extracted installer. Review the dry run first.

    python3 /path/to/sonnet-team/install.py --dry-run
    python3 /path/to/sonnet-team/install.py
    claude --model sonnet

Restart existing sessions. Check /agents for st-critical and st-builder. Try:

    /sonnet-team In eco mode locate the main entry point and cite its path.
    /sonnet-team In balanced mode fix the failing purchase test and verify it independently.

Inspect /tasks to verify the selected models. An environment effort override can
supersede worker settings. Use a clean project without conflicting Opus instructions.
No default model or global settings are changed. Only matching v1 or v2 files are upgraded,
with .pre-v3 backups for changed files. Modified files stop preflight. Back up .claude
first for full rollback. Restore that snapshot to undo installation.
Keep .sonnet-team/ local and exclude it from version control before recording private notes.

## Controls
Five low, six medium, twelve high and two xhigh specialists. Eco uses two concurrent
jobs and a smaller sample for audits. Balanced uses four, performance eight. The
planner prints waves, it never calls models. Claude Code runs workers when the lead
follows workflow.md. Turn limits and tool lists are agent configuration. The runner
has shell access under your usual permissions. Inspect commands before approving.
Routing, budget accounting, writing memory and escalating are lead responsibilities.
No hard spend limit. The record command checks reported evidence fields only.
Ponytail is optional and not bundled. The Python checker flags long functions and
exact repeated bodies. Review names, semantics and non-Python code manually.

    python3 .claude/skills/sonnet-team/team.py plan feature --mode balanced
    python3 .claude/skills/sonnet-team/team.py record '{"task":"shop","kind":"open","note":"check retries"}'

## Compare four setups
From the extracted folder run python3 -m unittest -v and python3 check.py *.py.
Use benchmark.csv for one round. Generate another with python3 bench.py generate round2.csv.
Use a fresh disposable project and chat per row, copy fixture/shop.py into its root,
and activate only the specified model and team. Keep permissions, machine and CLI
version identical. Use the same model version for each solo and corresponding team.
Rotate order each round. Send the prompt column only. Record actual answer, estimated
USD from session metrics, wall seconds, retries and observed regression count.
For shop, inspect the candidate first. In a disposable sandbox run
python3 verify_shop.py /path/to/candidate/shop.py and enter PASS or FAIL.
Never run untrusted code on your host. For other rows enter only the answer.
Use python3 bench.py report benchmark.csv once complete. Leave unavailable metrics
blank and keep that round unscored. These are small smoke tests. Repeat with real
project tasks before choosing a default. USD does not measure subscription quota.

References
- https://code.claude.com/docs/en/sub-agents
- https://platform.claude.com/docs/en/build-with-claude/effort

## Project coordination

See [the local board guide](COORDINATION.md) for worktrees, checkpoints, live status and independent acceptance.

## Measuring progress toward Opus

The complex route adds a Sonnet planner, engineer and independent auditor. The
25 Haiku roles retain low, medium, high and xhigh effort. Eco uses Haiku helpers
only. Start with python3 team.py plan complex. See [the evaluation plan](EVALUATION.md).
