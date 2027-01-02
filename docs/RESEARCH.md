# Research before delivery

One existing scout handles each new task. Start by setting S to the installed
skill folder. Run from the Git project root. Use a unique RUN per task and the
same original KIND and mode for later passes.

    python3 -B "$S/team.py" plan bug --run order-12 --details

A fresh task returns division **research** and a single scout. Only a dispatch
decision permits a launch. Claim that worker against the same budget as the
rest of the task. For paid estimates, preview and book the research wave before
dispatch using a distinct key, then do the same for the subsequent work.
No command in this guide starts an agent, fetches a source or spends money.

    python3 -B "$S/guard.py" claim research order-12 36000 --role scout

Give the scout the goal, the returned question and only relevant evidence. In Eco mode,
include the discovery job in the plan's includes field if present. It replaces
one overlapping discovery call, preserving the 14k allowance and all
test and review stages. High-risk work keeps separate checks. Ask what the
source establishes, which option fits best and what result would disprove it.
Prefer local code and tests for implementation questions. Open a live public
page only when it can change a decision, for example an interactive demo.
Use an authorized browser if available, including Obscura if already configured.
Never require it, install it automatically or submit private project material.
Keep the same scout. Use the target browser for product acceptance. For a changing
external fact use a current authoritative reference and add --current to
each plan. Provide a verified excerpt if the scout lacks access. Avoid posting
private inputs to external services. Use one short note for a simple request.

The lead records the scout's actual result. The following illustrates the
format for a project that has the named test. Replace every example value.

    python3 -B "$S/research.py" order-12 bug --source tests/test_orders.py \
      --finding "The same receipt can arrive twice" \
      --approach "Look up the receipt before debiting" \
      --check "Replay once and assert a single debit"
    python3 -B "$S/team.py" plan bug --run order-12 --details

Division **delivery** carries the finding, approach, sources and check. Only
follow the returned decision. A lookup needs no second scout. A bug still
requires a real failing test, repair, regression tests and independent review.
A missing run ID returns no work. Keep the same allowance and run ID on retries.
A blocked budget stops dispatch. Avoid squeezing tests out of a smaller mode.

Record one to six project-relative file paths or public HTTPS references.
When relevant include the main source file. On a clean checkout the delivery
plan can include one local lesson for an exact match. Compare the failed and
approved revisions if supplied. Keep the new challenge independent and do
not send prior verdicts to reviewers. See RUNBOOK.md for expiry and removal.
For a [new standalone web game](WEB-GAMES.md),
the same scout can supply `--new-entry` as evidence of a missing build. This
is the only case where a file or URL is optional for local work. The planner
checks the target again before the first build. Keep the original handoff for
the first repair. A changed cited source still requires fresh evidence.
Never store secrets, signed links or raw user prompts. Notes live in a separate
team database in the common Git directory. They expire for planning after 24
hours. A changed or missing file, new task, new task kind or new toolkit version
requires fresh evidence. Replace the note if a result contradicts it. A URL is
a citation supplied by the worker. The program checks its form, not its contents
or freshness. Verify it manually before relying on it. The program cannot prove
who did the research.

Without a Git project, use one scout and keep the same four fields in memory.
When no worker or source is available, state the gap and identify any work the
lead performed directly. There is no background job or automatic retry.

## Refresh only the evidence that changed

Use the returned claim_key for each research dispatch. The first is research.
Claim once before launch. A pending claim returns no waves. If a scout failed
before recording anything, confirm it stopped before using --refresh once
for recovery. Keep the same RUN, budget and task kind.

A changed or missing file, expiry or missing external citation produces a
targeted research request. Pass reason, recheck, unchanged and question to
the scout. Revisit only affected conclusions. Recheck all evidence on expiry
or an explicit --refresh for contradictory findings. Verify live sources
manually. The unchanged list covers local file contents only.

For an existing note, supply the returned key as --replace CLAIM_KEY to
research.py. Include every still-relevant source and all three updated
fields. A late result cannot overwrite a newer note. Use a new booking key
for priced work. After saving, repeat the plan without --refresh.
A failed or duplicate claim never authorizes another launch.
