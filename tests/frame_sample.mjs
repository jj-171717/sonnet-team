// Synthetic animation clock for the sampler's happy path and interruption handling.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { runInNewContext } from "node:vm";

function harness() {
  const events = new EventTarget();
  let tick;
  const context = {
    document: events, innerWidth: 360, innerHeight: 740,
    setTimeout, clearTimeout, cancelAnimationFrame() {},
    requestAnimationFrame(fn) { tick = fn; },
    addEventListener: events.addEventListener.bind(events),
    removeEventListener: events.removeEventListener.bind(events)
  };
  const script = readFileSync(new URL("../skill/frame_sample.js", import.meta.url), "utf8");
  const sample = runInNewContext(script, context);
  return { events, step: t => tick(t), result: sample({device:"emulated", action:"fixture"}) };
}

const clock = harness();
for (let t = 0; t <= 2500; t += 20) clock.step(t);
const timing = await clock.result;
assert.equal(timing.frame_ms.length, 125);
assert(timing.frame_ms.every(v => v === 20));
for (const name of ["resize", "visibilitychange"]) {
  const test = harness();
  test.events.dispatchEvent(new Event(name));
  await assert.rejects(test.result, /changed/);
}
console.log("Synthetic frame clock, resize and visibility checks passed.");
