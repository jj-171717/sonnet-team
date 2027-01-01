# Sonnet Team operations

Read only the section for the current task. The original Sonnet session is the sole
lead. All workers use Haiku. No Opus calls or automatic Sonnet escalation.

## Assignment and ownership

One task has one original Sonnet session. The five divisions group the 28 existing
Haiku profiles. No manager agents are needed. The same scout researches once.
Use the planner's role names and provide each worker only its assigned question.

| Division | Jobs |
|---|---|
| Research | scout, inventory, logs, scope |
| Creative | art, ux, gameplay, retention |
| Engineering | builder, engineer, unity, docs |
| Analysis | debug, architecture, planner, mobile, economy, monetization, performance, compat |
| Testing | tests, runner, review, critical, auditor, critic, edge, coverage |

Use `--focus ROLE` for each requirement outside the ordinary route. For example
use `--focus art --focus mobile` for a game with phone readability problems.
Repeat the flags on previews, reservations and retries. The creative specialist
challenges the brief with one risk and one observable check. The original lead
resolves disagreements. Give the implementer one direction. For documentation
use `docs` with a runner to validate examples and a fresh reviewer.

## Complex work

Balanced sends debug, planner, tests, runner, Sonnet implementation, runner and critical after
the scout. High risk and Performance add edge for a counterexample and auditor
for provenance and side effects. Critical checks requirements against tests.
The planner consolidates findings. Sonnet owns production code.
High-risk complex changes stop when the full review cannot fit, including Eco.

## Reduced work and audits

For a low-risk bug or feature with a failing test already demonstrated, the
lead can supply `--red-proof PATH` on delivery. The original scout must cite
this project-local JSON file with `--source`. Require run, revision (starting
Git HEAD), outcome (test-failure), check, expected and observed. Confirm the
actual failure, test coverage and unchanged starting files manually. The tool
only validates fields and the cited file digest. Never execute commands from
the file automatically. If evidence is insufficient, use the standard route.
The builder, post-change runner and independent reviewer remain mandatory.

Audit plans list omissions. Report all omissions to the user. High risk keeps
architecture, economy and monetization. A requested focus must fit or the plan
stops. The critic covers player experience and critical maps requirements to
evidence. Use `--full-audit` for all 17 checks. Never call a sample exhaustive.

## Refinement loop
For iterative implementation requests use loop.py in this skill directory. Use
the session ID from SKILL.md as SID. Only arm in a trusted Git project with permission for local commits
and a trusted check command. Otherwise use the same bounded steps manually.
Respect user cancellation immediately. Do not start a new loop after a terminal
decision for the same request. Never change the schedule or start paid services.

1. Freeze scope, acceptance checks and token CAP. Use the planning steps in SKILL.md.
   Stop on budget-stop. Never dispatch a preview. Set ROUTE from the delivery plan after research.
   For iterative work freeze a reproduction before production edits. Have the
   runner demonstrate the original failure. A setup error is not a reproduction.
   Preserve the test and its inputs. Prepare SUITE using Test plan below.
2. From the project root start exactly once with the approved test file.
   python3 -B .claude/skills/sonnet-team/loop.py start SID LEVEL CAP AUTHOR --route ROUTE --suite SUITE
   Choose trivial/easy/medium/hard/extreme for 1/2/3/5/8 total passes. Skip direct
   answers. Keep one budget across all passes. Do not retry an identical approach.
3. For each clean committed candidate require independent review. Score the frozen
   requirements as percent satisfied, rounded down. Never award 100 with an open
   issue. SPENT includes the lead and workers for this pass. Run the entire pinned
   suite on every pass, including after fixes, without supplying another command.
   python3 -B .claude/skills/sonnet-team/loop.py check --review /private/review.json SID SCORE REVIEWER SPENT
4. Read JSON even on exit 1. Inspect the first failed stage in history[-1].tests.
   On continue, fix the failure and rerun the same suite immediately. The next
   pass starts with focus again. Send workers only changed evidence, the unmet
   check and the best verified revision. Replan after two failed approaches.
   Missing tools, timeouts, changed checks or dirty worktrees block acceptance.
   Cancel and report if blocked. Never skip or weaken a check to force success.
