# Testing a repair

The installed skill uses a **focused test** to check the reported problem and a
**regression suite** to catch damage elsewhere. Each check starts from the same
trusted plan. A failing command, timeout or working tree change prevents acceptance.

## For your own project

1. Reproduce the problem with a focused test. Confirm the failure is caused by
   the bug. Missing tools or an empty test run do not establish a reproduction.
2. Review the tests and choose a regression command. Keep the tests stable while
   changing the implementation. Use a disposable checkout if the code is untrusted.
3. Put a plan like the following in a project-relative file named loop-tests.json.
   Substitute your actual test names and sources. The example uses Python.

```json
{
  "focus": {"unittest": ["test_shop.Shop.test_replay"]},
  "regression": {"unittest": ["discover"]},
  "protect": ["test_shop.py", "probe.py"],
  "challenge": {
    "designer": "replace-with-actual-scout-session",
    "check": "balance-after-retry",
    "expected": 90,
    "command": ["python3", "-B", "probe.py"]
  }
}
```

The existing scout selects a case before the author starts. For example, start
with 100 coins and replay the same 10-coin purchase twice. The trusted probe
prints only `{"check":"balance-after-retry","actual":90}` using the observed
balance. Reset state for each run. Keep predictions outside the probe.
See [Test plan](RUNBOOK.md#test-plan) for limits and identity checks.
Migrate older plans before starting a new loop.

For another runner use separate argument arrays, for example
`["npm","test","--","shop"]` and `["npm","test"]`. The two commands must be
distinct. Standard input, pipes, shell wildcards and variable expansion are not
part of the plan format. Choose commands that exit nonzero when no tests run.
The built-in unittest adapter rejects empty and all-skipped runs, and any skipped
or expected-failure test in focus. Plain command arrays are not inspected.

Use `extra` for named checks after regression, in the order written. See the
[development plan](../tests/loop-tests.json) for a style check. Review all commands and
file references before use. They run with your local privileges. Never add keys
or private arguments. Only list stable test files under protect. Hashes detect
changes to these files and the plan. They cannot detect every change to a test's
dependencies or prove the test covers the right behavior.

## Run a pass

From the repository root with a local installation, use the actual session ID in
Claude Code. For a terminal-only experiment use a unique local ID. Save the
candidate as a clean local commit when authorized. Keep generated logs, outputs
and caches out of source control. The following illustrates a normal complex route.

```sh
S=.claude/skills/sonnet-team
python3 -B "$S/loop.py" start example-01 medium 36000 builder --route full --suite loop-tests.json
python3 -B "$S/loop.py" check --review /private/review.json example-01 85 reviewer 3000
python3 -B "$S/loop.py" status example-01
```

The example review score of 85 deliberately prevents acceptance. Supply the actual
independent score, reviewer name and estimated tokens used. Keep the same session ID.
Every pinned check requires an independent host result as described in
[Release evidence](RUNBOOK.md#release-evidence). Green tests alone cannot override repair.
After a repair commit, run check again with a fresh review. Each pinned attempt needs a new revision.
Use `cancel example-01` to stop. Just before delivery run
`python3 -B "$S/loop.py" verify example-01`. It exits 0 only for the accepted,
clean, pinned revision. It exits 1 for stale or unaccepted evidence and 2 for
invalid inputs. This read-only check never executes project tests. A historical
`status` entry alone cannot qualify a different checkout.
Next run `python3 -B "$S/loop.py" release example-01 /private/review.json` with
the exact successful review. Require review_bound. For browser work follow
the additional [final check](WEB-GAMES.md#play-report).

| Suite check exit | Meaning |
| --- | --- |
| 0 | All stages passed and the loop accepted the candidate. |
| 1 | Pass recorded without acceptance. Read status before retrying. |
| 2 | Invalid input, changed plan or other precondition failure. Investigate before retrying. |

Read the last history entry's tests array. Later stages are marked skipped after
the first failure. The stages share a five-minute timeout. A completed check
uses one pass, regardless of stage count. Each repair starts again at focus.
Only explicit check runs the tests. The Stop hook can remind the active lead once
per pass. It never executes project commands. Existing single-command sessions
can finish using the old API, which has no suite protections.

## For contributors to Sonnet Team

Run `python3 -B -m unittest tests.test_activation` to replay the same-name
collision, absent hooks and a full simulated browser release. The fixture
uses generated images, synthetic host events and a simulated browser receipt.
Use `preflight.py check --web` in the actual installed project for browser
availability. A real Claude Code session remains necessary to verify the hooks.

The full development suite needs Pillow and Node.js 18+ for image decoding
and the synthetic frame clock. Use `python3 -B benchmarks/verify_frames.py`
for an optional real browser smoke test with Playwright and its Chromium
binary installed. It exercises desktop and touch emulation with a progress bar.
This fixture does not benchmark game performance.

Use the trusted tests/loop-tests.json shipped in this repository. It includes a
focused set, full unittest discovery and the repository Python style check.
The deliberate bug in tests/fixture/shop.py is a negative control. Do not repair it.
Before publishing, verify a fresh install and an upgrade from the previous release
in separate temporary folders. Confirm custom files trigger a preflight conflict.
Use [benchmark replay](EVALUATION.md#benchmark-replay) separately for product claims.

## Blind playtest browser check

From the repository root on a development host with Python Playwright and
its matching Chromium installed, run the following command separately.

    python3 -B benchmarks/verify_playtest.py

This creates six temporary standalone fixtures, opens the generated ballot
offline and exercises the games, restart, voting, file download and scoring
at 1366 × 800 and a 360 × 740 touch viewport. It checks that an unpriced
fixture cannot qualify. It never uses a real player's ballot or calls a model.

For a browser release test, add this command under `extra` in a reviewed
suite and protect the script before starting the loop. The standard library
suite runs independently. Report a missing browser as unverified. Emulation
leaves physical device performance open.
