# Sonnet Team operations

Read only the section for the current task. The original Sonnet session is the sole
lead. All workers use Haiku. No Opus calls or automatic Sonnet escalation.

## Verified sessions

Use one fresh Claude Code conversation per trial, from the Git root. Use
/sonnet-team-verified explicitly. Never fall back to another plugin, paste role
text into generic agents or manufacture hook outputs. Require the installed
version and project source commit. The installer records the clean toolkit
checkout revision, separate from the game's Git revision. File digests catch
accidental changes. They cannot authenticate a hostile local environment.

1. The injected check must show matched files. The first Bash action triggers
   the skill's PreToolUse hook. Set S and SID using the expanded values in
   SKILL.md, then run `python3 -B "$S/preflight.py" ready "$SID"` in that same
   action. Append --web for games and static browser work. Stop on any error.
   Check the returned commit against the requested checkout and confirm the Agent
   tool offers the exact registered roles before production. A disk audit
   cannot prove host registration. Report remaining unknowns explicitly.
2. Keep the returned evidence directory private. Check the context warning,
   use short briefs and read only relevant files. Above 80k starting tokens,
   disclose the overhead. Do not silently disable user settings. For an
   isolated benchmark start fresh without unrelated tools when authorized.
3. For browsers run the planned st-scout and confirm its worker-ID.json in
   the evidence folder before edits. Use that actual ID as challenge designer.
   Record the handoff and repeat the plan before creating any test files in
   a new game directory. Start the pinned loop before implementation.
4. SubagentStop records observed model use and IDs. For browser work use the
   runner and critic receipts as described in WEB-GAMES.md. Wait for hooks
   to finish. A missing or unreadable transcript, substituted role, unavailable
   model, blocked hook or absent review means incomplete. Never manually run
   host.py in place of a Claude Code event.
5. The Stop hook writes report.json under the returned folder after the answer.
   It can update after another turn. It summarizes available assistant message
   usage by message ID, peak input context, recorded workers, tests, findings,
   feature evidence and release state. Records cover the fresh session up to
   the hook. Hidden calls, actual effort and billing can remain unknown.
   Costs from guard.py sync cover only submitted receipts. Never infer a bill.
   Review the report before sharing. It may contain project details.

