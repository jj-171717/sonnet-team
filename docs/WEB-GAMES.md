# Browser games

Use web-game for browsers and game for Unity. Keep one Sonnet writer.
Use the normal scout, runner and fresh critic. Add optional specialists only
for specific risks. Choose the player action, feedback, failure, retry and
one visual direction. Finish a playable slice before menus and extras.

For a new standalone game, confirm the target is missing and record
research.py RUN web-game --new-entry index.html --finding FACT --approach PLAN
--check TEST. Include relevant --source flags. Recheck research.new_entry before
writing. Stop on unexpected files. Existing builds require a baseline replay.

## Verified browser session

Require preflight ready SID --web per RUNBOOK.md before the scout. The probe
checks local desktop and emulated phone interaction and timing with a simple
page. Only the final game captures can measure game performance.

- Use the exact host session SID as author, writer and loop session. At start
  pin each promised feature separately, for example `--feature restart --feature mute`.
  Do this before producing the build. Keep trusted test and probe scripts in the project.
- Commit a clean candidate locally when authorized. Keep a separate private
  evidence folder per commit. Launch st-runner first. Use its hook ID as runner.
  Have the runner exercise every promise. Use the same commit for st-critical.
- Give st-critical the current diff, tests, complete feature checklist, both
  absolute capture paths and the required review fields. Instruct it to use
  Read for both original images, report any unread material and return plain
  JSON. Include runner observations and failures without the author's opinion.
  If defects remain, choose repair and list them in the report's issues field.
- Wait for worker-ID.json and review-ID.json in the session evidence directory.
  Use the critic's actual ID as reviewer. Use the exact hook-generated review
  file for both check and release. It normalizes the observed agent output,
  model and output tokens for the existing checker. It is not a billing receipt.
- An approval report also requires `"features":{"restart":"Returned to grid after finish","mute":"Sound stopped and resumed"}`
  with exactly your pinned names and concrete observations, plus `"open_findings":[]`.
  Test each claim on the current revision. Label untested items and deferred
  findings in the repair report and final answer. The script checks structure
  and evidence identities. A reviewer must judge the observations themselves.

## First playable deadline

Use one RUN throughout. In the first plan set --game-minutes to the agreed
whole-minute limit (default 60). The planner stores Unix timestamps in the
local Git ledger. It cannot interrupt running workers. The lead must enforce
the cutoffs, keep workers in the foreground and check host wait limits.

| Share of time elapsed | 60-minute case | Required action |
|---|---:|---|
| 30% | 18 min | Save a playable file. Drop optional features first. |
| 55% | 33 min | Finish runner checks and a fresh independent review. |
| 75% | 45 min | Freeze edits after at most two consolidated repairs. |
| 100% | 60 min | Finish retest and fresh review or report incomplete. |

Before production edits pin trusted tests per RUNBOOK.md. Have the scout select
an independent, repeatable action such as a seeded side impact. Measure the
outcome on the playable build. The suite challenge is separate from the
play report’s visual challenge text. Start with medium or
hard and append --web-run RUN. Use the actual Sonnet session SID as author and
writer. Without a trusted suite or original reviewer record report incomplete.
For each clean commit create a private evidence folder keyed by RUN and SHA.
Keep reports and screenshots there. Use only this revision's evidence. Run

    python3 -B "$S/loop.py" check --review REVIEW --play-report REPORT SID SCORE REVIEWER SPENT

Use the host review format in RUNBOOK.md. Copy its decision and reviewer ID
into REPORT. For repair require continue and plan again with --failures 1,
then --failures 2 only before 55% elapsed and with sufficient remaining budget.
Use the same --play-report REPORT in each corresponding planner call.
If the critic approves but a pinned test fails, keep the original approval
report unchanged and use the failed stage to guide the repair. Replan with
--failures as above. Never treat that approval alone as acceptance.
Rerun all tests with a new reviewer on each changed build. Never reset the
clock. After approval require verify, release and the --verified plan.
Missing evidence, exhausted attempts or any outstanding repair means incomplete.

