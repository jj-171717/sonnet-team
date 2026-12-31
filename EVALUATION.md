# Can the hybrid team match Opus?

The production workflow uses Sonnet and Haiku only. This is a target, not a result.

1. Freeze 30 unseen tasks from real projects before tuning. Use six each for bug
   fixes, cross-file features, mobile performance, game economy and regression review.
   Lock starting revisions, device profiles, hidden checks and timeouts. Keep a
   separate development set. Use benchmark.csv only as a smoke test.
2. Compare Sonnet alone, the v2 commit e43a835, v3 Eco and v3 Balanced. Use existing
   Opus results only when the exact task, starting revision and checks match.
   Otherwise mark parity unknown until an independently authorized baseline exists.
   Never invoke Opus inside this workflow.
3. Run three clean trials per task and arm in randomized order. Log model IDs,
   effort, commits, tool permissions, retries, elapsed time, token counts, provider
   cost and test output. Disable global overrides. Count timeouts as failures.
4. Blind reviewers to the arm. Score correctness 60, regressions 20, maintainability
   10 and task-specific user experience 10. Critical regressions score zero.
   Average repeats per task. Report paired score differences, first-pass success,
   median cost per accepted task and p95 time. Bootstrap paired tasks 10,000 times.
5. Call performance comparable only if the lower 95% confidence bound on the mean
   score difference versus Opus is at least -3 points, with no critical regressions.
   Report exceeding Opus only if that lower bound is positive. Separately target
   half the measured cost per accepted task. Never infer subscription savings.
6. On the development set remove planner, engineer and auditor one at a time.
   Keep the cheapest routing that preserves quality. Investigate red tests,
   missed edge cases and reviewer disagreement. Recheck on fresh held-out tasks.

## Numeric screening

Use the paired CSV format in README.md with a critical column (0 or 1) on every
row. Use hybrid for the candidate version, opus for archived matching results.
Run python3 gate.py paired.csv on 30 distinct tasks with three matched repetitions
each. The script resamples task means 10,000 times with a fixed seed, evaluates
the lower percentile bound against -3 points, rejects any candidate critical
regression and requires total USD per accepted task below 50% of the reference.
Include costs of failed runs. Verify blinded grading, provenance, category mix,
identical conditions and real model identity separately before any parity claim.
Synthetic unit tests are only checks of this calculation.
