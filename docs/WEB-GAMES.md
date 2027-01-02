# Browser games

Use web-game for browsers and game for Unity. Keep one Sonnet writer.
Use the normal scout, runner and fresh critic. Add optional specialists only
for specific risks. Choose the player action, feedback, failure, retry and
one visual direction. Finish a playable slice before menus and extras.

For a new standalone game, confirm the target is missing and record
research.py RUN web-game --new-entry index.html --finding FACT --approach PLAN
--check TEST. Include relevant --source flags. Recheck research.new_entry before
writing. Stop on unexpected files. Existing builds require a baseline replay.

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
Recompute the digest after edits. Never invent IDs, observations or approval.
If evidence is missing, report incomplete. The planner checks consistency,
not identity or truth. Firmware, browser or device limits must be disclosed.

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

