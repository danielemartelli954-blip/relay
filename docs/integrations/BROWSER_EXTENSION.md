# Browser extension: Send to Relay

Install and use: [extension/README.md](../../extension/README.md). This page explains how it works.

## How it talks to Relay

```
 popup (capture.html)  ──chrome.runtime──►  service worker  ──native messaging──►  relay.work.bridge  ──►  work store
   preview, edit, send                       background.js       (stdin/stdout,       (python -m ...)
                                                                   4-byte length)
```

- **Native messaging**, not HTTP: the browser starts `dev.relay.work` (a small launcher that runs
  `python -m relay.work.bridge`) only for the extension ids listed in its manifest. No port, no token in the page.
- `relay work bridge install --extension-id <id>` writes the launcher and the host manifest under your Relay
  folder, registers it for the browser (Windows: one key under `HKCU\Software\<browser>\NativeMessagingHosts`;
  macOS/Linux: the browser's `NativeMessagingHosts` folder), and records the paired id in `work/bridge.json`.
- The host checks again that the caller's origin is a paired extension, limits a message to 512 KB, and accepts
  only: `ping`, `projects` (projects trusted on this computer), `recent`, `capture`, `attach`.
- `capture` refuses a project folder that is not set up and trusted with Relay. With **Ready to work on** ticked,
  the package is approved with `via: browser_extension` (a person clicked).

## What it reads, and when

| When | What |
|---|---|
| Installed, idle | Nothing. No content script runs on any site. |
| You open the popup | Once, in the active tab (`activeTab` + `scripting`): your selection, the page title, and on supported sites the last answer and last prompt, to offer them as options. |
| Right-click → Send selection to Relay | The selected text the browser gives the menu. |
| You click Send | What is in the preview, nothing else. |

It stores no passwords, cookies or tokens; `chrome.storage.session` keeps a right-clicked selection until the
popup opens.

**About reasoning text:** "Use the last answer" copies the answer as the page shows it. If a site displays the
model's reasoning or "thinking" section expanded, that text can be included. Selection is the default, and you
see and can edit everything before it is sent.

## Permissions (manifest)

`activeTab`, `scripting` (read the page once when you open the popup), `contextMenus` (the right-click item),
`nativeMessaging` (reach Relay), `storage` (the pending selection). No host permissions, no remote code.

## Limits

- Chrome, Edge and Brave (Manifest V3, Chrome 116+). Firefox uses a different native manifest format: not supported.
- The site helpers depend on page structure that sites change without notice; selection keeps working.
- Not yet tested: the popup in a real browser with the host installed (the host process itself is tested).
