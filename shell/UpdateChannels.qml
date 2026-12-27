import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts
import "MapleUI"

ColumnLayout {
    id: channels
    required property var backend
    readonly property var labels: ["Stable only", "Stable and beta", "Stable, beta, and alpha"]
    property int pending: -1
    spacing: 6
    MapleText { text: "Update channel"; emphasis: 650; Layout.bottomMargin: 4 }
    Repeater {
        model: channels.labels
        Tool {
            required property string modelData
            required property int index
            objectName: "channel" + index
            text: modelData
            selected: Preferences.updateChannel === index
            symbol: selected ? "circle-check" : "circle"
            Accessible.selected: selected
            solid: true
            implicitHeight: 44
            Layout.fillWidth: true
            onClicked: {
                if (selected) return
                if (index === 0) Preferences.updateChannel = 0
                else { channels.pending = index; warning.open() }
            }
        }
    }
    Tool {
        text: "Check GitHub for updates"; symbol: "download"
        Layout.fillWidth: true; implicitHeight: 44
        enabled: !!channels.backend && !channels.backend.softwareBusy
        onClicked: channels.backend.software("check", Preferences.updateChannel + "/" + Style.version)
    }
    MapleText {
        Layout.fillWidth: true; Layout.bottomMargin: 12
        visible: !!text; text: channels.backend?.updateMessage || ""
        wrapMode: Text.Wrap; color: Style.muted; font.pixelSize: 14
    }
    Popup {
        id: warning
        parent: Overlay.overlay
        anchors.centerIn: parent
        width: Math.min(parent.width - 24, 390)
        padding: 18; modal: true; focus: true
        background: Surface {}
        onClosed: channels.pending = -1
        contentItem: ColumnLayout {
            spacing: 12
            MapleText { text: channels.pending === 2 ? "Allow alpha and beta builds?" : "Allow beta builds?"; emphasis: 650; Layout.fillWidth: true; wrapMode: Text.Wrap }
            MapleText {
                Layout.fillWidth: true; wrapMode: Text.Wrap; color: Style.muted; font.pixelSize: 15
                text: "Test builds may crash, lose data or prevent startup. Back up your files first. Switching back won’t undo an installed update."
            }
            RowLayout {
                Tool { text: "Cancel"; objectName: "cancelChannel"; solid: true; implicitHeight: 44; onClicked: warning.close() }
                Item { Layout.fillWidth: true }
                Tool {
                    text: "Confirm"; objectName: "confirmChannel"; selected: true; implicitHeight: 44
                    onClicked: { Preferences.updateChannel = channels.pending; warning.close() }
                }
            }
        }
    }
}
