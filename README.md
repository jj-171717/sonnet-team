# Sonnet Team 4.8.0-rc1

**One Sonnet lead, 28 on-demand Haiku 5.5 profiles, zero Opus calls.** The same
lead sets direction and accepts the work. Every worker, including the planner,
engineer and auditor, runs on Haiku in every mode. Only launch the small subset
selected for each task. Requires Python 3.11+ and Claude Code with access to
these models and effort settings. The installer uses no API keys.

## What changed in 4.8.0-rc1

[Interrupted checks](RUNBOOK.md#interrupted-checks) now block duplicate execution and support explicit recovery. Release review records require the current run_id. Installations replace each file atomically. Rerun an interrupted upgrade to finish remaining files. See the [engineering review](REVIEW-4.8.md).

## What changed in 4.7.0-rc1

Balanced complex tasks stop when full coverage cannot fit and compact evidence is insufficient. [Release evidence](RUNBOOK.md#release-evidence) now binds a separate review record to the tested revision. Use the repository checkout for gate.py, compare.py and efficiency.py. Upgrades leave old files intact.

## What changed in 4.6.0-rc1

[Regression reminders](RUNBOOK.md#reversible-regression-reminders) link a repaired failure to its source and test plan. They expire after seven days and can be removed locally.

## What changed in 4.5.0-rc1

[Review replay](RUNBOOK.md#review-replay) checks a reproducible defect twice against a clean revision. Unstable results stay open.

## What changed in 4.4.0-rc1

[Scoped handoffs](RUNBOOK.md#short-handoffs-for-dependent-work) preserve shared requirements and limit duplicate context. The loop flags consecutive failures at the same stage. Real usage comparisons remain pending.

## What changed in 4.3.0-rc1

[Lean audits and effort comparisons](RUNBOOK.md#effort-and-assignment-experiments) are opt-in. The repair loop identifies the first failed stage. No production effort default changed.

## What changed in 4.2.0-rc3

[Blind playtest feedback](WEB-GAMES.md#use-blind-feedback-for-one-repair) now identifies a single repair to investigate. [Check archived Opus Team results](EVALUATION.md#check-the-reference-before-spending-on-the-team) before booking matched trials.

## What changed in 4.2.0-rc2

[Batch ready messages](COORDINATION.md#batch-ready-notes-in-the-lead-session) in the optional hub. Four ready notes now need five board commands including setup.

## What changed in 4.2.0-rc1

The [optional board pilot](COORDINATION.md) adds targeted inboxes, dependency
revisions, file reservations, conflict resolution and commit-scoped notes.
Use `board.py add TASK --owner ROLE --hub` to opt in. The default routing and
model count stay unchanged pending live comparisons.
See the [board comparison and live scoring guide](BOARD-TRIAL.md).

## What changed in 4.1.0-rc1

The [team map and operating instructions](RUNBOOK.md#assignment-and-ownership)
group the same workers into research, creative, engineering, analysis and
testing. One Sonnet session sets direction and accepts results. Every update
ends with the next action. This release candidate still needs live benchmarks.

| First pass | Planned Haiku launches including research |
|---|---:|
| Lookup or trivial | 1 |
| Low-risk change with verified existing failure evidence | 4 |
| Ordinary bug or feature | 6 |
| Documentation | 4 |
| Fresh standalone web game, with optional art review | 4 or 5 |
| Balanced complex change or Unity work | 8 |
| High-risk complex work | 10 |
| Balanced sampled audit with standard estimates | 12 |
| Explicit exhaustive audit | 18 |

Counts assume available budget, no additional focus, and no qualified compact
history unless stated. A worker launch estimate does not establish spend.
Request relevant specialists with repeatable `--focus` flags. A new task
still reaches one research scout before the delivery plan.

    python3 -B team.py plan web-game --run racer-1 --focus art --details
    python3 -B team.py plan audit --run shop-1 --risk high --focus monetization --details
    python3 -B team.py plan docs --run manual-1 --details

Audits now report coverage and omissions. Use `--full-audit` to require all
specialists. High-risk audits keep economy, monetization and architecture
or stop. Repair routes assign the writer, tests and fresh review together.
Record measured worker counts using [the runbook](RUNBOOK.md#routing-and-usage-controls).
See [benchmark requirements](EVALUATION.md) for the new first-pass threshold
and [game instructions](WEB-GAMES.md) for ten fresh confirmation pairs.

## Simple web games

Try the [browser game pilot](WEB-GAMES.md) with `web-game`. Keep `game` for Unity.
The Sonnet lead sets a short brief and decides acceptance. One Haiku
engineer writes the playable game. A Haiku runner tests it and a fresh
Haiku reviewer checks the evidence. A blinded comparison with solo Sonnet
is still needed.

## What changed in 4.0.3

For a [new standalone game](WEB-GAMES.md#starting-from-an-empty-directory),
the scout records the missing HTML entry during the normal research pass.
The planner checks this before booking. A separate pre-build launch is
unnecessary when there is no previous build to test.

| First pass | Haiku launches including research | Estimated worker token allowance |
|---|---:|---:|
| Confirmed new game, low or normal risk | 4 | 8,000 |
| Existing game or high risk | 5 | 10,000 |

Both routes retain the playtest and independent review. Counts are planning
estimates. Measure all actual usage, including the lead and repairs, separately.
A [browser integration test](TESTING.md#blind-playtest-browser-check) can
check the offline ballot on a host with Chromium.

## What changed in 4.0.2

- [Build a blind playtest](WEB-GAMES.md#local-playtest) from three matched
  pairs. The offline page hides the team labels and records each preference,
  tie, reason and playability check. Keep the private key separate.
- Apply measured pass costs to the 49% planning ceiling before the next
  booking. Report an overrun even if the pass failed.

## One lead since 4.0.1

Full complex work used to allow three more Sonnet workers. Now every task
keeps one Sonnet session through repairs and review. Before booking, the
planner checks the selected installed files and forced model settings. Inspect
the host's actual models before launch. The planner reports `lead_model` and
`worker_calls` for the current phase. Add `--details` to see each worker's
brief. Detailed instructions live in [the runbook](RUNBOOK.md) for use as needed.

The shared repair protocol with [Opus Team](https://github.com/jj-171717/opus-team)
and [Astra Team](https://github.com/jj-171717/astra-team) is unchanged. Each
team has separate models and accounting. Earlier results cannot qualify a new route.

    python3 -B .claude/skills/sonnet-team/roster.py verify .claude/agents
    python3 -B .claude/skills/sonnet-team/team.py plan complex --run task-01 --details

The first command compares the 28 local profiles with their definitions. The
second shows what to launch. Neither contacts a model. After a pinned repair
run `loop.py verify SID` from the project root to confirm the tested revision.
The version describes the tooling. **Live quality and cost are unverified.**

## One research pass per new task

The existing scout handles research, even for a quick answer. The first plan
with a fresh run ID sends only that scout. The lead records the finding with
research.py and repeats the plan. Lookups finish from the note. Other tasks
move on to implementation when the budget permits. See [the research guide](RESEARCH.md).
All later examples of implementation costs assume research is already accounted for.

## Testing in every repair pass

Bug fixes now start with a reproducible failure. For iterative work, give the loop
a reviewed test plan. It runs the focused test first, then the regression suite,
then any extra checks. A failed stage blocks acceptance even with a perfect review
score. The next repair runs the same checks from the beginning. The controller
records stage names, exit codes, durations and skips without storing test output.

    /sonnet-team Reproduce the duplicate purchase bug. Add a regression test, fix it and run both focused and full checks on every candidate.

See [Testing a repair](TESTING.md) for a working example and the exit codes.
For the skill itself use [loop-tests.json](loop-tests.json). For archived
comparisons see [Benchmark replay](EVALUATION.md#benchmark-replay). No benchmark
model calls or background schedules are started by these tools.

## Predictive budgeting in 3.7

The planner checks existing reservations before suggesting another pass. Use
one run ID for a task, including its retries. From a Git project after installing:

    S=.claude/skills/sonnet-team
    python3 -B "$S/team.py" plan complex --run shop-17

Without a reference cost, a new run uses token estimates only. When you have a
matched Opus result, start with the following form instead. These amounts are
illustrative. No command here contacts a model.

    python3 -B "$S/team.py" plan complex --run shop-18 --opus-usd 2.00 --estimate-usd 0.72
    python3 -B "$S/team.py" plan complex --run shop-18 --opus-usd 2.00 --estimate-usd 0.72 --book pass-1

The first command previews. The second rechecks the budget and reserves the
whole pass under a database lock. For a $2.00 baseline the planned ceiling is
$0.98. A $0.72 reservation with no earlier holds leaves $0.26. A $0.30 retry would stop
before dispatch. Use a distinct key only for genuinely new work. A repeated key
cannot reserve twice. Dollar reservations persist even if a launch fails.

When the measured total for pass-1 comes to $0.86, record that total before
the next booking. This reduces the remaining allowance to $0.12.

    python3 -B "$S/guard.py" actual shop-18 pass-1 0.86

Each update keeps the higher of the existing reservation and the reported
pass total. Repeating the same report never double counts. A missing booking
or cost above the ceiling returns exit 2. Overruns persist. Report only
the all-in cost of this specific pass. A cumulative session total belongs in
the final evaluation. This command never measures provider charges itself.

- **Forecast.** For normal-risk complex work with at least 12 fresh matched pairs,
  the planner uses the larger of the selected route's 90th-percentile whole-task
  cost and your all-in estimate. It needs an explicit estimate if no suitable
  forecast exists. A whole-task forecast on a retry is intentionally conservative.
- **Quality.** When both routes fit, Balanced keeps full review if compact has a
  higher 90th percentile, even when compact saves money on average. A dollar
  shortfall stops the plan. It never removes required checks.
- **Decisions.** A priced preview returns preview. Dispatch only a booked plan
  with spend.status reserved. A denial returns budget-stop and no worker waves.
  Read JSON decisions even on exit code zero. The top-level reserved field is a
  token estimate. Dollar figures in spend are decimal strings.
- **Accounting.** Keep --run, mode and the original baseline stable. Existing
  holds, including older guard.py reservations, count against the same ceiling.
  Do not reserve individual jobs again for a booked pass. Use guard.py claim
  before each worker as usual. The planner uses the lower of --remaining and
  the mode allowance left after claims. Plans without --run skip ledger checks.

These forecasts estimate workload cost. They cannot limit actual Claude billing,
measure subscription quota or establish parity with Opus. See [the benchmark
criteria](EVALUATION.md) for the separate performance target.

## Compatibility

This revision keeps the 4.0.0 allowance of 14k tokens for Eco. The first
research wave has its own planning step. A research claim prevents duplicate
launches. A valid note is required for delivery even with --researched.
The focused unittest stage rejects any skipped or expected-failure test.
Archive comparisons require modelUsage, tests and a frozen starting revision.
Upgrades preserve previous backups, including earlier 4.0.0 installations.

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
The installer leaves global settings alone. It upgrades recognized unmodified
files through v4.7.0-rc1, backing up changes with .pre-v4-8-0-rc1. Modified files
stop preflight. Back up .claude first for full rollback. Restore that snapshot to undo installation.
Keep .sonnet-team/ local and exclude it from version control before recording private notes.

## Controls
Five low, six medium, fourteen high and three xhigh specialists. Eco uses two concurrent
jobs and a smaller sample for audits. Balanced uses four, performance eight. The
planner prints waves, it never calls models. Claude Code runs workers when the lead
follows workflow.md. Turn limits and tool lists are agent configuration. The runner
has shell access under your usual permissions. Inspect commands before approving.
Routing, budget accounting, writing memory and escalating are lead responsibilities.
No hard spend limit. The record command checks reported evidence fields only.
Ponytail is optional and not bundled. The Python checker flags long functions and
exact repeated bodies. Review names, semantics and non-Python code manually.

    python3 .claude/skills/sonnet-team/team.py plan feature --mode balanced --run feature-01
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

Target a score within three points of Opus with zero critical regressions and
strictly less than half its measured USD per accepted task. The 49% planning
ceiling needs a matched reference cost and whole-pass estimates. Include
the lead, research, retries, tools and review. Only matched trials can show
whether the new allocation meets the target. See [the evaluation plan](EVALUATION.md).

## 3.1 usage controls

Run from a Git checkout. G points at the installed guard.py.

    G=.claude/skills/sonnet-team/guard.py
    python3 "$G" import feature /path/to/final-result.json
    python3 "$G" stats feature
    python3 "$G" reserve feature lead trial-01 1.00 0.12
    python3 "$G" reserve feature tests trial-01 1.00 0.09
    python3 "$G" remember lookup "shop API linux" "Verified entry point shop.py"
    python3 "$G" recall lookup "shop API linux"

These older manual reservations are an alternative to pass booking. Values are
illustrative. Reservations use the same baseline per run and
cap the sum of estimates at 49%. A denial exits 2. Holds are permanent for that run.
They cannot intercept calls or meter a subscription. Supply a single final Claude
result JSON object with session_id, is_error, total_cost_usd and usage input/output
tokens. Separate fresh sessions only. Never combine child and aggregate results.
Conflicting reimports fail. The Git common directory stores sonnet-metrics.db with
hashed session IDs, metrics, plans and user-supplied evidence. No raw prompts or
outputs are imported. Cache hits require clean Git status, matching HEAD and key,
and age under 24 hours. Avoid secrets. Ignored files and environment are not tracked.

Run python3 compare.py paired.csv for a descriptive check. Use columns
task,trial,arm,score,usd,accepted with one opus and one hybrid row per task/trial.
Include failed attempts in USD. Use 0 or 1 for accepted and 0–100 scores.
This is an offline report, not a significance test. See EVALUATION.md for release gates.

## 3.2 dispatch checks

In a Git checkout run `python3 "$G" claim "shop red test" task-001 36000 --role runner` before
launching a worker. Use a unique task ID, a stable job key and the same original
allowance across retries. Duplicate or over-budget claims exit 2. A claim reserves
a minimum of 2,000 tokens, even without pricing. No model invocation
is intercepted. The lead must follow the workflow. A failed launch retains its claim.

Feature plans sequence failing and passing tests separately. Complex work can fall
back to six Haiku calls on a smaller allowance. For normal Eco work the scout covers the first diagnosis,
leaving 10,000 estimated tokens for delivery. If a separate diagnosis is required,
the complex route needs 14,000 estimated tokens after research or 12,000 with qualified compact evidence. Reduced audits cover a sample only. Reinstall after updating.

### 3.2.1 game routing

Unity work retains the failing test, implementation, replay and independent
review. Balanced normally includes gameplay and mobile checks. Performance
or high risk also includes UX and art. Use --focus for a required discipline.
Missing Unity runtime makes live verification unavailable.

### 3.3 compact handoffs

From a project with the skill installed, pipe sanitized JSON into the local formatter.

    echo '{"goal":"Fix shop","checks":["One debit"],"risks":["Replay"],"evidence":["shop.py:8","shop.py:8"]}' | python3 .claude/skills/sonnet-team/brief.py --chars 400

It keeps all checks and risks, drops exact evidence duplicates and reports one-based
source indices for skipped evidence. Keep the original until review. The limit counts
JSON characters before the final newline. This does not measure tokens or billing.

## 3.4 bounded refinement

In a trusted Git project with the default project-local installation try

    /sonnet-team Iterate on the duplicate purchase bug. Use medium depth. Require a regression test and independent review. Stop if blocked.

The active lead follows the skill. The skill-scoped Stop hook sends one reminder
per unfinished pass. No timer, external model calls from Python or background
daemon. Custom install paths require manual controller invocation. Check /hooks
in Claude Code. The client must support skill hooks and allow local commands.
Run only trusted checks with permission for local commits. Each check executes
the supplied commands directly, with a five-minute total test budget. Suite
checks return 0 only for acceptance. In legacy single-command mode read status
from JSON even on exit 0.

The controller supports start, check, status, verify and cancel. See loop.py --help.
Each session has one current record in the common Git directory, sonnet-loop.db.
A new start replaces a finished record. Expiry is one hour. Retain the best clean
passing revision by ID. No automatic revert, merge, or push. Before a new pass,
inspect the remaining allowance. Two passes without an improved test-passing score stop
refinement. The lead supplies scores, distinct reviewer IDs and estimated usage.
Python cannot authenticate reviewers, enforce model billing or select a sound
test suite. Use the existing board separately for dependency and acceptance records.
Brief compression may report omitted_count in place of a long omitted index list.

For the product-level target, run python3 gate.py paired.csv in this checkout.
See EVALUATION.md. Passing a development task is separate from matching Opus.
Legacy single-command mode pins arguments on first check. Suite mode pins the plan and listed test files at start.

### 3.4.1 review fixes

An expired or over-budget pass cannot earn acceptance. A clean passing candidate
remains available as evidence. Timeouts and command launch errors consume the
reported usage and a pass. Scores on failed tests cannot extend a stalled loop.
The paired cost screen compares exact decimal amounts before display rounding.
Exactly half the reference cost fails the strict target.

## 3.5 measured routing

Run python3 .claude/skills/sonnet-team/routing.py --add PATH in the target Git
project to import a single trusted comparison JSON. Run without --add to inspect
the decision. Required fields are task (unique string), compact_score and full_score
(0–100), compact_usd and full_usd (positive total costs including retries),
compact_pass and full_pass (booleans), and critical (boolean for a compact critical
regression). Use only matched, independently graded normal-risk complex tasks from
the same revision and environment per pair. Import all outcomes promptly.
No prompts or code are saved. The Git common directory stores hashed task IDs
and metrics in sonnet-routes.db. Duplicate IDs are rejected within a version.

When the full route fits, Balanced can choose six Haiku launches instead of seven
Haiku launches. This requires at least 12 distinct comparisons imported within
30 days, all compact checks passing, no critical regression, no score loss above
three points on any pair, and at least 20% lower cost per accepted task.
The planner recalculates on every eligible request. Disqualifying evidence or
too few fresh pairs returns it to the full route. P90 is the historical 90th
percentile of whole-task USD. This rule compares two internal routes, not Opus.

All high-risk complex plans stop below 18,000 estimated
tokens to retain the full Haiku review. For normal risk, explicit Eco retains a limited route. Balanced
stops if neither full nor qualified compact work fits. No API calls are made by the planner.

## 3.6 automatic fallback after an unsuccessful task

Use the route field from team.py plan when starting a loop. For example, if
the planner selected compact, run loop.py start SID medium 12000 builder
--route compact --suite loop-tests.json using the actual session ID and author. The skill instructs
the lead to supply this flag. Older untagged calls are treated as other.

A tagged compact task ending at its pass limit, budget or stall threshold with
a failed clean check or incomplete review invalidates earlier qualifying history.
The planner chooses the full route if it fits. Otherwise it returns budget-stop,
including in Eco. Fresh qualification requires 12 new qualifying comparisons.
The reset timestamp is saved in the Git common directory's sonnet-loop.db.
Only current-version rows count. Unreadable history disables compact
routing until repaired. A cancelled task, timeout, launch failure, signal or dirty
candidate cannot by itself invalidate the history. No unmatched task result is
converted into a paired benchmark. No working files or branches are reverted.
