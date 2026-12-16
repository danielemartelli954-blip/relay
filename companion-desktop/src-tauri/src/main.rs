// Relay Companion: native side. Windows, tray, hit-test support and a fixed set of Relay commands.
#![cfg_attr(not(debug_assertions), windows_subsystem = "windows")]

use serde_json::{json, Value};
use std::{
    fs,
    io::Write,
    path::PathBuf,
    process::{Child, Command, Stdio},
    sync::Mutex,
    thread,
    time::{Duration, Instant, SystemTime},
};
use tauri::{
    menu::{CheckMenuItem, ContextMenu, Menu, MenuItem, PredefinedMenuItem, Submenu},
    tray::TrayIconBuilder,
    AppHandle, Emitter, Manager, PhysicalPosition, RunEvent, WebviewWindow, WindowEvent,
};
use tauri_plugin_autostart::ManagerExt as _;
use tauri_plugin_dialog::DialogExt as _;
use tauri_plugin_global_shortcut::{GlobalShortcutExt as _, ShortcutState};

const RECOVER: &str = "Ctrl+Alt+R";

struct State {
    settings: Mutex<Value>,
    interactive: Mutex<bool>,
    dashboard: Mutex<Option<Child>>,
    position_dirty: Mutex<bool>,
}

fn config_dir(app: &AppHandle) -> PathBuf {
    match std::env::var_os("RELAY_COMPANION_HOME") {
        Some(p) => PathBuf::from(p),
        None => app.path().app_config_dir().expect("config dir"),
    }
}

fn persist(app: &AppHandle) {
    let dir = config_dir(app);
    let text = app.state::<State>().settings.lock().unwrap().to_string();
    let _ = fs::create_dir_all(&dir);
    let tmp = dir.join("settings.json.tmp");
    if fs::write(&tmp, text).is_ok() {
        let _ = fs::rename(tmp, dir.join("settings.json"));
    }
}

fn flag(app: &AppHandle, key: &str) -> bool {
    app.state::<State>().settings.lock().unwrap()[key].as_bool().unwrap_or(false)
}

/// Changes settings keys, saves them and tells both windows.
fn update_settings(app: &AppHandle, patch: Value) {
    {
        let state = app.state::<State>();
        let mut s = state.settings.lock().unwrap();
        if let (Some(dst), Some(src)) = (s.as_object_mut(), patch.as_object()) {
            for (k, v) in src {
                dst.insert(k.clone(), v.clone());
            }
        }
    }
    persist(app);
    if let Some(pet) = app.get_webview_window("pet") {
        let _ = pet.set_always_on_top(flag(app, "always_on_top"));
        let through = flag(app, "click_through");
        if pet.set_ignore_cursor_events(through).is_ok() {
            *app.state::<State>().interactive.lock().unwrap() = !through;
        }
    }
    let snapshot = app.state::<State>().settings.lock().unwrap().clone();
    let _ = app.emit("settings", snapshot);
    refresh_tray(app);
}

fn project(app: &AppHandle) -> Option<PathBuf> {
    let p = app.state::<State>().settings.lock().unwrap()["project"].as_str().map(PathBuf::from)?;
    p.is_dir().then_some(p)
}

/// A Relay invocation: argument vector only, never a shell.
fn relay_command(app: &AppHandle) -> Result<Command, String> {
    let dir = project(app).ok_or("Nessun progetto selezionato.")?;
    let bin = app.state::<State>().settings.lock().unwrap()["relay_bin"]
        .as_str()
        .filter(|s| !s.is_empty())
        .map(String::from)
        .or_else(|| std::env::var("RELAY_BIN").ok())
        .unwrap_or_else(|| "relay".into());
    let mut c = Command::new(bin);
    c.current_dir(dir).env("PYTHONIOENCODING", "utf-8").env("NO_COLOR", "1").stdin(Stdio::null());
    #[cfg(windows)]
    {
        use std::os::windows::process::CommandExt;
        c.creation_flags(0x0800_0000); // CREATE_NO_WINDOW
    }
    Ok(c)
}

