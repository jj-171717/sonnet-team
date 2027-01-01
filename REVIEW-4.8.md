# Sonnet Team 4.8 engineering review

**Decision.** Continue offline evaluation. Keep the candidate separate from
v5 approval. This is a maintainer self-review using local fixtures. There was
no external review, provider billing or model execution.

| Risk observed in 4.7 | Change in 4.8 | Verification |
|---|---|---|
| Two check invocations could both execute commands before the database accepted just one result. | Reserve a pass in SQLite before running the first command. Keep unrelated sessions free during testing. | Launch a slow check and submit another. The second stops before running its command. |
| A controller crash could lose the attempt. | Save the attempt ID, revision, start time, reviewer and estimate. Require explicit recovery for the matching ID. | Kill the controller. Check that the stale ID fails, the correct ID charges once and duplicate recovery fails. |
| Cancellation could let later stages run. | Recheck the reservation at stage boundaries and reject late results. | Cancel during focus. The regression marker stays absent and the cancellation remains recorded. |
| Reusing a session name, revision and test suite could allow an old approval to pass. | Bind reviews to a fresh per-start ID and serialize release checks with session changes. | Restart at the same commit and reject the previous record. |
| Direct writes could truncate a working file during an upgrade. | Flush a sibling temporary file and replace the target atomically. | Inject a replacement failure. Verify unchanged original bytes and cleanup. |

## Remaining limits

- Recovery is explicit. Check actual processes and external side effects before
  retrying. No local controller can reverse a purchase or prove remote billing.
- Atomic replacement covers one file. An interrupted multi-file upgrade can
  leave mixed versions. Finish installation and verify profiles before use.
- Run IDs detect stale evidence. They cannot authenticate a fabricated host
  export. Verify identity and billing provenance independently for release.
- Keep one lead, one scout pass, scoped workers and the existing coverage
  rules. No added agent or periodic background task is required.

For 4.9 audit a sample of successes, all failures and the matching criteria
for the reference archive. Continue to withhold quality and cost claims
until authorized live evidence exists.
