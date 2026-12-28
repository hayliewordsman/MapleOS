import QtQuick
import QtQuick.Controls.Basic
import "MapleUI"

Window {
    id: screen
    required property var login
    property string mode: "busy"
    property string message: ""
    readonly property bool user: mode === "user"
    readonly property bool waiting: mode === "busy" || mode === "offline"
    visible: true
    color: Style.canvas
    width: 1024; height: 768
    title: "Sign in"
    Connections {
        target: screen.login
        function onPrompt(kind, label) {
            entry.clear()
            screen.mode = kind
            screen.message = label
            if (!screen.waiting) entry.forceActiveFocus()
        }
    }
    Column {
        anchors.centerIn: parent
        spacing: 16
        width: Math.min(340, parent.width - 48)
        Row {
            anchors.horizontalCenter: parent.horizontalCenter
            spacing: 10
            Image { source: "maple.svg"; width: 44; height: 44; anchors.verticalCenter: parent.verticalCenter }
            Wordmark { pixelSize: 38 }
        }
        Item { height: 4; width: 1 }
        MapleText {
            text: "Sign in"; font.pixelSize: 26; emphasis: 600
            anchors.horizontalCenter: parent.horizontalCenter
        }
        MapleText {
            width: parent.width; wrapMode: Text.WrapAnywhere
            text: screen.user ? "Username" : screen.message || "Please wait…"
            font.pixelSize: 18; color: Style.muted
        }
        TextField {
            id: entry
            objectName: "loginEntry"
            width: parent.width; height: 52; padding: 14
            enabled: !screen.waiting
            focus: true
            maximumLength: 1024
            color: Style.ink
            font.family: Style.sans; font.pixelSize: 19
            Accessible.name: screen.user ? "Username" : screen.message
            echoMode: screen.mode === "secret" ? TextInput.Password : TextInput.Normal
            inputMethodHints: Qt.ImhNoPredictiveText | Qt.ImhSensitiveData
            background: Rectangle {
                radius: 12; color: Style.field
                border.color: entry.activeFocus ? Style.accent : Style.rule
            }
            onAccepted: screen.login.submit(text)
        }
        Tool {
            objectName: "loginContinue"
            width: parent.width; height: 48; selected: true
            text: screen.user ? "Continue" : "Sign in"
            enabled: entry.enabled && (!screen.user || !!entry.text.trim())
            onClicked: screen.login.submit(entry.text)
        }
        Item {
            width: parent.width; height: 40
            Tool {
                visible: !screen.user && !screen.waiting
                anchors.centerIn: parent
                text: "Change account"; onClicked: screen.login.cancel()
            }
            MapleText {
                visible: screen.user; text: screen.message
                anchors.centerIn: parent; color: Style.accent
            }
        }
    }
}
