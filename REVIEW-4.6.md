# Sonnet Team 4.6 engineering review

**Decision.** Continue offline development. Hold v5 certification. The largest
remaining design risk is a silent trade between coverage and budget. The
largest evidence gap is real task quality per dollar.

This is a self-review of the release candidates using an agent engineering
perspective. It has no Anthropic affiliation or independent sign-off. The
offline harness uses synthetic reviewer identities and scores to exercise
the controller. No live model, browser or player result is claimed.

## Findings in priority order

| Priority | Finding and evidence | Recommended change and acceptance test |
|---|---|---|
| P1 | In a fresh repository with a valid research note and no comparison history, balanced complex planning reserved 14,000 estimated worker tokens for full delivery. With 12,000 remaining it chose compact. This documented fallback in team.py is independent of the historical qualification in routing.py. | In 4.7 distinguish qualified, budget-limited and explicitly requested routes. Default to a stop when an unqualified reduction would change required coverage. Test 11,999, 12,000, 13,999 and 14,000 with fresh, stale and suspended evidence. Preserve high-risk protections. |
| P1 | A reviewer name different from the author and a supplied score can satisfy loop.py alongside passing tests. gate.py checks recorded model families. Neither establishes that a genuinely separate reviewer graded a blind artifact or that exactly one lead ran. | Before v5 bind independent review records to the candidate revision, acceptance checks and actual host session records. Test missing, reused and wrong-revision evidence. |
| P1 | Unpriced planning can dispatch without a reference. The 49% reservation ceiling applies to matched priced work. It cannot prove the final all-in cost per accepted task. | Keep unpriced runs out of parity claims. Reconcile all attempts with receipts, including failed launches, retries, tools and lead context. Retain the strict below-half test. |
| P2 | Replay catches inconsistent scalar checks, but the probe supplies its own expected value. A wrong expectation can reproduce twice. Exit 1 alone also cannot prove that a saved lesson identifies the cause. | Add a known-good control and hidden fixtures for each defect family. Measure missed defects and false blockers separately. Require manual evidence for visual defects or non-repeatable actions. |
| P2 | A lesson follows the selected source and protected suite. A change to an unpinned dependency can invalidate the reasoning. | Add dependency fingerprints for cross-file repairs and test an unchanged caller with a changed dependency. Until then use reminders as test suggestions only. |
| P2 | The main workflow is about 1,400 words before optional guidance. Smaller packets do not account for that fixed cost. | Move rarely used procedures behind explicit task conditions. Compare total input, cache, output and accepted-task cost under identical conditions. |

## Subsystem review

- **Research and team structure.** Keep one research pass, one Sonnet owner
  and 28 selectable Haiku profiles. Recheck source freshness on externally
  changing facts. Local profile validation cannot verify actual host dispatch.
- **Planning and spending.** Mandatory focus checks and high-risk routes are
  valuable. The high-risk complex fixture stopped at 12,000 and kept full
  coverage at 18,000. Keep effort experiments separate from defaults.
- **Coordination.** File reservations, scoped packets and explicit acknowledgments
  fit concurrent work. They depend on declared paths and trusted role labels.
  Keep the hub optional for single-writer work.
- **Review, repair and memory.** Keep the bounded stop hook, pinned tests and
  changed-approach reminder. Replaying a seeded double debit and clearing its
  clean control tests the mechanism. It does not measure reviewer intelligence.
  Test expiry, dirty state, changed source, protected-test drift and removal.
- **Creative work and evaluation.** Keep one game writer and the blind ballot.
  Real touch input, responsive layout, visual preference and cost remain open.
  Run the three-pair pilot before ten independent confirmation pairs. Keep
  that result separate from the 30-task, three-repeat Opus Team comparison.
- **Installation and release.** Upgrade backups, profile checks and a second
  dry run protect local edits. Before release, also exercise interrupted
  upgrades and rollback on a disposable project. Do not publish private logs.

## Next decision

Prioritize route provenance in 4.7 and interruption and failure testing in
4.8. Defer performance claims until independent evidence is available.
No additional standing Sonnet or reviewer is justified by these fixtures.