For racing, independently check car-to-car impact and wall recovery, grid
fairness, timing gaps, steering after impact and lane transitions. Tap each
button, finish a touch race and compare the HUD to rendered scene geometry.
Record FPS, p95 frame time, draw calls, memory and device or mark UNKNOWN.
Do not infer physical device performance from emulation.
Use fresh desktop and phone captures for start, action, failure and retry.
Test keyboard, touch, resize, tab resume, frame timing and console errors.
Label emulation and missing evidence. Never claim manual play from scripts.

## Play report

Use --play-report PATH for both repair attempts and --verified. Keep reports
outside the checkout. Use run, entry (project-relative HTML path), sha256
of that file, writer, runner and reviewer (lead and two separate worker session IDs).
For a repair include decision set to repair and issues containing the one
consolidated reviewer request. For final acceptance use decision set to
approve and checks containing primary_input, hard_case, restart, desktop,
touch. Each needs {"passed":true,"evidence":"specific observed result"}.
Include frames with desktop and phone paths to different local PNG or JPEG captures
(absolute or relative to the project root). Include visual with concrete observations for
composition, motion, hierarchy, touch, responsiveness and consistency. Record challenge
as the independent critic’s strongest concern and replay outcome. Inspect actual
rendered output and use interaction for motion. File signatures and distinct bytes
cannot establish visual quality. For a visual HTML feature use --visual and the
same evidence, interpreting restart as reopening or resetting the flow.
Start the static HTML loop with --visual-run RUN instead of --web-run RUN.
Include --play-report at check. After verify and release repeat the original
plan with --visual --verified --play-report PATH. For games use web-game
--verified --play-report PATH. Both require complete for the same build and
review. Finalization dispatches no workers. Fix missing evidence before retrying.
Recompute the digest after edits. Never invent IDs, observations or approval.
If evidence is missing, report incomplete. The planner checks consistency,
not identity or truth. Firmware, browser or device limits must be disclosed.

## Frame sampling

Use Python with Pillow for visual validation. Save single-frame PNG or JPEG
viewport screenshots at CSS scale, up to 12 megapixels and 16 MB each. Use a
desktop view at least 800 × 480 and a phone with a short side of 240–600 and
a long side of at least 480. The validator rejects uniform or undecodable
images. A human or independent critic still needs to judge composition and play.

For web-game approval capture at both sizes on the same build. Add performance
to the report with desktop and phone keys. Use the installed frame_sample.js
function on the active page. For example, in Python Playwright, after starting
gameplay in a visible phone viewport, with S set to the installed skill path:

```python
sample = (Path(S) / "frame_sample.js").read_text()
phone = page.evaluate(sample, {"device": "emulated", "action": "exit left bend"})
page.screenshot(path="phone.png", scale="css")
```

Record the returned object verbatim under performance.phone. Repeat with
device desktop under performance.desktop. Use physical only for a real phone.
Both samples need a nonempty action, viewport [width,height] matching the image,
and frame_ms with 20–4096 positive requestAnimationFrame intervals totaling
2–15 seconds. The helper targets 2.5 seconds and aborts on resize or loss of
visibility. Keep gameplay moving while measuring. Missing data means incomplete.
Static HTML features using --visual require screenshots only for this step.

The loop derives callback FPS and nearest-rank p95 frame time. These measure
browser scheduling, not GPU throughput or human perception. Report the browser,
hardware and emulation separately. If the task specifies targets, pin them at
loop.py start alongside --web-run with --min-fps and/or --max-p95-ms. Both
views must meet them. With no targets report measurements only. Send failures
through the normal bounded repair path. Do not copy timing data between builds.

## Racing example

For a browser racer using [Broom Broom](https://github.com/jj-171717/broom-broom),
check the activation name `mobile-racing-art` and the agreed scope. It targets
Unity mobile racing. Reuse its player action, road cue, silhouette and visibility
rules. Preserve the Sculta requirement for 3D modeling if that guide is active.
Do not treat a Unity sample as a browser dependency. Use original assets.

Pick one corner and one driving decision. Can a new player see the bend in
time, steer into it, feel the car respond and understand a missed line?
Capture that corner at the same speed before and after each change. Compare
road contrast, car silhouette and HUD overlap in motion. Replay held input
at different refresh rates and after tab resume. Fix camera lag or unreadable
turns before adding scenery. A browser screenshot cannot prove phone performance.

