// Run the packaged extension code against an isolated MailExtension API fixture.
const assert = require("node:assert/strict");
const vm = require("node:vm");
const fs = require("node:fs");
const manifest = require("../image/atomic/thunderbird/manifest.json");
assert(!manifest.permissions.includes("compose.send"));
const calls = [];
const event = () => ({addListener(fn) { this.fire = fn; }});
let current;
const port = {onMessage: event(), onDisconnect: event(), postMessage: m => calls.push(m)};
const browser = {
    accounts: {onDeleted: event()},
    messages: {onNewMailReceived: event(), get: async () => current},
    messageDisplay: {open: async opts => calls.push(opts)},
    compose: {beginReply: async (...args) => calls.push(args)},
    runtime: {connectNative: name => {assert.equal(name, "org.maplos.hub");return port;}}
};
vm.runInNewContext(fs.readFileSync("image/atomic/thunderbird/hub.js", "utf8"),
    {browser, TextEncoder, crypto: require("node:crypto").webcrypto});
(async () => {
    const folder = {type:"inbox", accountId:"a"};
    current = {id:1, folder, headerMessageId:"example", author:"Robin", subject:"Plans", date:new Date()};
    await browser.messages.onNewMailReceived.fire(folder, {messages:[{...current,junk:true}, current]});
    assert.equal(calls.length,1);
    const {uid} = calls.pop();
    assert.match(uid,/^[a-f0-9]{64}$/);
    await port.onMessage.fire({type:"reply", uid, text:"Hi"});
    assert.equal(calls.pop().ok,true);
    const [id,kind,details] = calls.pop();
    assert.equal(id,1);
    assert.equal(kind,"replyToSender");
    assert.equal(details.plainTextBody,"Hi");
    await port.onMessage.fire({type:"open",uid});
    assert.equal(calls.pop().ok,true);
    assert.equal(calls.pop().messageId,1);
    current.folder = {...folder,accountId:"b"};
    await port.onMessage.fire({type:"reply",uid,text:"Wrong message"});
    assert.equal(calls.pop().ok,false);
    assert.equal(calls.length,0);
    browser.accounts.onDeleted.fire();
    assert.equal(calls.pop().type,"reset");
    console.log("PASS Thunderbird summaries and reply routing, stale identity rejected");
})().catch(e => { console.error(e); process.exitCode = 1; });