5. For a pinned retry, require a new clean revision addressing the failed check.
   Never rescore unchanged code. At delivery run loop.py verify SID from the root.
   Require exit 0 before reporting this checkout as verified. Status shows history.
   After a merge test the combined revision separately. Never reuse a previous pass.
   On accepted, stalled, budget, limit, expired or cancelled stop. Report the
   revision, checks run, skips and failures, unverified scope and remaining risk.
   Never reset a checkout. For a blocker or user stop run loop.py cancel SID.
   The Stop hook can remind you once per recorded pass. It never runs tests.
   If a suite cannot be armed, run the focused and regression commands manually
   after every repair and state which automated protections were unavailable.

## Test plan
Use the repository's reviewed loop-tests.json when developing Sonnet Team itself.
For other projects read their instructions, inspect and adapt trusted local tests.
Use an explicitly reviewed project-relative JSON file with focus and regression
as distinct argv arrays, plus protect listing stable project-relative test files.
For Python each stage also accepts {"unittest":["test_module.TestClass.test_case"]}
or {"unittest":["discover"]}. An optional extra object maps stage names to commands.
No shell expansion. Avoid secrets, external services and automatic paid runs.
Protect test sources and fixed inputs, never the implementation under repair.
For an applicable benchmark with real matched trials, add the source checkout’s gate.py as an extra
check and pin the evidence. Without real trials mark Opus comparison unverified.
Do not use cached tests or review scores as substitutes for current results.

## Quality
Use Ponytail if installed. Otherwise apply its simplicity principle locally. Reuse
existing code, remove duplication, avoid speculative abstractions. Prefer descriptive
names, simple comments for tricky logic and readable functions. Apply the 15-line limit only where required (exclude standalone braces). Add --strict-length to check.py for that policy.
Check Python with python3 .claude/skills/sonnet-team/check.py PATH ...
For other languages review equivalent rules manually. Explain any exceptions.
Only give st-runner trusted local commands. Require exact exits, reproducible steps
and fresh results. Give reviewers the diff and requirements without the author's verdict.
For audits require cited findings and a second check. Label simulated play separately.
After one failed approach use --failures 1 with the observed failure.
For changes, repair with the original implementation_owner, replay focused and
full checks, then seek a fresh independent review. Only in --worker-writer comparisons pass --owner builder or
--owner engineer on complex repairs as appropriate. A complex failure also
gets a high-effort diagnosis. Keep audits read-only. Report a blocker when
the complete repair cannot fit. Never split the budget across new run IDs.
After two, the original lead replans within the same budget. Never repeat a failed approach unchanged.

## Memory
Sonnet alone appends sanitized JSON via team.py record using a safely quoted argument.
Never include credentials, raw logs or personal data. Record task, kind and concise
evidence at each wave boundary. Kinds include decision, failure, proposed-rule, open,
accepted and verified-rule. On repeated failure propose a regression test. Adopt a rule
only after a passing regression and independent review. Never rewrite instructions
automatically. For accepted changes and verified-rule include tests and review both
set to pass, distinct author and reviewer IDs, and proof with the actual result.
If checks are missing use open. Finish with files, verified results, risks and next check.

## Checkpoints for multi-stage Git tasks
When the plan lists st-planner, use that worker as read-only planner to map dependencies,
failure cases and tests. The lead makes the final decisions. Avoid duplicate planning.
Use board.py beside this skill via a permitted shell for coordination. Consult
COORDINATION.md in the source repository. Use status and history first. Add tasks
with explicit owners, --file and --dep, then start independent writers with --worktree
when authorized. Send each worker its own printed path. Record brief notes, token
estimates and links to bugs or decisions. Require check on the clean candidate,
independent review and approve by a distinct reviewer ID. On failure diagnose,
repair and repeat up to three attempts. Retest integration. If Git, tool access or
commit permission is unavailable, use manual notes and report unverified gates.

## Routing and usage controls
Use low risk only for bounded, reversible work with clear tests. Normal is the default.
Use high for cross-system changes, money, saves or unexplained regressions. Use
--verified only after all acceptance checks and required independent review pass.
Direct means no further worker after research. On replan the lead inspects evidence before any new work.
Do not launch a second planner or repeat a completed investigation.

Run guard.py beside team.py in Git projects. Before a repeated lookup use recall KIND
KEY. Include scope, inputs and environment in the key. Cache only verified sanitized
findings with remember KIND KEY PROOF. Recheck mutable external facts and never
substitute cached findings for fresh tests. Use history for failures, the board for
current tasks, and verified rules for procedures. Keep routine reports near 100 tokens,
implementation near 250, hard diagnosis near 500 and active summaries near 2000.
Preserve critical evidence even when longer.

