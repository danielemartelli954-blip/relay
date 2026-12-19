/** Quick panel, settings and first-run welcome, in one small window. */
import { invoke } from "@tauri-apps/api/core";
import { listen } from "@tauri-apps/api/event";
import { getCurrentWindow } from "@tauri-apps/api/window";
import type { Snapshot } from "./pet/events.ts";

type Settings = Record<string, unknown>;
const $ = <T extends HTMLElement = HTMLElement>(id: string) => document.getElementById(id) as unknown as T;
const output = $("output");

function show(view: string) {
  for (const s of document.querySelectorAll("section")) s.hidden = s.id !== view;
  if (view === "home") void refresh();
  if (view === "launcher") void openLauncher();
}

// ---- Instant Access launcher -------------------------------------------------------------------------------------
const ask = $<HTMLInputElement>("ask");
let busy = false;
let pendingId = "";
let stoppedHere = false;

const signal = (kind: string) => void invoke("launcher_signal", { kind });
function parse(text: unknown): Record<string, any> | null {
  try { return JSON.parse(String(text)); } catch { return null; }
}

async function openLauncher() {
  // The input is usable before anything else is read: focus first, context afterwards.
  $("answer").hidden = true; $("approval").hidden = true; $("more").hidden = true; $("tag").hidden = true;
  ask.value = ""; ask.focus();
  void invoke("trace", { line: "launcher input focused " + Date.now() });
  signal("open");
  const chips = $("ctx");
  chips.replaceChildren();
  const data = parse(await invoke<string>("ia_context", { clipboard: false }).catch(() => "")) ;
  if (!data) return;
  const name = (k: string) => ({ project: "progetto", task: "task", app: "app", intents: "obiettivi", selected: "selezione" } as Record<string, string>)[k];
  for (const [key, item] of Object.entries<any>(data.context)) {
    if (!name(key) || item.confidence === "unavailable" && key !== "app") continue;
    const chip = document.createElement("span");
    const v = key === "app" ? (item.value ? `${item.value.process} · ${item.value.title}`.slice(0, 40) : "non condivisa")
      : Array.isArray(item.value) ? item.value.join(", ") : String(item.value ?? "");
    if (!v) continue;
    chip.className = "chip " + item.confidence;
    chip.title = `${item.confidence}: ${item.source}`;
    chip.textContent = `${name(key)}: ${v.slice(0, 40)}`;
    chips.append(chip);
  }
}

function render(data: Record<string, any> | null, fallback: string) {
  const answer = $("answer"), tag = $("tag"), approval = $("approval"), more = $("more");
  approval.hidden = true;
  if (!data) { answer.textContent = fallback.slice(0, 1500); answer.hidden = false; signal("error"); return; }
  const step = data.steps?.[0]?.result;
  const body = data.status === "done" ? (step?.answer ?? step?.output ?? "Fatto.") : (data.reason || data.status);
  answer.textContent = String(body).trim().slice(0, 6000);
  answer.hidden = false;
  tag.textContent = [data.category, data.path, data.status, data.ms ? data.ms + " ms" : ""].filter(Boolean).join(" · ");
  tag.hidden = false;
  $("detail").textContent = JSON.stringify(data, null, 2).slice(0, 8000);
  more.hidden = false;
  if (data.status === "awaiting_approval" && data.id) { pendingId = data.id; approval.hidden = false; signal("approval"); }
  else signal(data.status === "done" ? "done" : "error");
}

async function submit(text: string) {
  if (busy || !text.trim()) return;
  busy = true; ask.disabled = true;
  $("stop").hidden = false; $("answer").hidden = true; $("approval").hidden = true;
  signal("working");
  const clip = $<HTMLInputElement>("useclip").checked;
  let raw: unknown;
  try { raw = await invoke<string>("ia_ask", { text, clipboard: clip }); } catch (e) { raw = e; }
  const first = parse(raw);
  if (first && first.status === "refused" && first.path === "none") {
    // No rule and no AI provider took it: the tutor answers what it honestly can, locally, and says what it cannot do.
    let t: unknown;
    try { t = await invoke<string>("tutor_ask", { text, clipboard: clip }); } catch (e) { t = e; }
    const tutor = parse(t);
    if (tutor && typeof tutor.text === "string") {
      $("answer").textContent = tutor.text.trim().slice(0, 6000); $("answer").hidden = false;
      $("tag").textContent = ["tutor", tutor.mode, "livello " + tutor.level, tutor.provider?.provider ? "provider " + tutor.provider.provider : "nessun provider"].join(" · ");
      $("tag").hidden = false;
      $("detail").textContent = JSON.stringify(tutor, null, 2).slice(0, 8000); $("more").hidden = false;
      signal("done");
    } else render(first, String(raw));
  } else render(first, String(raw));
  busy = false; ask.disabled = false; $("stop").hidden = true; ask.focus();
  // A Stop leaves the stop flag set; clear it now that the stopped request has ended.
  if (stoppedHere) { stoppedHere = false; void invoke("relay_action", { action: "companion_resume", note: "" }).catch(() => {}); }
}
ask.addEventListener("keydown", (e) => { if (e.key === "Enter") void submit(ask.value); });
for (const b of document.querySelectorAll<HTMLButtonElement>("#quick [data-q]"))
  b.onclick = () => { ask.value = b.dataset.q!; ask.focus(); if (b.dataset.run) void submit(ask.value); };
