// Relay extension service worker. It does nothing until the user acts: a right-click on selected text
// ("Send selection to Relay") keeps that selection for the preview window. No page is read in the background.

const HOST = "dev.relay.work";

chrome.runtime.onInstalled.addListener(() => {
  chrome.contextMenus.create({ id: "relay-send", title: "Send selection to Relay", contexts: ["selection"] });
});

chrome.contextMenus.onClicked.addListener(async (info, tab) => {
  if (info.menuItemId !== "relay-send") return;
  await chrome.storage.session.set({
    pending: { text: info.selectionText || "", url: info.pageUrl || tab?.url || "", title: tab?.title || "", at: Date.now() }
  });
  try {
    await chrome.action.openPopup();
  } catch (_) {
    // Older Chrome or no focused window: open the same preview as a small window.
    await chrome.windows.create({ url: chrome.runtime.getURL("capture.html?from=menu"), type: "popup", width: 460, height: 680 });
  }
});

// The preview page asks the worker to talk to Relay, so one place owns the native connection.
chrome.runtime.onMessage.addListener((message, sender, reply) => {
  if (sender.id !== chrome.runtime.id || !message || message.relay !== true) return false;
  chrome.runtime.sendNativeMessage(HOST, message.body, (answer) => {
    if (chrome.runtime.lastError) {
      reply({ ok: false, error: "Relay is not reachable: " + chrome.runtime.lastError.message +
        ". Run 'relay work bridge install --extension-id " + chrome.runtime.id + "' and reload the extension." });
    } else {
      reply(answer || { ok: false, error: "no answer from Relay" });
    }
  });
  return true; // the reply is asynchronous
});