fn run(mut c: Command) -> Result<String, String> {
    let mut child = c
        .stdout(Stdio::piped())
        .stderr(Stdio::piped())
        .spawn()
        .map_err(|e| format!("Relay non disponibile: {e}"))?;
    let out = child.stdout.take().unwrap();
    let err = child.stderr.take().unwrap();
    let read = |mut r: Box<dyn std::io::Read + Send>| {
        thread::spawn(move || {
            let mut s = Vec::new();
            let _ = r.read_to_end(&mut s);
            String::from_utf8_lossy(&s).into_owned()
        })
    };
    let (out, err) = (read(Box::new(out)), read(Box::new(err)));
    let begin = Instant::now();
    let status = loop {
        if let Some(s) = child.try_wait().map_err(|e| e.to_string())? {
            break s;
        }
        if begin.elapsed() > Duration::from_secs(60) {
            let _ = child.kill();
            return Err("Relay non ha risposto entro 60 secondi.".into());
        }
        thread::sleep(Duration::from_millis(40));
    };
    let (out, err) = (out.join().unwrap_or_default(), err.join().unwrap_or_default());
    if status.success() {
        Ok(out)
    } else {
        Err(if err.trim().is_empty() { out } else { err }.chars().take(2000).collect())
    }
}

#[tauri::command]
async fn snapshot(app: AppHandle, since: i64) -> Result<Value, String> {
    let mut c = relay_command(&app)?;
    c.args(["companion", "snapshot", "--json", "--since", &since.to_string()]);
    let text = tauri::async_runtime::spawn_blocking(move || run(c)).await.map_err(|e| e.to_string())??;
    let v: Value = serde_json::from_str(text.trim()).map_err(|_| "Risposta di Relay non valida.".to_string())?;
    if v["schema"] != 1 {
        return Err("Versione dello snapshot di Relay non supportata.".into());
    }
    Ok(v)
}

/// Changes whenever Relay's state files change, so Relay is only invoked when there is news.
#[tauri::command]
fn stamp(app: AppHandle) -> String {
    let Some(dir) = project(&app) else { return "none".into() };
    let mut out = dir.display().to_string();
    for name in ["coord.db", "coord.db-wal", "state.db", "autopilot.json"] {
        let t = fs::metadata(dir.join(".relay").join(name))
            .and_then(|m| Ok((m.modified()?, m.len())))
            .map(|(t, n)| format!("{}:{n}", t.duration_since(SystemTime::UNIX_EPOCH).map(|d| d.as_millis()).unwrap_or(0)))
            .unwrap_or_default();
        out.push('|');
        out.push_str(&t);
    }
    out
}

/// The quick actions. The webview picks a name from this list; it cannot pass a command line.
#[tauri::command]
async fn relay_action(app: AppHandle, action: String, note: String) -> Result<String, String> {
    let mut c = relay_command(&app)?;
    match action.as_str() {
        "resume" => c.arg("resume"),
        "status" => c.arg("status"),
        "update" => c.arg("update"),
        "handoff" => c.arg("handoff"),
        "save" => {
            let note: String = note.trim().chars().take(300).collect();
            if note.is_empty() || note.starts_with('-') {
                return Err("Scrivi una riga su dove sei arrivato.".into());
            }
            c.args(["checkpoint", &note])
        }
        _ => return Err("Azione sconosciuta.".into()),
    };
    tauri::async_runtime::spawn_blocking(move || run(c)).await.map_err(|e| e.to_string())?
}

fn open_dashboard(app: &AppHandle) {
    let command = relay_command(app);
    let state = app.state::<State>();
    let mut slot = state.dashboard.lock().unwrap();
    if let Some(mut child) = slot.take() {
        let _ = child.kill();
        let _ = child.wait();
    }
    match command {
        Ok(mut c) => {
            c.args(["dashboard", "--port", "0"]).stdout(Stdio::null()).stderr(Stdio::null());
            *slot = c.spawn().ok();
        }
        Err(_) => show_panel(app, "home"),
    }
}

#[tauri::command]
fn dashboard(app: AppHandle) {
    open_dashboard(&app);
}

#[tauri::command]
fn get_settings(app: AppHandle) -> Value {
    let mut s = app.state::<State>().settings.lock().unwrap().clone();
    s["autostart"] = json!(app.autolaunch().is_enabled().unwrap_or(false));
    s["config_dir"] = json!(config_dir(&app).display().to_string());
    s
}

#[tauri::command]
fn set_settings(app: AppHandle, patch: Value) {
    update_settings(&app, patch);
}