$("stop").onclick = () => { stoppedHere = true; void invoke("relay_action", { action: "companion_halt", note: "" }); };
const decide = async (approve: boolean) => {
  $("approval").hidden = true; signal("working");
  let raw: unknown;
  try { raw = await invoke<string>("ia_approve", { id: pendingId, approve }); } catch (e) { raw = e; }
  const data = parse(raw);
  if (approve) render(data, String(raw)); else { $("answer").textContent = "Rifiutato."; signal("done"); }
};
$("yes").onclick = () => void decide(true);
$("no").onclick = () => void decide(false);

const el_not_active = (id: string) => document.activeElement !== document.getElementById(id);
function fill(s: Settings) {
  document.documentElement.dataset.theme = String(s.theme);
  for (const el of document.querySelectorAll<HTMLInputElement | HTMLSelectElement>("[data-key]")) {
    const value = s[el.dataset.key!];
    if (value === undefined || el === document.activeElement) continue;
    if (el instanceof HTMLInputElement && el.type === "checkbox") el.checked = !!value;
    else el.value = String(value ?? "");
  }
  if (typeof s.launcher_shortcut === "string" && el_not_active("shortcut")) $<HTMLInputElement>("shortcut").value = s.launcher_shortcut;
  if ("autostart" in s) $<HTMLInputElement>("autostart").checked = !!s.autostart;
  if ("config_dir" in s) $("config").textContent = String(s.config_dir);
}

async function refresh() {
  const warnings = $("warnings");
  warnings.hidden = true;
  const settings = await invoke<Settings>("get_settings");
  if (!settings.project) {
    $("project").textContent = "nessuno";
    $("relay").textContent = "scegli un progetto";
    return;
  }
  try {
    const s = await invoke<Snapshot>("snapshot", { since: -1 });
    $("project").textContent = s.project;
    $("relay").textContent = s.initialized ? "connesso" : "connesso, progetto non inizializzato";
    const parts = [
      [s.sessions.active, "al lavoro"], [s.sessions.waiting, "in attesa di te"], [s.sessions.idle, "ferme"],
      [s.sessions.paused, "in pausa"], [s.sessions.stale, "silenziose"],
    ].filter(([n]) => n).map(([n, what]) => `${n} ${what}`);
    $("sessions").textContent = parts.join(", ") || "nessuna";
    $("task").textContent = s.tasks.current ?? (s.tasks.open ? `${s.tasks.open} aperti` : "nessuno");
    $("autopilot").textContent = s.autopilot ? "attivo" : "spento";
    const notes: string[] = [];
    if (s.conflicts) notes.push(`${s.conflicts} conflitt${s.conflicts === 1 ? "o" : "i"} tra sessioni`);
    if (s.stale_facts) notes.push(`${s.stale_facts} fatt${s.stale_facts === 1 ? "o obsoleto" : "i obsoleti"}`);
    warnings.textContent = notes.join(" · ");
    warnings.hidden = !notes.length;
  } catch (error) {
    $("relay").textContent = "non raggiungibile: " + String(error).slice(0, 200);
    for (const id of ["sessions", "task", "autopilot"]) $(id).textContent = "—";
  }
}

for (const b of document.querySelectorAll<HTMLButtonElement>("[data-action]"))
  b.onclick = async () => {
    const note = $<HTMLInputElement>("note");
    output.hidden = false;
    output.textContent = "…";
    b.disabled = true;
    try {
      output.textContent = (await invoke<string>("relay_action", { action: b.dataset.action, note: note.value })).trim() || "Fatto.";
      if (b.dataset.action === "save") note.value = "";
    } catch (error) {
      output.textContent = String(error);
    } finally {
      b.disabled = false;
      void refresh();
    }
  };
for (const b of document.querySelectorAll<HTMLButtonElement>("[data-go]")) b.onclick = () => show(b.dataset.go!);
for (const el of document.querySelectorAll<HTMLInputElement | HTMLSelectElement>("[data-key]"))
  el.onchange = () => {
    const value = el instanceof HTMLInputElement && el.type === "checkbox" ? el.checked
      : el.dataset.number !== undefined ? Number(el.value) : el.value;
    void invoke("set_settings", { patch: { [el.dataset.key!]: value } });
  };
$<HTMLInputElement>("autostart").onchange = async (e) => {
  const box = e.target as HTMLInputElement;
  try { await invoke("set_autostart", { enabled: box.checked }); } catch { box.checked = !box.checked; }
};
const shortcut = $<HTMLInputElement>("shortcut");
shortcut.onchange = async () => {
  try { await invoke("set_launcher_shortcut", { shortcut: shortcut.value }); $("shortcutnote").textContent = "Scorciatoia attiva: " + shortcut.value; }
  catch (e) { $("shortcutnote").textContent = String(e); }
};
const hide = () => void invoke("hide_panel");
const finish = () => { void invoke("set_settings", { patch: { welcomed: true } }); hide(); };
$("close").onclick = hide;
$("dashboard").onclick = () => void invoke("dashboard");
$("pick").onclick = $("pick2").onclick = () => void invoke("pick_project");
$("done").onclick = $("skip").onclick = finish;
$("off").onclick = () => { finish(); void getCurrentWindow().hide(); };
addEventListener("keydown", (e) => { if (e.key === "Escape") hide(); });

void listen<string>("view", ({ payload }) => { show(payload); void invoke<Settings>("get_settings").then(fill); });
void listen<Settings>("settings", ({ payload }) => fill(payload));
void invoke<Settings>("get_settings").then((s) => { fill(s); if (!s.welcomed) show("welcome"); });
