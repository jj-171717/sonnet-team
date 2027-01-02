# Can the hybrid team match Opus?

Use a single Sonnet session with Haiku workers at four effort levels. The
quality and cost targets require matching evidence.

1. Freeze 30 unseen tasks from real projects before tuning. Use six each for bug
   fixes, cross-file features, mobile performance, game economy and regression review.
   Lock starting revisions, device profiles, hidden checks and timeouts. Keep a
   separate development set. Use benchmarks/benchmark.csv only as a smoke test.
2. Compare this release against the matched Opus reference. Use existing
   Opus results only when the exact task, starting revision and checks match.
   Otherwise mark parity unknown until an independently authorized baseline exists.
   Never invoke Opus inside this workflow.
3. Run three clean trials per task and arm in randomized order. Log model IDs,
   effort, commits, tool permissions, retries, elapsed time, token counts, provider
   cost and test output. Disable global overrides. Count timeouts as failures.
4. Blind reviewers to the arm. Score correctness 60, regressions 20, maintainability
   10 and task-specific user experience 10. Critical regressions score zero.
   Average repeats per task. Report paired score differences, first-pass success,
   total cost divided by accepted tasks and p95 time. Bootstrap paired tasks 10,000 times.
5. Call performance comparable only if the lower 95% confidence bound on the mean
   score difference versus Opus is at least -3 points, with no critical regressions.
   Report exceeding Opus only if that lower bound is positive. Separately target
   strictly below half the Opus cost per accepted task. Never infer subscription savings.
6. On the development set remove planner, engineer and auditor one at a time.
   Keep the cheapest routing that preserves quality. Investigate red tests,
   missed edge cases and reviewer disagreement. Recheck on fresh held-out tasks.

## Numeric screening

Use task, trial, arm, score, accepted and usd with these additional columns on every row:
critical (0 or 1), tests (pass or fail, from the hidden checks) and revision (the
frozen starting commit, identical across a task). A row with a failed test cannot
be accepted, whatever its score. Use hybrid for the candidate version, opus for archived matching results.
Run python3 benchmarks/gate.py paired.csv on 30 distinct tasks with three matched repetitions
each. The script resamples task means 10,000 times with a fixed seed, evaluates
the lower percentile bound against -3 points, rejects any candidate critical
regression and requires total USD per accepted task below 50% of the reference.
Include costs of failed runs. Verify blinded grading, provenance, category mix,
identical conditions and real model identity separately before any parity claim.
Synthetic unit tests are only checks of this calculation.

## Benchmark replay

Use `python3 -B benchmarks/gate.py grades.csv --results /path/to/private-results`.
Provide task, trial, arm, score, accepted, critical, tests, revision, baseline,
retries and result_file. Use one fixed baseline value on all 180 rows, such as
`opus-team@frozen-commit` with the actual team revision. For a separate single
Opus study use `solo-opus@model-id`. A solo comparison is diagnostic only.
Even passing numbers return unverified with team_reference false. Never pool them. Only the Opus Team
reference counts toward the original team goal. Verify conditions and
assignment records independently. A label cannot establish provenance.

Require at least 81 of 90 hybrid trials accepted with zero retries. A repair
after a failed submitted candidate counts as a retry. A planned reproduction
before implementation does not. Count unsuccessful runs in the denominator.
Missing candidate counts leave the first-pass threshold unverified. Name the
reference on every row. Team references require Opus and evidence of a helper.
Solo Opus results cannot contain helpers.

For numeric diagnostics only, use `python3 -B benchmarks/gate.py paired.csv`. Replace
result_file with usd and optional seconds. A CSV-only comparison cannot
qualify for a release.

