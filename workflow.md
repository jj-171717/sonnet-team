---
name: sonnet-team
description: Coordinate Haiku specialists from a Sonnet session on explicit request.
disable-model-invocation: true
hooks:
  Stop:
    - hooks:
        - type: command
          command: 'python3 -B "${CLAUDE_PROJECT_DIR}/.claude/skills/sonnet-team/loop.py" stop'
          timeout: 10
---
Handle $ARGUMENTS as the sole Sonnet lead. Verify the actual host assignments.
Launch only planned Haikus. Never delegate to Opus, another Sonnet or a fork.
Use a fresh session for new benchmarks. Verify registered st-* profiles before dispatch.
Never substitute general-purpose workers. Stop on missing models, overrides or denied permission. Respect project rules,
private data and existing edits. No unauthorized spending, publishing or external
actions. Keep live comparisons pending unless explicitly authorized.

## Plan once
Set S to this skill folder, SID to the actual session ID ${CLAUDE_SESSION_ID}
and RUN to one unique task ID across retries. Resume board and loop status on continue.
If status shows pending, follow Interrupted checks in RUNBOOK.md before retrying.
Do not schedule restarts. Define scope, allowed files and tests.

From the project Git root run

    python3 -B "$S/team.py" plan KIND --run RUN --mode balanced --risk normal

Use trivial, lookup, docs, bug, feature, complex, game (Unity), web-game or
audit. Choose high risk for purchases, saves and cross-system changes. Repeat
explicitly required --focus flags on every pass (art for visuals, mobile for touch,
economy and monetization for purchases). Use --details only when needed.
Report audit omissions. Keep full coverage unless explicitly scoped.

## Protect the budget
Only launch on dispatch with spend.status reserved or unpriced and authorization.
Stop on denials, previews and shortfalls. Before priced work read RUNBOOK.md
on routing and usage. Include lead, retries, tools, context and checks.
Book each pass and reconcile actual costs. Stay within 49% of a matched
Opus Team baseline. Without receipts report savings as unknown.

Before each worker run

    python3 -B "$S/guard.py" claim KEY RUN CAP --role ROLE

Use unique keys and a fixed cap (eco 14000, balanced 36000, performance
90000). Deduct previous spend via --remaining. Forecast new lead work via --lead-tokens. Never remove checks to fit.

## Execute
Use one st-scout per new task with key research. Include shared discovery,
check local evidence first and use --current for changing facts. Reuse valid
findings across guides and repairs. Record the note and replan.

    python3 -B "$S/research.py" RUN KIND --source PATH --finding FACT --approach PLAN --check TEST

See RESEARCH.md for refreshes. Outside Git use the same sequence manually.
For web-game read WEB-GAMES.md before research. Set --game-minutes at the first plan.
Save a playable slice by 30%. For HTML features use --visual on every pass.
Use WEB-GAMES.md for visual evidence and --play-report for acceptance.

Run exactly lead_after_waves Haiku waves before the current Sonnet writes
the core when implementation_owner is sonnet. Zero means write immediately.
Keep control, visual direction and integration together. Then resume the remaining
waves. Wait between waves. Only use --worker-writer in a separate comparison.
Use COORDINATION.md only for requested hub work. One writer per file.
Use packets.py for dependent handoffs.

Give the first working build directly to st-runner and fresh st-critical.
Ask which moment disappoints the user most, what a professional would change
and how to reproduce it. Consolidate evidenced defects into one repair.
For web-game include --play-report on repair. Replay and review all edits.
Respect explicit project style constraints. Record only verified lessons per RUNBOOK.md.

## Repair and verify
Reproduce first. Use trusted local tests and fresh independent review.
Keep author verdicts out of review. For iterative work follow RUNBOOK.md
and start loop.py with --suite before production edits. For web games add --web-run RUN.
Use loop.py check --review FILE before positional arguments. Web games also require
--play-report PATH. On repair continue within limits. Never override a reviewer. Repair the first unmet check with the same
owner (--failures 1, adding --owner only for complex worker-writer repairs). Change approach on
repeated failure. For a second web repair follow WEB-GAMES.md. Otherwise replan after two failures. Rerun focused, regression and
style checks. Never rescore unchanged code. Respect every stop condition.

Use loop.py verify SID for local tests and loop.py release SID REVIEW for
release evidence. Never claim independence from a name alone. Consult
RUNBOOK.md for replay controls, reminders, coding standards and review records.
Report skipped checks, risks and results. End updates with **Next steps**.
