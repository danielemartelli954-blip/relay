# Relay browser extension: Send to Relay

Send what you choose from ChatGPT, Claude, Gemini, Perplexity (or any page) to Relay on your computer, as a work
package you can open in Claude Code, Codex or another tool.

- **Nothing is read until you click.** The popup reads the page once, when you open it, to get your selection.
- **You see and can edit everything before it is sent.** The "last answer" and "my prompt" helpers are opt-in.
- **It talks only to Relay on this computer**, through the browser's native messaging. No server, no open port,
  no account, no provider password or token.

## Install (Chrome, Edge, Brave)

1. Install Relay (`relay --version` works in a terminal).
2. Open `chrome://extensions` (or `edge://extensions`), turn on **Developer mode**, click **Load unpacked**, choose
   this `extension` folder.
3. Copy the extension **ID** shown on its card (32 letters).
4. In a terminal, run (add `--browser edge` or `--browser brave` if needed):

   ```
   relay work bridge install --extension-id <ID>
   ```

   On Windows this writes one per-user registry key (`HKCU\Software\Google\Chrome\NativeMessagingHosts\dev.relay.work`)
   pointing at a small manifest in your Relay folder. No administrator rights.
5. Reload the extension. Click its icon: the badge should say **connected**.

Remove it with `relay work bridge uninstall`, then remove the extension.

## Use

- Select text in a chat, click the Relay icon (or right-click → **Send selection to Relay**, or Alt+Shift+R).
- Check the title, choose a project and where it should go, tick **Ready to work on** if you approve it now.
- **Send to Relay.** Then, in a terminal: `relay work open <id>` hands it to the tool.
- To send a review back (after `relay work review <id> --to chatgpt`): select ChatGPT's answer, open the popup,
  **Review for a package**, choose the package, **Attach review**.

## Site support

| Site | Selection | "Use the last answer" | "Include my prompt" |
|---|---|---|---|
| chatgpt.com | yes | yes (page structure, may break) | yes (may break) |
| claude.ai | yes | best effort | best effort |
| gemini.google.com | yes | best effort | best effort |
| perplexity.ai | yes | best effort | best effort |
| any other page | yes | no | no |

The helpers depend on each site's page structure, which changes without notice; when they find nothing the button
is hidden and selection still works.

"Use the last answer" copies the answer as the page shows it: if a site displays the model's reasoning or
"thinking" section expanded, that text can be included. Check the preview before you send.

## What has been tested

- The native messaging host, end to end, by automated tests: framing, pairing check, capture, duplicate, oversize,
  unknown project, and the real host process started the way the browser starts it.
- The extension files: JavaScript syntax and manifest JSON.
- **Not yet tested:** the popup loaded in a real Chrome/Edge talking to the installed host. Firefox is not
  supported (different native messaging manifest format).
