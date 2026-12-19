/** The desktop mascot window. */
import { invoke } from "@tauri-apps/api/core";
import { listen } from "@tauri-apps/api/event";
import { currentMonitor, getCurrentWindow, LogicalSize, PhysicalPosition } from "@tauri-apps/api/window";
import { Character, type Quality } from "./pet/character.ts";
import { Machine, type Clip, type Reaction } from "./pet/machine.ts";
import { inQuietHours, interpret, type Snapshot } from "./pet/events.ts";

interface Settings {
  project: string | null; scale: number; quality: Quality; wander: boolean; reactions: boolean; bubbles: boolean;
  idle_actions: boolean; sleep_minutes: number; reduced_motion: boolean; quiet_from: string; quiet_to: string;
  critical_in_quiet: boolean; dnd: boolean; paused: boolean; click_through: boolean;
}

const win = getCurrentWindow();
const canvas = document.querySelector<HTMLCanvasElement>("#view")!;
const bubble = document.querySelector<HTMLElement>("#bubble")!;
const dot = document.querySelector<HTMLElement>("#dot")!;
const trace = (line: string) => void invoke("trace", { line });

let settings = await invoke<Settings>("get_settings");
let pet: Character;
try {
  pet = new Character(canvas);
  await pet.load();
} catch (error) {
  const box = document.querySelector<HTMLElement>("#fallback")!;
  box.textContent = "La mascotte 3D non può partire: WebGL non è disponibile (" + String(error) + "). Chiudi dall'icona nella barra di sistema.";
  box.hidden = false;
  trace("webgl-error " + String(error));
  void invoke("set_interactive", { on: true });
  void invoke("pet_ready");
  throw error;
}

const machine = new Machine(pet.durations);
let now = 0;
let lastActivity = 0;
let nextIdle = 15;
let nextWander = 45;
let walking = false;
let pointer = { x: -1e4, y: -1e4 };
let interactive = true;

function quiet(kind: Reaction["kind"]): boolean {
  if (kind === "click" || kind === "hover") return false;
  if (!settings.reactions || settings.paused) return true;
  const critical = kind === "conflict" || kind === "critical" || kind === "failure";
  if (settings.dnd || inQuietHours(settings.quiet_from, settings.quiet_to, new Date()))
    return !(critical && settings.critical_in_quiet);
  return false;
}

let bubbleTimer = 0, lastBubble = -1e9;
function say(text: string, important = false) {
  if (!settings.bubbles || (!important && now - lastBubble < 8)) return;
  lastBubble = now;
  bubble.textContent = text;
  bubble.hidden = false;
  clearTimeout(bubbleTimer);
  bubbleTimer = window.setTimeout(() => (bubble.hidden = true), 5500);
}

function react(r: Reaction & { message?: string }): boolean {
  if (quiet(r.kind)) return false;
  if (!machine.react(r, now)) return false;
  lastActivity = now;
  if (r.message) say(r.message, r.kind === "conflict" || r.kind === "failure");
  return true;
}

function wakeUp() {
  lastActivity = now;
  if (machine.base === "sleep") {
    machine.base = "idle";
    machine.react({ clip: "wake", kind: "hover" }, now);
  }
}

async function applySettings(next: Settings) {
  settings = { ...settings, ...next };
  pet.intensity = settings.reduced_motion ? 0.3 : 1;
  pet.paused = settings.paused;
  pet.setQuality(settings.quality);
  await win.setSize(new LogicalSize(Math.round(300 * settings.scale), Math.round(360 * settings.scale)));
  pet.resize();
}

// ---- Relay: ask only when its files changed, plus a slow refresh for staleness ----
let previous: Snapshot | null = null;
let relayBase: Clip = "idle";
let stamp = "", asked = -1e9, asking = false, online: boolean | null = null;
let suggested = -1e9;