#[tauri::command]
fn set_autostart(app: AppHandle, enabled: bool) -> Result<(), String> {
    let a = app.autolaunch();
    if enabled { a.enable() } else { a.disable() }.map_err(|e| e.to_string())
}

#[tauri::command]
fn pet_ready(app: AppHandle) {
    if !std::env::args().any(|a| a == "--hidden") {
        if let Some(pet) = app.get_webview_window("pet") {
            let _ = pet.show();
        }
    }
    if !flag(&app, "welcomed") {
        show_panel(&app, "welcome");
    }
}

/// Called by the page's hit test: true while the pointer is over the character.
#[tauri::command]
fn set_interactive(app: AppHandle, on: bool) {
    let on = on && !flag(&app, "click_through");
    let state = app.state::<State>();
    let mut current = state.interactive.lock().unwrap();
    if *current != on {
        if let Some(pet) = app.get_webview_window("pet") {
            if pet.set_ignore_cursor_events(!on).is_ok() {
                *current = on;
            }
        }
    }
}

/// Appends to trace.log, only when RELAY_COMPANION_TRACE is set. Used to verify behavior in tests.
#[tauri::command]
fn trace(app: AppHandle, line: String) {
    if std::env::var_os("RELAY_COMPANION_TRACE").is_none() {
        return;
    }
    if let Ok(mut f) = fs::OpenOptions::new().create(true).append(true).open(config_dir(&app).join("trace.log")) {
        let ms = SystemTime::now().duration_since(SystemTime::UNIX_EPOCH).map(|d| d.as_millis()).unwrap_or(0);
        let _ = writeln!(f, "{ms} {line}");
    }
}

fn show_panel(app: &AppHandle, view: &str) {
    let (Some(panel), Some(pet)) = (app.get_webview_window("panel"), app.get_webview_window("pet")) else { return };
    if let (Ok(p), Ok(size), Ok(psize), Ok(Some(m))) = (pet.outer_position(), pet.outer_size(), panel.outer_size(), pet.current_monitor()) {
        let area = m.work_area();
        let (left, top) = (area.position.x, area.position.y);
        let (right, bottom) = (left + area.size.width as i32, top + area.size.height as i32);
        // left of the mascot if it fits, otherwise right of it; always inside the work area
        let mut x = p.x - psize.width as i32;
        if x < left {
            x = p.x + size.width as i32;
        }
        let x = x.clamp(left, (right - psize.width as i32).max(left));
        let y = (p.y + size.height as i32 - psize.height as i32).clamp(top, (bottom - psize.height as i32).max(top));
        let _ = panel.set_position(PhysicalPosition::new(x, y));
    }
    let _ = panel.emit("view", view);
    let _ = panel.show();
    let _ = panel.set_focus();
}

#[tauri::command]
fn panel(app: AppHandle, view: String) {
    show_panel(&app, &view);
}

#[tauri::command]
fn hide_panel(app: AppHandle) {
    if let Some(p) = app.get_webview_window("panel") {
        let _ = p.hide();
    }
}

#[tauri::command]
fn pick_project(app: AppHandle) {
    let handle = app.clone();
    app.dialog().file().set_title("Scegli la cartella del progetto").pick_folder(move |choice| {
        if let Some(path) = choice.and_then(|p| p.into_path().ok()) {
            update_settings(&handle, json!({ "project": path.display().to_string() }));
        }
    });
}

fn recover(app: &AppHandle) {
    update_settings(app, json!({ "click_through": false }));
    if let Some(pet) = app.get_webview_window("pet") {
        place(app, &pet);
        let _ = pet.show();
    }
}

/// Puts the mascot at its saved position if that is still on a connected screen, else bottom right.
fn place(app: &AppHandle, pet: &WebviewWindow) {
    let saved = app.state::<State>().settings.lock().unwrap()["position"].clone();
    let size = pet.outer_size().unwrap_or_default();
    if let (Some(x), Some(y)) = (saved["x"].as_i64(), saved["y"].as_i64()) {
        let (cx, cy) = (x as i32 + size.width as i32 / 2, y as i32 + size.height as i32 / 2);
        let visible = pet.available_monitors().unwrap_or_default().iter().any(|m| {
            let a = m.work_area();
            cx >= a.position.x
                && cx < a.position.x + a.size.width as i32
                && cy >= a.position.y
                && cy < a.position.y + a.size.height as i32
        });
        if visible {
            let _ = pet.set_position(PhysicalPosition::new(x as i32, y as i32));
            return;
        }
    }
    if let Ok(Some(m)) = pet.primary_monitor() {
        let a = m.work_area();
        let _ = pet.set_position(PhysicalPosition::new(
            a.position.x + a.size.width as i32 - size.width as i32 - 24,
            a.position.y + a.size.height as i32 - size.height as i32,
        ));
    }
}

