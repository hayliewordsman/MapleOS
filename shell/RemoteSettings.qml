import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts
import "MapleUI"

Flickable {
    id: pane
    required property var backend
    required property bool usersPage
    signal navigate(string label)
    readonly property var info: backend?.remoteInfo || ({})
    readonly property bool busy: !!backend?.remoteBusy
    readonly property bool ready: !!info.users && !busy
    property string stopping: ""
    clip: true
    contentWidth: width
    contentHeight: body.implicitHeight + 12
    boundsBehavior: Flickable.StopAtBounds
    ScrollBar.vertical: ScrollBar {}
    Component.onCompleted: backend?.manageRemote("status", "", [])
    onUsersPageChanged: {
        contentY = 0
        stopping = ""
    }

    component Hint: MapleText {
        Layout.fillWidth: true
        font.pixelSize: 14
        wrapMode: Text.Wrap
        color: Style.muted
        textFormat: Text.PlainText
    }
    component Field: TextField {
        Layout.fillWidth: true
        implicitHeight: 42
        leftPadding: 12
        maximumLength: 128
        font.family: Style.sans
        font.pixelSize: 15
        color: Style.ink
        placeholderTextColor: Style.muted
        Accessible.name: placeholderText
        background: Rectangle {
            radius: 10
            color: Style.field
            border.color: parent.activeFocus ? Style.focus : Style.rule
        }
    }
    component Choice: RowLayout {
        id: choice
        required property string label
        required property var options
        property int index: 0
        readonly property var value: options[index]
        Layout.fillWidth: true
        Hint { text: parent.label }
        Tool {
            solid: true
            text: String(parent.value)
            hint: "Change " + parent.label
            symbol: "chevron-down"
            onClicked: choices.open()
            Popup {
                id: choices
                width: Math.max(132, parent.width)
                x: parent.width - width
                y: parent.height
                padding: 5
                margins: 8
                focus: true
                background: Surface { color: Style.panel }
                contentItem: ColumnLayout {
                    spacing: 2
                    Repeater {
                        model: choice.options
                        Tool {
                            required property var modelData
                            Layout.fillWidth: true
                            text: String(modelData)
                            selected: choice.value === modelData
                            onClicked: {
                                choice.index = choice.options.indexOf(modelData)
                                choices.close()
                            }
                        }
                    }
                }
            }
        }
    }

    ColumnLayout {
        id: body
        width: Math.max(0, parent.width - 10)
        spacing: 10
        RowLayout {
            Layout.fillWidth: true
            Tool {
                objectName: "remoteNavigate"
                text: pane.usersPage ? "Remote Desktop" : "Users"
                symbol: pane.usersPage ? "panels-top-left" : "fingerprint"
                solid: true
                onClicked: pane.navigate(text)
            }
            Item { Layout.fillWidth: true }
            Tool {
                text: "Refresh"
                enabled: !!pane.backend && !pane.busy
                onClicked: pane.backend.manageRemote("status", "", [])
            }
        }
        Hint {
            text: !pane.backend ? "Preview only" : pane.backend.remoteMessage || (pane.busy ? "Checking accounts…" : "")
            visible: !!text
            color: Style.accentText
        }
        Loader {
            Layout.fillWidth: true
            active: pane.usersPage
            visible: active
            sourceComponent: ColumnLayout {
                spacing: 10
                Hint { text: "Create a standard account for each tester. If SSH accepts passwords, this account may immediately allow remote login." }
                Field {
                    id: username
                    objectName: "remoteUsername"
                    placeholderText: "Username"
                    maximumLength: 31
                    validator: RegularExpressionValidator { regularExpression: /[a-z][a-z0-9_-]{0,30}/ }
                }
                Field { id: password; placeholderText: "Password · at least 12 characters"; echoMode: TextInput.Password }
                Field { id: repeat; placeholderText: "Confirm password"; echoMode: TextInput.Password }
                Hint { text: "Choose a password without a colon."; visible: password.text.includes(":") }
                Hint { text: "Passwords do not match."; visible: !!repeat.text && password.text !== repeat.text }
                Tool {
                    text: "Create account"
                    solid: true
                    enabled: pane.ready && username.acceptableInput && password.text.length >= 12 &&
                             password.text === repeat.text && !password.text.includes(":")
                    opacity: enabled ? 1 : .55
                    onClicked: {
                        pane.backend.manageRemote("create", username.text, [password.text])
                        password.clear()
                        repeat.clear()
                    }
                }
            }
        }
        ColumnLayout {
            Layout.fillWidth: true
            visible: !pane.usersPage
            spacing: 6
            Hint {
                objectName: "remoteSummary"
                text: (pane.info.running || 0) + " of " + (pane.info.limit || 3) + " running · Settings apply at start."
            }
            Hint {
                visible: pane.info.ssh === false
                text: "SSH is inactive. Configure secure SSH access before connecting from another computer."
                color: Style.accentText
            }
            Choice { id: resolution; label: "Resolution"; options: ["1280x720", "1600x900", "1920x1080"] }
            Choice { id: cpu; label: "CPU limit (% of one core)"; index: 1; options: [50, 100, 150, 200] }
            Choice { id: ram; label: "Memory limit (MiB)"; index: 2; options: [1024, 1536, 2048, 3072, 4096] }
            Tool {
                id: web
                checkable: true
                selected: checked
                solid: true
                symbol: checked ? "circle-check" : "circle"
                text: "Include browser access"
            }
            Hint { text: "Use a standard account. Desktops stay open after disconnecting and stop at reboot." }
        }
        Repeater {
            model: pane.info.users || []
            ColumnLayout {
                id: account
                required property var modelData
                readonly property var user: modelData
                Layout.fillWidth: true
                visible: pane.usersPage || !user.admin || user.running
                Rectangle { Layout.fillWidth: true; implicitHeight: 1; color: Style.rule }
                RowLayout {
                    Layout.fillWidth: true
                    Hint {
                        color: Style.ink
                        text: account.user.name + (account.user.admin ? " · Administrator" :
                                account.user.running ? " · Running" : " · Standard")
                    }
                    Tool {
                        visible: !pane.usersPage
                        text: account.user.running ? "Stop" : "Start"
                        solid: true
                        enabled: pane.ready && (account.user.running || pane.info.running < pane.info.limit)
                        opacity: enabled ? 1 : .55
                        onClicked: {
                            if (account.user.running) pane.stopping = account.user.name
                            else pane.backend.manageRemote("start", account.user.name,
                                [resolution.value, cpu.value, ram.value, web.checked])
                        }
                    }
                }
                ColumnLayout {
                    Layout.fillWidth: true
                    visible: !pane.usersPage && account.user.running
                    Hint {
                        text: "On a trusted client, replace HOST with the server address and keep the SSH tunnel open."
                    }
                    TextEdit {
                        id: tunnel
                        Layout.fillWidth: true
                        readOnly: true
                        selectByMouse: true
                        wrapMode: TextEdit.WrapAnywhere
                        font.family: "monospace"
                        font.pixelSize: 13
                        color: Style.accentText
                        text: "ssh -N -o ExitOnForwardFailure=yes -L 127.0.0.1:5901:/run/mapl-remote-" +
                              account.user.uid + "/vnc.sock" + (account.user.web ?
                              " -L 127.0.0.1:6080:/run/mapl-remote-" + account.user.uid + "/web.sock" : "") +
                              " " + account.user.name + "@HOST"
                    }
                    Hint {
                        text: "TigerVNC  127.0.0.1::5901" + (account.user.web ? "    Browser  http://127.0.0.1:6080/" : "")
                    }
                    Tool {
                        text: "Copy SSH command"
                        symbol: "clipboard-copy"
                        onClicked: { tunnel.selectAll(); tunnel.copy(); tunnel.deselect() }
                    }
                    Hint {
                        visible: pane.stopping === account.user.name
                        text: "Stopping closes all apps. Unsaved work will be lost."
                    }
                    RowLayout {
                        visible: pane.stopping === account.user.name
                        Tool { text: "Cancel"; onClicked: pane.stopping = "" }
                        Tool {
                            text: "Stop desktop"
                            solid: true
                            enabled: pane.ready
                            onClicked: {
                                pane.stopping = ""
                                pane.backend.manageRemote("stop", account.user.name, [])
                            }
                        }
                    }
                }
            }
        }
    }
}