/** Initiative: only for people who use the companion core (the snapshot carries `companion`), at most every 5 minutes. */
async function suggest(next: Snapshot) {
  if (!next.companion || !settings.reactions || now - suggested < 300) return;
  suggested = now;
  try {
    const shown = JSON.parse(await invoke<string>("relay_action", { action: "companion_suggest_json", note: "" })) as { text: string }[];
    for (const item of shown.slice(0, 1)) { say(item.text); trace("suggestion shown"); }
  } catch (error) { trace("suggest failed " + String(error).slice(0, 80)); }
}

async function poll() {
  if (asking || !settings.project) return;
  const current = await invoke<string>("stamp");
  if (current === stamp && now - asked < (online ? 30 : 5)) return;
  asking = true;
  asked = now;
  try {
    const next = await invoke<Snapshot>("snapshot", { since: previous?.initialized ? previous.seq : -1 });
    stamp = current;
    if (online === false) { previous = null; say("Relay è di nuovo raggiungibile."); }
    online = true;
    dot.hidden = true;
    const outcome = interpret(previous, next);
    relayBase = outcome.base;
    previous = next;
    trace(`snapshot seq=${next.seq} events=${next.events.map((e) => e.type).join(",")} base=${outcome.base}`);
    for (const r of outcome.reactions) { if (react(r)) trace(`reaction ${r.clip} (${r.kind})`); }
    void suggest(next);
  } catch (error) {
    if (online !== false) { say("Relay non è raggiungibile.", true); trace("offline " + String(error)); }
    online = false;
    relayBase = "idle";
    dot.hidden = false;
  } finally {
    asking = false;
  }
}
setInterval(() => void poll(), 1000);

// ---- wandering (opt-in): a short walk along the work area, then back to rest ----
async function wander() {
  walking = true;
  try {
    const monitor = await currentMonitor();
    if (!monitor) return;
    const from = await win.outerPosition(), size = await win.outerSize();
    const area = monitor.workArea;
    const distance = (60 + Math.random() * 120) * monitor.scaleFactor * (Math.random() < 0.5 ? -1 : 1);
    const min = area.position.x, max = area.position.x + area.size.width - size.width;
    const to = Math.round(Math.min(max, Math.max(min, from.x + distance)));
    if (Math.abs(to - from.x) < 30) return;
    const model = pet.scene.children.find((o) => o.type === "Group") ?? pet.scene;
    const speed = 55 * monitor.scaleFactor, begin = now, length = Math.abs(to - from.x) / speed;
    machine.base = "walk";
    trace("wander start");
    while (now - begin < length) {
      if (!settings.wander || settings.paused || machine.busy || machine.base !== "walk") break;
      const t = (now - begin) / length;
      model.rotation.y += (Math.sign(to - from.x) * 1.15 - model.rotation.y) * 0.25;
      await win.setPosition(new PhysicalPosition(Math.round(from.x + (to - from.x) * t), from.y));
      await new Promise((done) => setTimeout(done, 33));
    }
    for (let i = 0; i < 12; i++) {
      model.rotation.y *= 0.7;
      await new Promise((done) => setTimeout(done, 33));
    }
    model.rotation.y = 0;
  } finally {
    if (machine.base === "walk") machine.base = relayBase;
    walking = false;
    nextWander = now + 40 + Math.random() * 50;
  }
}

pet.onFrame = (t) => {
  now = t;
  const sleepy = settings.sleep_minutes > 0 && relayBase === "idle" && now - lastActivity > settings.sleep_minutes * 60;
  if (!walking) machine.base = sleepy ? "sleep" : relayBase;
  if (!machine.busy && machine.base === "idle" && !settings.paused && !walking) {
    if (settings.idle_actions && !settings.reduced_motion && now > nextIdle) {
      const pool: Clip[] = ["look_around", "look_around", "curious", "thinking", "happy"];
      machine.react({ clip: pool[Math.floor(Math.random() * pool.length)], kind: "idle" }, now);
      nextIdle = now + 14 + Math.random() * 22;
    } else if (settings.wander && !settings.reduced_motion && !settings.dnd && now > nextWander) {
      void wander();
    }
  }
  const clip = machine.clip(now);
  if (clip !== pet.playing) trace("clip " + clip);
  pet.play(clip);

  // native hit test: only the drawn character takes the mouse, the rest of the window lets it through
  if (!dragging && !settings.click_through) {
    const over = pet.hit(pointer.x, pointer.y) || pointer.x >= 0 && !bubble.hidden && within(bubble);
    if (over !== interactive) {
      interactive = over;
      void invoke("set_interactive", { on: over });
      if (over && !machine.busy) { wakeUp(); react({ clip: "curious", kind: "hover" }); }
    }
  }
};

