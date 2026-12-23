import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts
import "MapleUI"

ColumnLayout {
    id: reply
    required property MapleTheme theme
    property var message: null
    // The preview stores drafts per sample event and has no network transport.
    property var drafts: ({})
    property var replies: ({})
    readonly property bool composing: !!message
    readonly property bool email: message?.type === "Email"
    readonly property string previous: replies[message?.id] || ""
    spacing: 8

    function begin(event) {
        message = event
        body.text = drafts[event.id] || ""
        body.cursorPosition = body.length
        body.forceActiveFocus()
    }
    function back() {
        if (!message) return
        drafts[message.id] = body.text
        message = null
    }
    function simulate() {
        if (!visible || !enabled || !message || !body.text.trim()) return
        replies = Object.assign({}, replies, {[message.id]: body.text.trim()})
        body.clear()
        body.forceActiveFocus()
    }
    RowLayout {
        spacing: 7
        Tool {
            objectName: "replyBack"
            hint: "Back to Hub"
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
                text: reply.email ? "Email" : "Text message"
                font.pixelSize: 12
                color: reply.theme.muted
            }
        }
        MapleText { text: reply.message?.time || ""; font.pixelSize: 12; color: reply.theme.muted }
    }
    Rectangle { Layout.fillWidth: true; height: 1; color: Style.rule }
    ColumnLayout {
        Layout.fillWidth: true
        Layout.maximumHeight: reply.height * .42
        Layout.preferredHeight: implicitHeight
        spacing: 5
        visible: reply.height > 185
        MapleText {
            visible: reply.email
            Layout.fillWidth: true
            text: reply.message?.body || ""
            font.pixelSize: 16
            emphasis: 650
            elide: Text.ElideRight
        }
        MapleText {
            Layout.fillWidth: true
            text: reply.message?.detail || reply.message?.body || ""
            color: reply.theme.muted
            font.pixelSize: 14
            maximumLineCount: reply.height < 290 ? 2 : 5
            wrapMode: Text.Wrap
            elide: Text.ElideRight
        }
        MapleText {
            Layout.fillWidth: true
            visible: !!reply.previous
            text: "You · " + reply.previous
            color: Style.accentText
            font.pixelSize: 14
            maximumLineCount: reply.height < 290 ? 1 : 5
            wrapMode: Text.Wrap
            elide: Text.ElideRight
        }
    }
    Rectangle {
        Layout.fillWidth: true
        Layout.fillHeight: true
        Layout.minimumHeight: 35
        Layout.preferredHeight: 115
        radius: 13
        color: reply.theme.raised
        border.color: body.activeFocus ? reply.theme.maple : Style.rule
        ScrollView {
            anchors.fill: parent
            anchors.margins: 3
            clip: true
            TextArea {
                id: body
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
                        reply.simulate()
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
            text: reply.previous && !body.text ? "Simulated · Not sent" : "Preview only"
        }
        Tool {
            objectName: "sendReply"
            symbol: "send"; size: 16
            text: "Send"
            hint: "Simulate sending a reply (Ctrl+Enter)"
            enabled: !!body.text.trim()
            opacity: enabled ? 1 : .55
            selected: true
            onClicked: reply.simulate()
        }
    }
}