fn menu(app: &AppHandle) -> tauri::Result<Menu<tauri::Wry>> {
    let item = |id: &str, text: &str| MenuItem::with_id(app, id, text, true, None::<&str>);
    let check = |id: &str, text: &str, key: &str| CheckMenuItem::with_id(app, id, text, true, flag(app, key), None::<&str>);
    let size = Submenu::with_items(app, "Dimensione", true, &[
        &item("size:0.75", "Piccola")?,
        &item("size:1", "Media")?,
        &item("size:1.25", "Grande")?,
    ])?;
    let theme = Submenu::with_items(app, "Aspetto del pannello", true, &[
        &item("theme:auto", "Automatico")?,
        &item("theme:dark", "Scuro")?,
        &item("theme:light", "Chiaro")?,
    ])?;
    Menu::with_items(app, &[
        &item("show", "Mostra il Companion")?,
        &item("hide", "Nascondi il Companion")?,
        &PredefinedMenuItem::separator(app)?,
        &item("panel", "Azioni rapide")?,
        &item("dashboard", "Apri la dashboard di Relay")?,
        &item("project", "Cambia progetto…")?,
        &item("settings", "Impostazioni")?,
        &PredefinedMenuItem::separator(app)?,
        &size,
        &theme,
        &check("toggle:paused", "Pausa animazioni e reazioni", "paused")?,
        &check("toggle:dnd", "Non disturbare", "dnd")?,
        &check("toggle:click_through", &format!("Click passanti ({RECOVER} per tornare)"), "click_through")?,
        &PredefinedMenuItem::separator(app)?,
        &item("quit", "Esci dal Companion")?,
    ])
}

fn refresh_tray(app: &AppHandle) {
    if let (Some(tray), Ok(m)) = (app.tray_by_id("tray"), menu(app)) {
        let _ = tray.set_menu(Some(m));
    }
}

fn on_menu(app: &AppHandle, id: &str) {
    match id {
        "show" => recover(app),
        "hide" => {
            if let Some(pet) = app.get_webview_window("pet") {
                let _ = pet.hide();
            }
            hide_panel(app.clone());
        }
        "panel" => show_panel(app, "home"),
        "settings" => show_panel(app, "settings"),
        "dashboard" => open_dashboard(app),
        "project" => pick_project(app.clone()),
        "quit" => app.exit(0),
        _ => {
            if let Some(key) = id.strip_prefix("toggle:") {
                update_settings(app, json!({ key: !flag(app, key) }));
            } else if let Some(v) = id.strip_prefix("size:") {
                update_settings(app, json!({ "scale": v.parse::<f64>().unwrap_or(1.0) }));
            } else if let Some(v) = id.strip_prefix("theme:") {
                update_settings(app, json!({ "theme": v }));
            }
        }
    }
}

#[tauri::command]
fn context_menu(app: AppHandle) {
    let handle = app.clone();
    let _ = app.run_on_main_thread(move || {
        if let (Some(pet), Ok(m)) = (handle.get_webview_window("pet"), menu(&handle)) {
            let _ = m.popup(pet.as_ref().window());
        }
    });
}

