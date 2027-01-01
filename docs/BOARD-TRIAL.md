# Does the shared hub earn its overhead?

Keep the standard board for a single writer. Consider opting in for parallel
writers with overlapping paths or decisions that need agreement. The hub
blocked both scripted conflicts, but took twice as many board commands at
four and eight notes. Automatic checks still require declared paths and
matching proposal topics.

## Reproduce the offline experiment

From the repository root run `python3 -B benchmarks/board_trial.py`. It uses disposable
Git repositories and the actual board and inbox commands. No models run.
Each arm starts a fresh job. Both receive the same 80-character payloads in
order, cycling through four routes. A lead filters one history read in the
normal arm. The hub reads each addressed inbox once and acknowledges each
message. The harness checks sender, recipient and body for every accepted
post. Delivery here means a record retrieved by the harness.

| Requested | Normal delivered | Hub delivered | Normal commands | Hub commands | Normal output bytes | Hub output bytes |
|---:|---:|---:|---:|---:|---:|---:|
| 1 | 1 | 1 | 4 | 5 | 364 | 189 |
| 4 | 4 | 4 | 7 | 14 | 904 | 747 |
| 8 | 8 | 8 | 11 | 22 | 1,626 | 1,356 |
| 9 | 9 | 8 | 12 | 23 | 1,806 | 1,383 |

Commands include task creation and start. Output counts stdout and stderr,
excluding inputs and Git setup. Timestamps can change byte counts slightly.
The ninth send hit the intentional cap. Tell the lead about blocked information
and pause dependent work until the lead addresses it. Do not retry blindly.
The earlier full-history fan-out comparison overstated the benefit relative
to a lead who already filters information. Neither experiment measures tokens.

Two independent triggers on a fresh board exercise overlapping declarations
(src and src/game.js) and competing camera proposals (close and wide).
The normal board allowed the second start and progression to review. The
hub refused both. This measures enforcement, not human error frequency.

## Live pilot protocol

Use authorized model access and agree on a spend ceiling before running.
Keep this experiment separate from solo Sonnet and Opus evaluations. Start
each arm in a fresh session on an identical clean checkout. Use the same
one-scout pass, model versions, specialist assignments, time limit, tool
access, effort and retry budget. Change only board mode. Alternate which
arm runs first across briefs. Keep artifacts anonymous during scoring.

| Brief ID | Identical task for each arm | Acceptance check |
|---|---|---|
| beacon | Make a one-screen browser game where taps guide a boat through three lit gates. Support keyboard and touch. | Complete three gates in order, restart and verify score resets on desktop and phone. |
| camera | Add a compact phone layout to the same frozen game. Keep the next gate visible without shrinking controls. | Check both orientations, controls and playability after resize. |
| replay | Repair a seeded double-score bug when two input events arrive together. Preserve visuals. | Reproduce before editing, replay simultaneous input, get one score and rerun the original playtest. |

Freeze the starting artifacts and failing replay before each pair. Use the
same baseline for both arms even if one arm won a previous round. Grade
correctness out of 40, usability out of 25, visual coherence out of 20 and
reliability out of 15. Record acceptance only when the checks pass. Count
a lost, duplicated, misrouted or stale instruction that required correction
as one handoff error. Include failures, billed retries and coordination.

Copy this header to a private CSV. Add one normal and one hub row per task
and trial. Use stable IDs for the exact brief and frozen setup. Keep raw
receipts and recorded runs for audit. Use 0 or 1 for accepted.

```csv
task,trial,arm,brief,setup,score,usd,accepted,retries,handoff_errors,seconds
```

Run `python3 -B benchmarks/board_trial.py --live-csv results.csv`. The scorer checks
pair labels and numeric fields. It cannot authenticate invoices or verify
that two identically labeled setups were actually identical. Cost per
acceptance includes failed runs and is null when no run passed. Treat three
pairs as exploratory. Keep the hub optional until independent repeats show
a quality or reliability benefit within budget.

## Batched comparison

The same command now also runs a third arm. For messages already available
together, the lead posts once, reads pending once and confirms after delivery.
Including add and start, that takes five commands for one, four or eight notes.
At four notes the grouped run returned 656 bytes, compared with 747 using
individual inboxes. At eight notes it returned 1,253 bytes versus 1,356.
At one note, individual dispatch is smaller (189 versus 208). Both need five
calls. These counts exclude worker execution and any extra lead checks. No
cost inference follows from command counts. Retain the single-read normal
board for simple jobs. Never delay a blocking note to make a bigger batch.
