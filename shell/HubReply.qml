import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts
import "MapleUI"

ColumnLayout {
    id: reply
    required property MapleTheme theme
    property var backend: null
    property string backLabel: "Back to Hub"
    property var message: null
    readonly property var current: backend && message ? backend.events.find(e => e.id === message.id) : null
    property bool loading: false
    function refresh() {
        if (!message || !backend) return
        const item = backend.events.find(e => e.id === message.id)
        if (!item) { message = null; body.clear(); return }
        const saved = backend.draft(message.id)
        if (saved !== body.text) {
            loading = true
            body.text = saved
            loading = false
        }
    }
    Connections {
        target: reply.backend
        function onChanged() { reply.refresh() }
        function onDraftChanged(ident) { if (reply.message?.id === ident) reply.refresh() }
    }
    // The preview stores drafts per sample event and has no network transport.
    property var drafts: ({})
    property var replies: ({})
    readonly property bool composing: !!message
    readonly property bool review: message?.source === "thunderbird"
    readonly property bool email: message?.type === "Email"
    readonly property string previous: replies[message?.id] || ""
    spacing: 8

    function begin(event) {
        message = event
        thread.contentItem.contentY = 0
        if (backend) refresh()
        else body.text = drafts[event.id] || ""
        body.cursorPosition = body.length
        body.forceActiveFocus()
    }
    function back() {
        if (!message) return
        if (!backend) drafts[message.id] = body.text
        message = null
    }
    function submit() {
        if (!visible || !enabled || !message || !body.text.trim()) return
        if (backend) { backend.send(message.id); return }
        replies = Object.assign({}, replies, {[message.id]: body.text.trim()})
        body.clear()
        body.forceActiveFocus()
    }
    RowLayout {
        spacing: 7
        Tool {
            objectName: "replyBack"
            hint: reply.backLabel
            symbol: "arrow-left"
            onClicked: reply.back()
        }
        Tile { symbol: reply.email ? "mail" : "message-circle"; tone: reply.email ? 1 : 0; size: 35 }
        ColumnLayout {
            spacing: 1
            Layout.fillWidth: true
            MapleText {
                Layout.fillWidth: true
                text: reply.message?.title || ""
                emphasis: 650
                elide: Text.ElideRight
            }
            MapleText {
                Layout.fillWidth: true; elide: Text.ElideMiddle
                text: reply.review ? "Reply via Thunderbird" : reply.message?.recipient ? "To " + reply.message.recipient : reply.email ? "Email" : "Text message"
                font.pixelSize: 12
                color: reply.theme.muted
            }
            MapleText {
                visible: !!reply.message?.sender
                Layout.fillWidth: true; elide: Text.ElideMiddle
                text: "From " + (reply.message?.sender || "")
                font.pixelSize: 12
                color: reply.theme.muted
            }
        }
        MapleText { text: reply.message?.time || ""; font.pixelSize: 12; color: reply.theme.muted }
    }
    Rectangle { Layout.fillWidth: true; height: 1; color: Style.rule }
    ScrollView {
        id: thread
        objectName: "replyThread"
        visible: reply.height > 195
        clip: true
        contentWidth: availableWidth
        Layout.fillWidth: true
        Layout.topMargin: reply.height > 360 ? 6 : 0
        Layout.bottomMargin: Layout.topMargin
        Layout.preferredHeight: Math.min(original.implicitHeight, reply.height * .40)
        Layout.maximumHeight: Layout.preferredHeight
        Layout.minimumHeight: 0
        Column {
            id: original
            width: thread.availableWidth - 6
            spacing: reply.height > 360 ? 8 : 4
            MapleText {
                visible: reply.email
                width: parent.width
                text: reply.message?.body || ""
                font.pixelSize: reply.height > 360 ? 18 : 15
                emphasis: 650
                wrapMode: Text.Wrap
            }
            MapleText {
                width: parent.width
                text: reply.message?.detail || reply.message?.body || ""
                color: reply.theme.muted
                font.pixelSize: reply.height > 360 ? 15 : 14
                wrapMode: Text.Wrap
            }
            MapleText {
                width: parent.width
                visible: !!reply.previous
                text: "You · " + reply.previous
                color: Style.accentText
                font.pixelSize: 14
                wrapMode: Text.Wrap
            }
        }
    }
    Rectangle {
        objectName: "replyEditor"
        Layout.fillWidth: true
        Layout.minimumHeight: 35
        Layout.preferredHeight: Math.max(reply.height > 360 ? 126 : 72, body.contentHeight + 30)
        Layout.maximumHeight: Math.max(40, reply.height - thread.height - (reply.message?.sender ? 165 : 145))
        radius: 13
        color: reply.theme.raised
        border.color: body.activeFocus ? reply.theme.maple : Style.rule
        ScrollView {
            anchors.fill: parent
            anchors.margins: 3
            clip: true
            TextArea {
                id: body
                readOnly: reply.current?.delivery === "Sending…"
                onTextChanged: {
                    if (!reply.loading && reply.backend && reply.message)
                        reply.backend.saveDraft(reply.message.id, text)
                }
                objectName: "replyBody"
                Accessible.name: "Reply to " + (reply.message?.title || "")
                placeholderText: "Write a reply…"
                placeholderTextColor: reply.theme.muted
                textFormat: TextEdit.PlainText
                wrapMode: TextEdit.Wrap
                font.family: Style.sans
                font.pixelSize: 16
                color: reply.theme.ink
                background: null
                Keys.onPressed: event => {
                    if ((event.key === Qt.Key_Return || event.key === Qt.Key_Enter)
                            && event.modifiers === Qt.ControlModifier) {
                        reply.submit()
                        event.accepted = true
                    }
                }
            }
        }
    }
    RowLayout {
        Glyph { symbol: "reply"; tint: reply.theme.maple; size: 17 }
        MapleText {
            Layout.fillWidth: true
            font.pixelSize: 13
            color: reply.theme.muted
            wrapMode: Text.Wrap
            text: reply.backend ? (reply.current?.delivery && (!body.text || reply.current.delivery !== "Sent") ? reply.current.delivery : body.text ? "Draft saved" : "Reply") : reply.previous && !body.text ? "Simulated · Not sent" : "Preview only"
        }
        Tool {
            objectName: "sendReply"
            symbol: "send"; size: 16
            text: reply.review ? "Review" : "Send"
            hint: reply.review ? "Review and send in Thunderbird (Ctrl+Enter)" : reply.backend ? "Send reply (Ctrl+Enter)" : "Simulate sending a reply (Ctrl+Enter)"
            enabled: !!body.text.trim() && (!reply.backend || (!reply.backend.busy && !!reply.current?.recipient && (!reply.review || (body.length <= 16000 && reply.current?.delivery !== "Opening Thunderbird…"))))
            opacity: enabled ? 1 : .55
            selected: true
            onClicked: reply.submit()
        }
    }
    Item { Layout.fillHeight: true; Layout.minimumHeight: 0; Layout.preferredHeight: 0 }
}
