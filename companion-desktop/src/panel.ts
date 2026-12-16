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
}

function fill(s: Settings) {
  document.documentElement.dataset.theme = String(s.theme);
  for (const el of document.querySelectorAll<HTMLInputElement | HTMLSelectElement>("[data-key]")) {
    const value = s[el.dataset.key!];
    if (value === undefined || el === document.activeElement) continue;
    if (el instanceof HTMLInputElement && el.type === "checkbox") el.checked = !!value;
    else el.value = String(value ?? "");
  }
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