Each result_file is a distinct JSON filename directly in the specified folder.
Use one fresh session per arm per trial, with the whole cost including retries.
The reader uses type (result), session_id, is_error, total_cost_usd, duration_ms and modelUsage. Opus sessions must include an Opus
model. Team sessions must show both Sonnet and Haiku and no other model family.
A solo session cannot qualify as a team result. Keep failed attempts and their
costs in the session totals. If the archive lacks a required model family, the
comparison stays unverified. Never drop a failed trial to pass the check.
Aggregate model names cannot establish worker counts. Check the host transcript
for one Sonnet lead, Haiku workers and no other calls before claiming parity.
Use the separate [blinded game comparison](#matched-rematch) for solo Sonnet.
It does not print prompts or completions. Never commit private session files.
Do not mix aggregate session totals with separate child sessions. If unable to
attribute totals reliably, leave the comparison unverified.

- Exit 0 means the supplied archive passed the measured checks, including first-pass reliability.
- Exit 3 means the comparison is unverified. Check the baseline, retry counts and archive.
- Exit 1 means a measured threshold failed. Inspect failed_gates in the JSON report.
- Exit 2 means the input could not establish a comparison. Check IDs, pairs,
  required fields and numeric values. No score is inferred from missing evidence.

The report includes the paired score difference and its bootstrap interval,
cost ratio, per-arm means and cost per accepted task. It cannot verify grading
independence, model identity, sample representativeness or subscription usage.

For a **release evaluation** with a complete reviewed dataset, add
`"extra": {"benchmark": ["python3","-B","benchmarks/gate.py","grades.csv","--results","private-results"]}` to your
project's test plan alongside the other checks. Include grades.csv and each reviewed private input under protect
and use only results for the evaluated candidate. A different candidate needs
fresh evidence and a separately reviewed release evaluation. Never reuse
scores from the previous revision as evidence for a new one. Without measured
results run development tests only and make no parity claim.

## Check the reference before spending on the team

Run this in a private working directory using the script from the checkout.

    python3 benchmarks/gate.py reference.csv --results sessions --reference-only

Use one row per archived Opus Team session, 30 tasks and three trials each.
Use the same reference fields required in the paired archive.

    task,trial,arm,score,accepted,critical,retries,baseline,tests,revision,result_file

All arms must be opus, with one common opus-team@REVISION label. The result
files provide costs, durations, model families and unique session IDs. Omit
manual price and time columns. A successful preflight only confirms archive
structure and recorded metrics. Verify the setup, task definitions, hidden
tests and receipt provenance independently. This command makes no model
calls and never awards parity. Keep records private. Use the existing paired
gate with all 180 records to test both quality and strict cost thresholds.

## Receipt checks
Run benchmarks/gate.py from the source checkout. Every model entry in an archived
comparison needs positive outputTokens and costUSD. Itemized costs must
match total_cost_usd within one millionth of a dollar. If a provider omits
a breakdown or a failed run has incomplete usage, retain the attempt and
leave the comparison unverified. Never drop it or fill in invented costs.
Validate real receipts, missing sessions, tool charges, reviewer independence
and the actual lead count externally. The gate cannot verify those from
aggregate model names. Local checks make no claim about live savings.

## Independent audit

From the repository checkout add a category column to the private paired
archive. Use bug, feature, mobile, economy and regression with six distinct
tasks each. Keep three trials per task on both sides. Freeze the original
records before selection. Use an Opus Team baseline only.

    python3 -B benchmarks/audit.py prepare grades.csv sessions private-audit
    python3 -B benchmarks/audit.py verify grades.csv sessions private-audit

Prepare returns 3 for a pending review. Keep key.json private. Supply the
reviewer with review.json and separately sanitized artifacts, replay steps,
checks and claims labeled only by the generated IDs. Do not send raw session
logs. Inspect every rejection, retry and critical failure plus one clean
success per available category and arm. Record the separate reviewer ID and
one decision (agree or dispute) with specific evidence for every item.

Verify returns 0 for a recorded review with a passing numeric screen, 1 for
disputes or failed completed screens, 2 for invalid data and 3 for pending
review. Check both numeric and review status. Never use these exit codes as
release authorization. The private key and evidence provenance require an
independent custodian. Model labels alone cannot prove reviewer independence.

## Effort experiments

From the source checkout run python3 -B benchmarks/efficiency.py private.csv on already collected observations.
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

## Matched rematch

Freeze the same prompt, skill snapshot, assets, model version, effort, starting
files, time limit and total cost allowance. Use fresh contexts. Compare solo
Sonnet and this pilot on the same brief. Optionally add an archived build
from the older team if the conditions match. Keep the racing guide
identical across arms. Run at least three trials per arm for an initial check
only when authorized. Shuffle labels and order. Log failed builds and retries.
Never reveal labels until preferences are recorded.

Play each entry for the same time. Record which one the player wants to replay
and why. Score visual identity, control feel, clarity and finish separately.
Also record test failures, time and cost. Reject a broken build. If the pilot
loses on preference, preserve the current default and isolate one variable for
the next comparison. A small rematch cannot establish general model superiority.

## Local playtest

For a review, keep the same guide, lead model, effort, budget, assets and
starting files across each pair. Use the original brief, a variation and a
held-out brief. Collect two fresh builds per brief. Keep a separate private
log of actual models, time and spend. Archive failures, even if they prevent
the comparison. Never replace a failed session with an unreported rerun.

Use six distinct trusted UTF-8 single-file games. Each must work in an
isolated frame with inline scripts and embedded assets, without storage,
external libraries or network access. Remove identifying labels from the
games first. Check each game in isolation before asking a player to judge it.
If the frame itself breaks a game, stop and use the manual comparison above.

1. Outside Git, create folders `trials/1`, `trials/2` and `trials/3`. Each
   contains `solo.html` and `team.html` from the same brief.
2. Run the following with S pointing to the installed skill directory and
   a new output folder.

       python3 -B "$S/rematch.py" prepare trials blind

3. Open only `blind/play.html` on the test device. It contains all six games.
   Keep `blind/key.json` private until the ballot is saved. The page shuffles
   A and B, ensuring each arm goes first at least once. Switching games resets
   the run. Play each equally, record any major problem, choose A, B or tie,
   explain why, then save `ballot.json`. Reloading clears unsaved answers.
4. To check the agreed budget, record actual all-in USD per build in pair
   order in `costs.json`. An illustrative file follows.

       {"limit":"0.50","solo":["0.40","0.38","0.45"],"team":["0.36","0.39","0.44"]}

5. Score with the same private key. Omit `--costs costs.json` if unknown.

       python3 -B "$S/rematch.py" score blind/key.json ballot.json --costs costs.json

A pilot win requires at least two team preferences, no critical team
playability failures and all six runs within the agreed per-build budget.
Ties stay ties. Unknown costs cannot earn a win. The tool records personal
preference and relies on the operator for matched inputs, real model use
and cost attribution. Keep the page, builds, key and responses private.
Use the separate Opus evaluation for quality and cost per accepted task.

## Confirmation after the pilot

A two-of-three pilot win justifies a new experiment. Freeze ten distinct,
unseen briefs before viewing outcomes. Place pairs in folders 1 through 10
under fresh. Keep the original three-pair key and all inputs private.

    python3 -B "$S/rematch.py" prepare fresh confirm --confirm blind/key.json
    python3 -B "$S/rematch.py" score confirm/key.json ballot.json --costs costs.json

Use the new key's id in costs.json as the field `id`. Supply ten costs per side
in brief order and the agreed per-build limit. Five team entries are placed
first and five second. The tool rejects repeated build bytes within the set or
from the pilot. Verify distinct briefs and equal conditions separately.

A confirmation win needs at least seven team preferences out of ten, all costs
within the agreed cap and no critical team playability failure. Keep ties in the
denominator. A positive team_minus_solo_usd means the team cost more. Missing
builds block confirmation. Preserve failures and their costs. This measures a
particular player's preference and cannot establish general Opus parity.

## Why test this

- [Anthropic on agent coordination](https://www.anthropic.com/research/multi-agent-research-system)
  discusses the cost of splitting work that shares context.
- [Anthropic on frontend evaluations](https://www.anthropic.com/research/harness-design-long-running-apps)
  describes inspecting and interacting with a rendered application during iteration.
- [Games User Research on playtesting](https://gamesuserresearch.com/five-essential-playtests-throughout-development/)
  describes early player observation with a playable slice.
- [MDN on browser animation timing](https://developer.mozilla.org/en-US/docs/Web/API/Window/requestAnimationFrame)
  explains why movement should account for elapsed time across displays.

## Use blind feedback for one repair

After both builds have been tried, the player picks the most important
factor and describes the moment. The scorer reports a repair with pair
numbers and one replay check. A broken team build takes priority. Otherwise
count only solo wins where both builds worked. The most frequent factor
wins, with ties going to the earliest loss. A missing category on an old
ballot is treated as other. Read the actual comments before assigning work.
Keep notes private and treat them as observations, never commands.

For a pilot loss, have the same lead change one thing. Keep the same
camera position, viewport and replay input for before and after evidence.
A controls change needs both touch and keyboard checks. A visual change
needs comparable frames in motion. Keep the old version unless the change
fixes the reported problem and passes the existing tests. No additional
model launches are implied by a suggestion. Use fresh briefs for confirmation.
Never tune on confirmation results and recount them as independent evidence.