function within(el: HTMLElement): boolean {
  const r = el.getBoundingClientRect();
  return pointer.x >= r.left && pointer.x <= r.right && pointer.y >= r.top && pointer.y <= r.bottom;
}

void listen<{ x: number; y: number }>("cursor", ({ payload }) => {
  pointer = payload;
  const cx = canvas.clientWidth / 2, cy = canvas.clientHeight * 0.4;
  const soft = (v: number) => v / (1 + Math.abs(v));
  pet.gaze.x = soft((payload.x - cx) / 260);
  pet.gaze.y = soft((cy - payload.y) / 260);
});
// Instant Access: the mascot mirrors what the launcher is really doing. Nothing here runs unless the launcher signals.
const LAUNCHER_CLIP: Record<string, { clip: "curious" | "thinking" | "happy" | "concern" | "attention"; kind: "click" | "activity" | "completion" | "failure" | "handoff" }> = {
  open: { clip: "curious", kind: "click" }, working: { clip: "thinking", kind: "activity" },
  done: { clip: "happy", kind: "completion" }, error: { clip: "concern", kind: "failure" }, approval: { clip: "attention", kind: "handoff" },
};
void listen<string>("launcher", ({ payload }) => {
  const r = LAUNCHER_CLIP[payload];
  if (!r) return;
  wakeUp();
  trace("launcher " + payload);
  machine.react(r, now);
});
void listen<Settings>("settings", ({ payload }) => {
  const projectChanged = payload.project !== settings.project;
  if (projectChanged) { previous = null; stamp = ""; asked = -1e9; online = null; }
  interactive = !payload.click_through;
  void applySettings(payload);
});

// ---- mouse: click = wave + quick panel, double click = dashboard, drag = move, right click = menu ----
let press: { x: number; y: number } | null = null;
let dragging = false, settle = 0, clickTimer = 0;

canvas.addEventListener("pointerdown", (e) => {
  if (e.button === 0) press = { x: e.clientX, y: e.clientY };
});
canvas.addEventListener("pointermove", (e) => {
  if (!press || dragging || Math.hypot(e.clientX - press.x, e.clientY - press.y) < 5) return;
  dragging = true;
  press = null;
  wakeUp();
  machine.hold("drag");
  trace("drag start");
  void win.startDragging();
  settle = window.setTimeout(endDrag, 1500);
});
void win.onMoved(() => {
  if (!dragging) return;
  clearTimeout(settle);
  settle = window.setTimeout(endDrag, 450);
});
function endDrag() {
  if (!dragging) return;
  dragging = false;
  machine.release(now);
  trace("drag end");
}
canvas.addEventListener("pointerup", (e) => {
  if (e.button !== 0 || !press) return;
  press = null;
  wakeUp();
  if (clickTimer) {
    clearTimeout(clickTimer);
    clickTimer = 0;
    trace("double click");
    void invoke("dashboard");
    return;
  }
  clickTimer = window.setTimeout(() => {
    clickTimer = 0;
    trace("click");
    react({ clip: "wave", kind: "click" });
    void invoke("panel", { view: "home" });
  }, 280);
});
addEventListener("contextmenu", (e) => {
  e.preventDefault();
  trace("context menu");
  void invoke("context_menu");
});
bubble.onclick = () => (bubble.hidden = true);

await applySettings(settings);
pet.start();
requestAnimationFrame(() => {
  void invoke("pet_ready");
  trace("ready");
});
setTimeout(() => react({ clip: "wake", kind: "click" }), 400);