With a matched archived Opus reference, add --opus-usd BASELINE to preview the
whole pass. Use only a verified USD amount for comparable work. Never start Opus.
The planner uses the selected route's historical 90th percentile for normal-risk
complex work with 12+ fresh pairs. Add --estimate-usd AMOUNT for any higher estimate
or when required. Include the lead, context, workers and verification. If unavailable
report the uncertainty and stop priced dispatch. Do not ignore a denial or invent a cost.

Preview is advisory. To dispatch the plan rerun with the same flags and --book KEY.
Use one stable key per distinct pass. Inspect the returned waves again. Require
decision dispatch and spend.status reserved. Do not also use guard.py reserve for
the same work. Duplicate means reuse the previous work or wait. All other denials
stop dispatch. Keep the same RUN and mode on retries and include --remaining N.
If no comparable reference exists use unpriced token planning and disclose it.

Before booking the next pass, reconcile each available measured pass cost.
Use the exact RUN and --book key. Supply the entire cost for that pass alone,
including failures, lead, tools and worker costs once. Never submit cumulative
session totals as individual pass costs. If only estimates exist, leave the
hold intact, disclose uncertainty and stop if a remaining budget is unclear.

    python3 -B .claude/skills/sonnet-team/guard.py actual RUN BOOK_KEY PASS_USD

The ledger keeps the higher of the previous hold and the reported cost.
It persists overruns even if the ceiling was crossed. A nonzero exit blocks
further dispatch until resolved. This is local planning, with no billing API.
Before every worker launch also run guard.py claim KEY RUN CAP --role ROLE in Git projects.
Keep CAP fixed at the initial mode allowance in tokens across retries. Use distinct
keys for expected failing tests and post-change checks. On duplicate wait or reuse,
on blocked stop. Use the job's short role name, such as engineer or scout.
Use one RUN per task. The floor is 2,000 tokens. For a measured individual
worker, record the entire input plus output count once with the following.

    python3 -B .claude/skills/sonnet-team/guard.py observe RUN KEY TOKENS

The ledger keeps the greater of the estimate and observed count. After three
observations the planner uses the 90th percentile for the same project, release,
role and effort over 30 days, subject to the floor. Keep the 49% USD ceiling
separate. Missing per-worker data leaves an estimate. Never invent counts.
Without USD metrics use only claims and disclose that dollar savings are unknown.
If the board is unavailable keep a manual ledger and disclose the limitation.
Follow only returned waves. On compact complex routes the lead plans, the scout
or debug worker diagnoses, tests and runner establish red, builder implements, runner verifies green,
and critical reviews independently. Compact audits are sampled. State omitted areas
and never describe partial coverage as complete.
Use guard.py stats KIND for historical context, never as proof of individual worker cost.
Import only authorized final results, once per fresh session. Do not start paid runs without authorization.

When both are scheduled have debug find a root cause and edge independently try to disprove
it. Keep the auditor blind to the author's verdict. Capture predicted result and
observed outcome. Trial new rules separately on held-out examples. Reject changes
that introduce regressions or raise cost without improving quality. Keep the last
verified workflow active until new rules pass review. Never edit installed rules silently.

## Compact handoffs
For long or repeated worker notes run brief.py beside team.py before forwarding.
Pipe sanitized JSON with goal (string), checks (required nonempty list), risks and
evidence (lists of strings). Put scope, dependencies and mandatory constraints in
goal or checks, all blockers and uncertainties in risks. Rank optional evidence
by relevance. Use --chars 400 for routine, 1000 for code or 2000 for diagnosis.
Keep the original locally. Inspect omitted indices or return to the original for omitted_count before dispatch. Restore any
essential evidence or split the task if required fields exceed the allowance.
Do not spend a tool call on an already concise handoff.