fn main() {
    let app = tauri::Builder::default()
        .plugin(tauri_plugin_single_instance::init(|app, _, _| recover(app)))
        .plugin(tauri_plugin_autostart::Builder::new().build())
        .plugin(tauri_plugin_dialog::init())
        .plugin(
            tauri_plugin_global_shortcut::Builder::new()
                .with_handler(|app, _, event| {
                    if event.state() == ShortcutState::Pressed {
                        recover(app);
                    }
                })
                .build(),
        )
        .invoke_handler(tauri::generate_handler![
            snapshot, stamp, relay_action, dashboard, get_settings, set_settings, set_autostart, pet_ready,
            set_interactive, trace, panel, hide_panel, pick_project, context_menu
        ])
        .on_menu_event(|app, event| on_menu(app, event.id().as_ref()))
        .on_window_event(|window, event| match event {
            // closing a window only hides it; quitting is an explicit menu choice
            WindowEvent::CloseRequested { api, .. } => {
                api.prevent_close();
                let _ = window.hide();
            }
            // The first-run welcome stays until it is answered, even if another window has the focus.
            WindowEvent::Focused(false) if window.label() == "panel" && flag(window.app_handle(), "welcomed") => {
                let _ = window.hide();
            }
            WindowEvent::Moved(p) if window.label() == "pet" => {
                if let Some(state) = window.try_state::<State>() {
                    state.settings.lock().unwrap()["position"] = json!({ "x": p.x, "y": p.y });
                    *state.position_dirty.lock().unwrap() = true;
                }
            }
            _ => {}
        })
        .setup(|app| {
            let handle = app.handle().clone();
            let mut settings = json!({
                "project": null, "relay_bin": "", "scale": 1.0, "quality": "balanced", "theme": "auto",
                "always_on_top": true, "click_through": false, "wander": false, "reactions": true,
                "bubbles": true, "idle_actions": true, "sleep_minutes": 10, "reduced_motion": false,
                "quiet_from": "", "quiet_to": "", "critical_in_quiet": false, "dnd": false, "paused": false,
                "welcomed": false, "position": null
            });
            if let Some(saved) = fs::read_to_string(config_dir(&handle).join("settings.json"))
                .ok()
                .and_then(|t| serde_json::from_str::<Value>(&t).ok())
            {
                if let Some(map) = saved.as_object() {
                    for (k, v) in map {
                        settings[k] = v.clone();
                    }
                }
            }
            let args: Vec<String> = std::env::args().collect();
            if let Some(p) = args.iter().position(|a| a == "--project").and_then(|i| args.get(i + 1)) {
                settings["project"] = json!(p);
            }
            settings["click_through"] = json!(false); // never start out unreachable
            settings["paused"] = json!(false);
            app.manage(State {
                settings: Mutex::new(settings),
                interactive: Mutex::new(true),
                dashboard: Mutex::new(None),
                position_dirty: Mutex::new(false),
            });
            // Windows are created only now: a webview can call a command while it is being built,
            // and every command needs the state managed above.
            for window in app.config().app.windows.clone() {
                tauri::WebviewWindowBuilder::from_config(app.handle(), &window)?.build()?;
            }
            let pet = app.get_webview_window("pet").unwrap();
            let _ = pet.set_always_on_top(flag(&handle, "always_on_top"));
            place(&handle, &pet);
            TrayIconBuilder::with_id("tray")
                .icon(app.default_window_icon().unwrap().clone())
                .tooltip("Relay Companion")
                .menu(&menu(&handle)?)
                .build(app)?;
            if let Err(e) = app.global_shortcut().register(RECOVER) {
                eprintln!("could not register {RECOVER}: {e}; use the tray icon to recover the mascot");
            }
            // Global pointer position for eye tracking and hit testing, plus debounced position saving.
            thread::spawn(move || {
                let mut last = (i32::MIN, i32::MIN);
                let mut saved = Instant::now();
                loop {
                    let pet = handle.get_webview_window("pet");
                    match pet.filter(|w| w.is_visible().unwrap_or(false)) {
                        None => thread::sleep(Duration::from_millis(400)),
                        Some(w) => {
                            thread::sleep(Duration::from_millis(50));
                            if let (Ok(c), Ok(p), Ok(f)) = (handle.cursor_position(), w.inner_position(), w.scale_factor()) {
                                let rel = (c.x as i32 - p.x, c.y as i32 - p.y);
                                if rel != last {
                                    last = rel;
                                    let _ = w.emit("cursor", json!({ "x": rel.0 as f64 / f, "y": rel.1 as f64 / f }));
                                }
                            }
                        }
                    }
                    if saved.elapsed() > Duration::from_secs(1) {
                        saved = Instant::now();
                        let dirty = std::mem::take(&mut *handle.state::<State>().position_dirty.lock().unwrap());
                        if dirty {
                            persist(&handle);
                        }
                    }
                }
            });
            Ok(())
        })
        .build(tauri::generate_context!())
        .expect("error while building Relay Companion");
    app.run(|app, event| {
        if let RunEvent::Exit = event {
            persist(app);
            if let Some(mut child) = app.state::<State>().dashboard.lock().unwrap().take() {
                let _ = child.kill();
            }
        }
    });
}
