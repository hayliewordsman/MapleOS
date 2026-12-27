"use strict";

// Keep Thunderbird's transient message handles inside this profile. Only
// messages delivered to the Inbox while the extension runs can be targeted.
const recent = new Map();
let port;
let retry = 2000;

async function fingerprint(message) {
    const key = JSON.stringify([message.folder.accountId, message.headerMessageId,
        message.date.getTime(), message.author, message.subject]);
    const digest = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(key));
    return Array.from(new Uint8Array(digest), x => x.toString(16).padStart(2, "0")).join("");
}

function post(data) {
    try { port?.postMessage(data); } catch (_) { /* replay after reconnect */ }
}

async function receive(folder, page) {
    if (folder.type !== "inbox") return;
    do {
        for (const message of page.messages) {
            if (message.read || message.junk || !message.author) continue;
            const uid = await fingerprint(message);
            const summary = {type: "mail", uid, author: message.author.slice(0, 256),
                subject: (message.subject || "(No subject)").slice(0, 512)};
            recent.set(uid, {id: message.id, summary});
            if (recent.size > 100) recent.delete(recent.keys().next().value);
            post(summary);
        }
        page = page.id ? await browser.messages.continueList(page.id) : null;
    } while (page);
}

async function command(request) {
    if (request.type === "ready") {
        retry = 2000;
        for (const entry of recent.values()) post(entry.summary);
        return;
    }
    const {type, uid, text} = request;
    if (type !== "open" && type !== "reply") return;
    let ok = false;
    try {
        const entry = recent.get(uid);
        if (!entry) throw new Error();
        const current = await browser.messages.get(entry.id);
        if (await fingerprint(current) !== uid) throw new Error();
        if (type === "open") {
            await browser.messageDisplay.open({messageId: entry.id});
        } else {
            if (typeof text !== "string" || !text.trim() || text.length > 16000) throw new Error();
            // Thunderbird resolves Reply-To, the identity and threading.
            // The extension deliberately has no compose.send permission.
            await browser.compose.beginReply(entry.id, "replyToSender",
                {isPlainText: true, plainTextBody: text});
        }
        ok = true;
    } catch (_) { /* never log private messages */ }
    post({type: "result", uid, action: type, ok});
}

function connect() {
    port = browser.runtime.connectNative("org.maplos.hub");
    port.onMessage.addListener(command);
    port.onDisconnect.addListener(() => {
        port = null;
        setTimeout(connect, retry);
        retry = Math.min(60000, retry * 2);
    });
}

browser.messages.onNewMailReceived.addListener(receive);
browser.accounts.onDeleted.addListener(() => {
    recent.clear();
    post({type: "reset"});
});
connect();