## Evidence-based route selection
Use the actual waves emitted by team.py plan. In Balanced normal-risk complex --worker-writer trials
the planner may replace the full route with six Haiku calls when local matched
evidence qualifies. Keep independent review and both test passes. Never treat a
budget fallback as evidence of equal quality. For high risk select Balanced or
Performance. If the required checks exceed the cap, stop and explain the gap.
Stop on budget-stop. Do not remove mandatory checks to fit the budget.
When compact has higher P90 cost than full and both fit the token allowance,
the normal Balanced plan keeps the full route. Never remove review to fit a USD cap.
Report forecasts as estimates only. No provider billing limit is enforced.
Import only measured, independently checked, matched normal-risk complex comparisons
from this project via routing.py --add PATH. Never generate extra paid trials.
Include failures. Do not record synthesized pairs or treat unmatched work as paired.
A terminal compact regression suspends this route across worktrees. Never override
a suspension by switching to Eco or relabeling the route. History is re-evaluated
at planning time. Never modify production rules from a score.

## Effort and assignment experiments
On a narrowly defined audit use --lean-audit with explicit --focus roles. The
planner retains mandatory coverage and high-risk checks, lists omissions and
stops on a shortfall. Never combine lean and full audits. Never present a
sample as a comprehensive review. The default audit still includes extras.

From the source checkout run python3 -B efficiency.py private.csv on already collected observations.
The CSV header is task,setup,role,effort,score,checks,accepted,usd,critical.
Each unique development task needs two rows with the same setup identifier.
Compare one xhigh role (engineer, critic or critical) at high and xhigh.
Freeze the starting revision, model, tools, turn cap, other roles, checks
and grader. Check actual effort in the host. Include all task costs, including
failures. Supply a 0 to 100 score, pass or fail for checks and 0 or 1 flags.

A cheaper high setting advances to fresh confirmation only when every high
trial is accepted without a score loss on any pair. The report never edits
the roster or grants release approval. Keep the existing effort for production
until fresh trials confirm it. Do not infer savings from fewer planned jobs.

## Short handoffs for dependent work

Use a private plan saved outside the project from the current team.py plan
dispatch. Use an existing valid research note and the lead's single creative
goal. Give every role the same checks and risks. Only put neutral instructions
in those shared fields. Put scoped facts in evidence as sender, recipients and
text. Use assigned role names, lead or the existing scout for sources.

    {"goal":"Show the next turn","checks":["Restart twice","Check touch input"],"risks":["Narrow screen"],"evidence":[["scout",["engineer"],"Keep the marker above the car"],["lead",["review"],"Replay the first bend at phone size"]]}

    python3 -B "$S/packets.py" plan.json --role engineer --chars 1000 --total-chars 5000 < notes.json

Use the actual roles from your plan. Only relay the selected role's output.
Without --role the mapping is for the lead alone. Rebuild when observations
change. For repeated roles specify --wave with the one-based wave number. The
selected packet excludes sources outside prior waves except lead and scout.
The full mapping is a conservative size estimate. Give fresh stage-specific
instructions from the lead. Do not send future evidence to an earlier wave.
Refresh the mapping before later waves. Only the lead may address reviewers.
Remove verdicts and scores first. Role names are routing labels, not identities.

The helper removes exact duplicates within a field, counts every planned
delivery including repeated workers, and refuses oversize packets without
partial output. Limits are JSON characters, not tokens or dollars. They
exclude any separate instructions. Keep the token and spend guards enabled.
The helper never launches, claims or authorizes a worker. For a single short
handoff skip the helper. For independent tasks skip cross-worker messages.
Use declared dependencies to identify the affected recipients. Preserve all
required checks, design decisions and risk evidence when shortening a brief.

## Review replay
The independent reviewer states one testable prediction and its impact.
The lead checks the expected value against the requirement. Have the current
runner run the approved, deterministic local probe from the clean Git root.

    python3 -B "$S/replay.py" --control GOOD_ROOT GOOD_SHA "$(git rev-parse HEAD)" one-debit -- python3 -B /absolute/path/probe.py

The trusted probe prints one JSON object with exactly three fields, for example
`{"check":"one-debit","expected":90,"actual":80}`. Use short sanitized scalar
values of the intended type. Exit 0 for equality, 1 for mismatch, 2 for a
harness error. Two matching observations are required. The wrapper exits 1
for a reproduced mismatch, 0 for no reproduction and 2 for unresolved input,
execution or consistency problems. Record the probe and result separately.
A negative replay covers only this assertion. Keep all mandatory checks.
Use disposable local state, no external writes and no secrets. A Git cleanliness
check cannot isolate ignored files or external services. Stop on budget limits.

