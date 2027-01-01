# Browser game pilot

Choose `web-game` for a small original browser game when testing this approach.
Keep `game` for Unity work. This pilot is a hypothesis about quality. Test
whether keeping the creative decisions with one person improves the game.

## One scout, one creative owner, one review

1. **Research once.** Use the normal scout. Inspect the actual brief, existing
   files and applicable references. Return one concrete opportunity, one risk,
   an approach and a way to test it. If an art guide already requires research,
   this same note covers it. Reuse it for retries unless evidence changes.
2. **Choose a direction.** The lead writes one sentence about the player
   experience. Identify the first input, its immediate feedback, the skill
   that improves with play, a loss condition and the reason to retry. Choose
   a focal object, a lighting or color rule and three features that must still
   read at phone size. Cut features that compete with that first experience.
3. **Build one playable slice.** The lead owns the core code, camera, input,
   art and UI. Start with a failing smoke check or a reproducible missing
   behavior. Get a complete start, play, fail and restart sequence working
   before adding menus, progression or effects. Keep one writer. No separate
   design committee. Respect the project's asset and tool constraints.
4. **Play and inspect.** Launch the real entry point. Try keyboard and touch
   when relevant. Watch the first 30 seconds without developer hints. Check
   the first action, fast motion, failure, immediate retry, resizing, background
   and resume. Capture the same starting, action and failure views at phone and
   desktop sizes. Check inputs against visible movement. Record errors, clamped
   elapsed time after pause and any frame spikes. Identify real devices separately.
5. **Refine and retest.** Select the largest observed problem. Change one thing,
   replay the same inputs and compare equivalent views. Keep the stronger
   version. Re-run the focused and regression checks. Never trade a broken
   control for a better still. Revert only your own experimental change.
6. **Independent review.** Only now send the review wave. Provide requirements,
   the runnable entry point, evidence and diff without the author's verdict.
   Ask for a concrete blocker and a replay step. If direct interaction is
   unavailable, identify the limitation and keep live play unverified. Repair
   within the same budget. Stop on a controller limit. Confirm the tested commit.

The planner returns the lead in creative_owner and lists the required actions
in before_review. Waves list subordinate workers. The host must actually run
the game and collect evidence. A reviewer's name or a JSON field cannot do it.
Estimate lead work when booking this pass. Never start a paid run implicitly.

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

## Matched rematch

Freeze the same prompt, skill snapshot, assets, model version, effort, starting
files, time limit and total cost allowance. Use fresh contexts. Compare solo,
the prior team workflow and this pilot on the same brief. Keep the racing guide
identical across arms. Run at least three trials per arm for an initial check
only when authorized. Shuffle labels and order. Log failed builds and retries.
Never reveal labels until preferences are recorded.

Play each entry for the same time. Record which one the player wants to replay
and why. Score visual identity, control feel, clarity and finish separately.
Also record test failures, time and cost. Reject a broken build. If the pilot
loses on preference, preserve the current default and isolate one variable for
the next comparison. A small rematch cannot establish general model superiority.

## Why test this

- [Anthropic on agent coordination](https://www.anthropic.com/research/multi-agent-research-system)
  discusses the cost of splitting work that shares context.
- [Anthropic on frontend evaluations](https://www.anthropic.com/research/harness-design-long-running-apps)
  describes inspecting and interacting with a rendered application during iteration.
- [Games User Research on playtesting](https://gamesuserresearch.com/five-essential-playtests-throughout-development/)
  describes early player observation with a playable slice.
- [MDN on browser animation timing](https://developer.mozilla.org/en-US/docs/Web/API/Window/requestAnimationFrame)
  explains why movement should account for elapsed time across displays.
