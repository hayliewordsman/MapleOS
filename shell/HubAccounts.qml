import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts
import "MapleUI"

ScrollView {
    id: page
    required property var backend
    property string pending: ""
    contentWidth: availableWidth
    clip: true
    onVisibleChanged: if (!visible) { password.clear(); pending = "" }
    Connections {
        target: page.backend
        function onFeedback() {
            if (page.visible && !page.backend.busy) page.contentItem.contentY = 0
        }
    }
    component Field: TextField {
        Layout.fillWidth: true
        implicitHeight: 44
        font.family: Style.sans; font.pixelSize: 15
        color: Style.ink; placeholderTextColor: Style.muted
        background: Rectangle { color: Style.field; radius: 10; border.color: parent.activeFocus ? Style.focus : Style.rule }
        leftPadding: 12; maximumLength: 256
        Accessible.name: placeholderText
        onActiveFocusChanged: if (activeFocus) Qt.callLater(function() {
            const offset = mapToItem(form, 0, 0).y
            page.contentItem.contentY = Math.max(0, Math.min(form.height-page.height, offset - 10))
        })
    }
    component Caption: MapleText {
        Layout.fillWidth: true; wrapMode: Text.Wrap
        color: Style.muted; font.pixelSize: 14
    }
    ColumnLayout {
        id: form
        width: page.availableWidth - 8
        spacing: 10
        Caption { text: page.backend?.message || ""; color: Style.accentText }
        RowLayout {
            Repeater {
                model: ["Mail", "Contacts", "Calendar"]
                Tool {
                    required property string modelData
                    required property int index
                    Layout.fillWidth: true
                    text: modelData; selected: form.tab === index
                    onClicked: { password.clear(); form.tab = index }
                }
            }
        }
        property int tab: 0
        ColumnLayout {
            visible: form.tab === 0
            Layout.fillWidth: true
            enabled: !page.backend?.busy
            Repeater {
                model: page.backend?.accounts || []
                ColumnLayout {
                    required property var modelData
                    Layout.fillWidth: true
                    MapleText { text: modelData.address; elide: Text.ElideMiddle; Layout.fillWidth: true }
                    RowLayout {
                        Tool { text: "Refresh"; solid: true; onClicked: page.backend.manage(modelData.key, "sync") }
                        Tool {
                            text: page.pending === modelData.key ? "Confirm removal" : "Remove"
                            onClicked: {
                                if (page.pending === modelData.key) page.backend.manage(modelData.key, "remove")
                                else page.pending = modelData.key
                            }
                        }
                    }
                    Caption { visible: page.pending === modelData.key; text: "Remove local mail, drafts and the saved credential?" }
                }
            }
            Tool { text: "Check for texts"; symbol: "message-circle"; solid: true; onClicked: page.backend.manage("sms", "sync") }
            MapleText { text: "Connect Mail"; emphasis: 650; Layout.topMargin: 8 }
            RowLayout {
                Tool { id: pop; text: checked ? "POP3" : "IMAP"; checkable: true; solid: true; onToggled: token.checked = false }
                Tool { id: token; enabled: !pop.checked; text: checked ? "OAuth token" : "Password"; checkable: true; solid: true }
            }
            Field { id: user; placeholderText: "Email address"; inputMethodHints: Qt.ImhEmailCharactersOnly }
            Tool {
                visible: !!page.backend?.microsoftAvailable
                text: "Sign in with Microsoft"; symbol: "globe"; solid: true
                onClicked: { password.clear(); page.backend.signIn(user.text.trim()) }
            }
            Field { id: incoming; placeholderText: pop.checked ? "POP3 host" : "IMAP host" }
            Field { id: outgoing; placeholderText: "SMTP host" }
            Field {
                id: password; placeholderText: token.checked ? "OAuth access token" : "App password"
                echoMode: TextInput.Password; maximumLength: 8192
                inputMethodHints: Qt.ImhSensitiveData | Qt.ImhHiddenText | Qt.ImhNoPredictiveText
            }
            Caption { text: "Encrypted connections only. Credentials go to the system keyring. Refresh checks the latest 30 small messages." }
            Tool {
                text: "Connect"; selected: true; symbol: "mail"
                onClicked: {
                    page.backend.connectMail(user.text.trim(), incoming.text.trim(), outgoing.text.trim(), password.text, pop.text, token.checked)
                    password.clear()
                }
            }
        }
        ColumnLayout {
            visible: form.tab === 1
            Field { id: person; placeholderText: "Name" }
            Field { id: destination; placeholderText: "Email or phone number" }
            Tool { text: "Save contact"; selected: true; onClicked: page.backend.contact(person.text, destination.text.trim()) }
            Repeater {
                model: page.backend?.contacts || []
                RowLayout {
                    required property var modelData
                    MapleText { text: modelData.name + "\n" + modelData.address; Layout.fillWidth: true; elide: Text.ElideRight }
                    Tool { symbol: "x"; hint: "Remove contact"; onClicked: page.backend.contact("", modelData.address) }
                }
            }
        }
        ColumnLayout {
            visible: form.tab === 2
            Field { id: eventTitle; placeholderText: "Event name" }
            Field { id: when; placeholderText: "YYYY-MM-DD HH:MM" }
            Caption { text: "Events appear in Hub → Calendar. Use local time." }
            Tool { text: "Add event"; selected: true; onClicked: page.backend.appointment(eventTitle.text, when.text.trim()) }
        }
    }
}
