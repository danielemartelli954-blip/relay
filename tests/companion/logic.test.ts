import { test } from "node:test";
import assert from "node:assert/strict";
import { Machine } from "../../companion-desktop/src/pet/machine.ts";
import { interpret, inQuietHours, type Snapshot } from "../../companion-desktop/src/pet/events.ts";

const d = new Proxy({}, { get: () => 2 }) as Record<string, number>;
const snap = (over: Partial<Snapshot> = {}): Snapshot => ({
  schema: 1, project: "demo", initialized: true, seq: 0, events: [],
  sessions: { active: 0, waiting: 0, idle: 0, paused: 0, stale: 0 }, conflicts: 0, stale_facts: 0,
  autopilot: false, tasks: { open: 0, current: null, high: [] }, ...over,
});

test("a conflict alert is not interrupted by an idle action or a click", () => {
  const m = new Machine(d);
  assert.ok(m.react({ clip: "attention", kind: "conflict" }, 0));
  assert.ok(!m.react({ clip: "look_around", kind: "idle" }, 0.5));
  assert.ok(!m.react({ clip: "wave", kind: "click" }, 1));
  assert.equal(m.clip(1.5), "attention");
});

test("a reaction ends and returns to the base clip", () => {
  const m = new Machine(d);
  m.base = "working";
  m.react({ clip: "celebrate", kind: "completion" }, 0);
  assert.equal(m.clip(1.9), "celebrate");
  assert.equal(m.clip(2.1), "working");
});

test("chained clips play in order", () => {
  const m = new Machine(d);
  m.react({ clip: "curious", kind: "handoff", then: ["happy"] }, 0);
  assert.equal(m.clip(3), "happy");
  assert.equal(m.clip(4.1), "idle");
});

test("cooldown suppresses a repeated event animation", () => {
  const m = new Machine(d);
  assert.ok(m.react({ clip: "attention", kind: "conflict" }, 0));
  m.clip(10);
  assert.ok(!m.react({ clip: "attention", kind: "conflict" }, 10));
  assert.ok(m.react({ clip: "attention", kind: "conflict" }, 31));
});

test("drag overrides everything and lands on release", () => {
  const m = new Machine(d);
  m.react({ clip: "attention", kind: "conflict" }, 0);
  m.hold("drag");
  assert.ok(!m.react({ clip: "concern", kind: "failure" }, 1));
  assert.equal(m.clip(100), "drag");
  m.release(100);
  assert.equal(m.clip(101), "landing");
  assert.equal(m.clip(103), "idle");
});

test("the first snapshot replays nothing", () => {
  const out = interpret(null, snap({ seq: 3, events: [{ seq: 3, type: "task_completed" }] }));
  assert.deepEqual(out.reactions, []);
});

test("new events map to clips, old and unknown ones do not", () => {
  const out = interpret(snap({ seq: 2 }), snap({ seq: 5, events: [
    { seq: 2, type: "task_completed" }, { seq: 3, type: "handoff_created" },
    { seq: 4, type: "session_heartbeat" }, { seq: 5, type: "handoff_created" },
  ] }));
  assert.deepEqual(out.reactions.map((r) => r.clip), ["handoff"]);
});

test("verification is concern only when the event says it failed", () => {
  const ok = interpret(snap(), snap({ seq: 1, events: [{ seq: 1, type: "verification_completed" }] }));
  const bad = interpret(snap(), snap({ seq: 1, events: [{ seq: 1, type: "verification_completed", failed: true }] }));
  assert.equal(ok.reactions[0].clip, "celebrate");
  assert.equal(bad.reactions[0].clip, "concern");
});

test("base clip follows session state, waiting first", () => {
  const s = { active: 2, waiting: 1, idle: 0, paused: 0, stale: 0 };
  assert.equal(interpret(null, snap({ sessions: s })).base, "waiting");
  assert.equal(interpret(null, snap({ sessions: { ...s, waiting: 0 } })).base, "working");
  assert.equal(interpret(null, snap({ autopilot: true })).base, "scan");
  assert.equal(interpret(null, snap({ sessions: { ...s, waiting: 0, active: 0, paused: 1 } })).base, "idle");
});

test("stale facts going up makes it think; a new high task gets attention", () => {
  const out = interpret(snap(), snap({ stale_facts: 2, tasks: { open: 1, current: "x", high: ["fix login"] } }));
  assert.deepEqual(out.reactions.map((r) => r.clip), ["thinking", "attention"]);
});

test("quiet hours, also across midnight", () => {
  const at = (h: number) => new Date(2026, 0, 1, h, 30);
  assert.ok(inQuietHours("22:00", "08:00", at(23)));
  assert.ok(inQuietHours("22:00", "08:00", at(7)));
  assert.ok(!inQuietHours("22:00", "08:00", at(12)));
  assert.ok(!inQuietHours("", "", at(12)));
});

test("the companion core: approval waiting, suggestions, acting and the stop button", () => {
  const c = (over = {}) => ({ pending: 0, suggestions: 0, acting: false, stopped: false, ...over });
  const before = snap({ companion: c() });
  const approval = interpret(before, snap({ companion: c({ pending: 1 }) }));
  assert.equal(approval.base, "waiting");
  assert.equal(approval.reactions[0].message, "Un'azione aspetta la tua approvazione.");
  const idea = interpret(before, snap({ companion: c({ suggestions: 1 }) }));
  assert.equal(idea.reactions[0].message, "Ho un suggerimento per te.");
  assert.equal(interpret(before, snap({ companion: c({ acting: true }) })).base, "working");
  // the stop button wins over a running session and a pending approval
  const stopped = interpret(before, snap({ sessions: { active: 2, waiting: 1, idle: 0, paused: 0, stale: 0 }, companion: c({ stopped: true, pending: 1 }) }));
  assert.equal(stopped.base, "idle");
  // old snapshots without the field still work, and the first snapshot never replays anything
  assert.equal(interpret(snap(), snap()).reactions.length, 0);
  assert.equal(interpret(null, snap({ companion: c({ pending: 3, suggestions: 3 }) })).reactions.length, 0);
});