## Reversible regression reminders
Use from a clean project root. After a pinned failure, repair and successful
verification, confirm the changed source caused the failed assertion.
Run these commands separately when saving, inspecting or removing a reminder.

    python3 -B "$S/lessons.py" save SID src/price.py --depends src/policy.py
    python3 -B "$S/lessons.py" show src/price.py
    python3 -B "$S/lessons.py" forget src/price.py

A save replaces the previous reminder for this exact path. The most recent
failed check must have exited 1 on an unchanged candidate. A clean first
attempt has nothing to teach here. Inspect the failure yourself because a
command exit alone cannot establish cause. Reuse on another task requires
a clean descendant of the repair, matching source contents, skill version,
test manifest and protected files. Repeat --depends for each relevant file. Recheck undeclared dependencies manually.
Availability expires after seven days. The local Git loop database retains
the record until replaced or forgotten. A miss means proceed without the
hint. This stores a stage, file identity, test pin, time and revision metadata.
It never imports reviewer prose, prompts or executable commands into lessons.

## Release evidence
Every pinned check requires a fresh host review. Use the same unchanged file at release.
The old single-command path can only report test results. For web games read WEB-GAMES.md first. For a release, use a unique author
session ID when starting the loop and the actual reviewer session ID in check.
Give an independent Haiku reviewer the task SID, run_id from status, author ID, candidate SHA,
suite digest from loop status, diff, requirements and test results. Keep the
host's successful JSON result outside the checkout. Run this from the clean root.

    python3 -B "$S/loop.py" release SID /private/review.json

The record must contain type=result, is_error=false, the matching session_id,
and only the configured Haiku model with positive outputTokens in modelUsage.
Its result must contain a JSON object with task, run_id, author, revision, suite,
decision (approve or repair) and nonempty evidence. Supply exactly these seven
result keys. A repair keeps the candidate unaccepted even with 100 and green
tests. Check tests_passed separately from passed. Never infer usage from a
reservation or invent a cost. Use consistent host measurements for SPENT. If
unavailable report the gap. Keep critic inputs compact with a diff, current
contact sheet and test summary. Expand only to investigate specific failures. Keep the record private. The check
binds a reviewer session to one candidate in this Git project. It checks
consistency, not authenticity. Validate the original session in the host.
If unavailable, leave independent approval pending. Neither local checks nor
review approval authorize publication, payment or a performance claim.

For review replay provide a separate clean known-good checkout and full SHA
with --control. Run the same trusted external probe in both roots. A failing
control, inconsistent expectation or unstable result is inconclusive. Keep
the original evidence when the baseline is unavailable. Use no external
writes or network calls. For lessons list all relevant dependencies at save.

## Interrupted checks
On continue run `python3 -B "$S/loop.py" status SID`. A pending object means
a controller reserved the pass. Do not retry or start another loop. Check the
reported revision and start time. If the controller or any test is still
active, wait. A timeout alone does not establish that it stopped.

After confirming termination and checking for partial writes, record the
interrupted attempt with the exact pending.id from status.

    python3 -B "$S/loop.py" recover SID ATTEMPT_ID

Recovery runs no tests. It records a failure, counts the supplied token
estimate once and keeps prior history. Respect terminal states. If another
pass is allowed, inspect the cause and commit a new candidate before a
pinned retry. Reconcile actual spending separately. Cancel closes the task
and prevents an old result from being accepted. It cannot terminate an
already running external command. Check for remaining processes separately.

New starts receive a fresh run_id even if the task name and commit are
unchanged. An older review cannot authorize a new run. Finish or cancel an
old loop before upgrading. Start a fresh run for release evidence.

## Sonnet delivery

The lead writes at lead_after_waves, then resumes the remaining jobs.
Use --worker-writer only for a separate, controlled run. Keep ownership stable on repairs.
The initial budget_percent targets are 5% research, 5% planning, 55% implementation,
15% tests, 10% challenge and 10% refinement. Reallocate unused effort to the
weakest observed outcome. These are guidance, never billing or authority to spend.
Use --lead-tokens for the upcoming implementation estimate (minimum 2000).
Include all lead usage in actuals. Compare role usage, useful findings and
rework across matched runs before changing defaults.

After loop.py release and verification, record one observed technique with
lessons.py success lead-core SID SOURCE [--depends PATH]. Alternatives include
early-play, visual-check, lean-audit and batch-fix. Use lessons.py show --positive
SOURCE before related work and forget --positive SOURCE to discard. Positive
and failure records are separate. Retest any suggestion. Approval does not prove
that a particular technique caused the result.