Use the installed scripts for real trials. Source-tree test fixtures can exercise
individual gates independently and cannot establish a live skill run.
For troubleshooting check the [skill command](https://code.claude.com/docs/en/skills)
and [Claude Code hooks](https://code.claude.com/docs/en/hooks) in the host.

## Ownership

Follow planner waves. Use --focus ROLE for explicit needs on every pass.
The lead owns production code and resolves disagreements. No extra managers.
Keep the same writer through repairs. Use --worker-writer only for a controlled
comparison. High-risk changes must fit all required reviews.

## Reduced work and audits

For a low-risk bug or feature with a failing test already demonstrated, the
lead can supply `--red-proof PATH` on delivery. The original scout must cite
this project-local JSON file with `--source`. Require run, revision (starting
Git HEAD), outcome (test-failure), check, expected and observed. Confirm the
actual failure, test coverage and unchanged starting files manually. The tool
only validates fields and the cited file digest. Never execute commands from
the file automatically. If evidence is insufficient, use the standard route.
The code owner, post-change runner and independent reviewer remain mandatory.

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
   Require exit 0, then run loop.py release SID REVIEW with the checked review.
   Only release binds independent approval. See Release evidence below.
   After a merge test the combined revision separately. Never reuse a previous pass.
   On accepted, stalled, budget, limit, expired or cancelled stop. Report the
   revision, checks run, skips and failures, unverified scope and remaining risk.
   Never reset a checkout. For a blocker or user stop run loop.py cancel SID.
   The Stop hook can remind you once per recorded pass. It never runs tests.
   If a suite cannot be armed, run the focused and regression commands manually
   after every repair and state which automated protections were unavailable.

## Test plan
Use the repository's reviewed tests/loop-tests.json when developing Sonnet Team itself.
For other projects read their instructions, inspect and adapt trusted local tests.
Use an explicitly reviewed project-relative JSON file with focus and regression
as distinct argv arrays, plus protect listing stable project-relative test files.
For Python each stage also accepts {"unittest":["test_module.TestClass.test_case"]}
or {"unittest":["discover"]}. An optional extra object maps stage names to commands.
Every pinned plan also requires challenge with exactly designer (the actual
scout session ID), check (case ID), expected (finite JSON scalar, excluding null)
and command (distinct argument array containing a script listed in protect).
The scout chooses the case and predicts the result from requirements before
seeing the implementation. Keep the designer separate from author, lead and
critic. Verify identities in the host. A supplied ID cannot prove independence.

Review the local script before pinning. Measure the actual artifact. Reset the
fixture each time. Print only {"check":"case-id","actual":true} with the matching
ID and measured scalar. Exit zero on successful measurement. The loop compares
type and value twice after all ordinary tests pass. Each attempt has up to 30
seconds within the shared timeout. Any mismatch or missing result blocks
acceptance. Keep the original probe through repairs. Older plans need this field
before starting a new loop. Finish active loops before upgrading.

No shell expansion. Avoid secrets, external services and automatic paid runs.
Protect test sources and fixed inputs, never the implementation under repair.
For an applicable benchmark with real matched trials, add the source checkout’s benchmarks/gate.py as an extra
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

## Adaptive parallelism

Keep each wave's dependencies intact. Eco, Balanced and Performance allow
2, 4 and 8 simultaneous workers. Lower that ceiling with --max-parallel N.
The planner splits a wave when combined role estimates exceed 2,000 tokens
times its width. Expensive roles can run alone. Splitting changes concurrency
and the Sonnet handoff index, never the number of required checks or the
total reservation. peak_parallel is a plan, not measured concurrency.
Use --wave-details N (starting at 1) to limit brief output. An empty wave_jobs
means no jobs at that index. Never book twice to fetch a brief. With a saved
dispatch, use packets.py for per-role evidence. No same-file parallel writing.

## Host results

For a completed, disjoint session with an authorized private JSON result use

    python3 -B "$S/guard.py" sync RUN FILE --worker CLAIM_KEY
    python3 -B "$S/guard.py" sync RUN FILE --lead

Choose one command per result. For priced passes append --book BOOK_KEY.
Use an existing role claim for a worker. Use only a separate lead-only record
for --lead. Do not mix parent totals that include workers with worker results.
Skip sync if the host cannot provide these records. Never fabricate a receipt.
An exported result needs type=result, session_id, is_error, total_cost_usd
and usage with input_tokens and output_tokens. Cache counters are optional.
The local ledger retains numeric usage and hashed identifiers. Use opaque RUN IDs.
It includes failures, rejects conflicting IDs and ignores identical replays.
It reports cache reads and writes separately from the input plus output budget.
The higher of the booked or reported USD applies per pass. Local plans and
claims cannot interrupt active calls or enforce a provider billing limit.
Exit 2 means stop and inspect. Overruns persist. Session USD does not measure
subscription quota. Keep unreported costs unknown.

## Routing and usage controls
Use low risk only for bounded, reversible work with clear tests. Normal is the default.
Use high for cross-system changes, money, saves or unexplained regressions.
Direct means answer after research. On replan inspect the existing evidence.
For ordinary changes finish with loop.py verify and release. A --verified plan
only points to those commands. For browsers run the additional final plan per
WEB-GAMES.md. It checks the original target and exact released report without
launching workers or treating prior research as fresh evidence.

Reuse the scout note within a task. Keep the board for current work and
lessons for verified outcomes. Recheck changing external facts. Never store
secrets, personal data or raw session logs in notes.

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
Use guard.py stats KIND for historical context only. Import authorized
final results once per fresh session. Keep the auditor blind to the author’s verdict.

## Compact handoffs
For long or repeated worker notes run brief.py beside team.py before forwarding.
Pipe sanitized JSON with goal (string), checks (required nonempty list), risks and
evidence (lists of strings). Put scope, dependencies and mandatory constraints in
goal or checks, all blockers and uncertainties in risks. Rank optional evidence
by relevance. Use --chars 400 for routine, 1000 for code or 2000 for diagnosis.
Keep the original locally. Inspect omitted indices or return to the original for omitted_count before dispatch. Restore any
essential evidence or split the task if required fields exceed the allowance.
Do not spend a tool call on an already concise handoff.

## Historical routing

Only import measured, independently checked matched pairs via routing.py --add PATH.
Compact routing applies to eligible --worker-writer comparisons. Never bypass a
suspension or budget stop. Keep independent review and both tests.

## Lean audit
On a narrowly defined audit use --lean-audit with explicit --focus roles. The
planner retains mandatory coverage and high-risk checks, lists omissions and
stops on a shortfall. Never combine lean and full audits. Never present a
sample as a comprehensive review. The default audit still includes extras.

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

For a first-pass approval or a confirmed repair, add one changed source to
the normal release command. Repeat --depends for each relevant local dependency.

    python3 -B "$S/loop.py" release SID /private/review.json --learn src/price.py --depends src/policy.py
    python3 -B "$S/lessons.py" show src/price.py
    python3 -B "$S/lessons.py" forget src/price.py

Use show or forget with --positive for first-pass results. Release records
at most one outcome per run. Repeating release cannot revive a forgotten hint
or renew its seven-day lifetime. For a missed repair reminder after a plain
release, use lessons.py save SID SOURCE [--depends PATH]. Keep technique tags
manual. They never enter plans automatically.

The source must differ from the starting commit and, for repairs, from the
last failed revision. An unchanged candidate with a failing check, scout
mismatch, missed frame target or explicit repair verdict can supply the
previous observation. Inspect the cause yourself. A file change alone cannot
prove causation. For uncertain cases, interruptions or unavailable evidence,
omit --learn and release with the same verified review. Invalid learning
requests roll back that release attempt.

A delivery plan can suggest one replay after research. Earlier failures take
priority over first-pass examples. Compare the two cited revisions for a repair.
Use only on a clean descendant with identical source, declared dependencies,
skill version, test plan and protected files. Recheck undeclared dependencies.
Keep the same workers and all checks. A miss means proceed without a hint.
The private Git loop database keeps file and test identities, outcome,
timestamps and revisions until replaced or forgotten. Lessons omit reviewer
prose, prompts and commands.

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

## Approved techniques

After loop.py release and verification, record one observed technique with
lessons.py success lead-core SID SOURCE [--depends PATH]. Alternatives include
early-play, visual-check, lean-audit and batch-fix. Use lessons.py show --positive
SOURCE before related work and forget --positive SOURCE to discard. Positive
and failure records are separate. Retest any suggestion. Approval does not prove
that a particular technique caused the result.
