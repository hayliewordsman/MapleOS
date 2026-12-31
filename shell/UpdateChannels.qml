import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts
import "MapleUI"

ColumnLayout {
    id: channels
    required property var backend
    readonly property var labels: ["Stable only", "Stable and beta", "Stable, beta, and alpha"]
    required property var recovery
    property var requested: null
    property bool staged: false
    readonly property bool queued: staged || !!backend?.restartReady
    readonly property var offer: !queued && backend?.updateOffer?.channel === Preferences.updateChannel ? backend.updateOffer : null
    property var approved: null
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
            enabled: !channels.backend?.softwareBusy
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
        objectName: "checkUpdate"
        visible: !channels.queued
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
    ColumnLayout {
        visible: !!channels.offer
        Layout.fillWidth: true
        MapleText {
            Layout.fillWidth: true; wrapMode: Text.Wrap; emphasis: 650
            text: "maplOS " + (channels.offer?.tag?.slice(1) || "") + " available"
        }
        MapleText {
            Layout.fillWidth: true; wrapMode: Text.Wrap; color: Style.muted; font.pixelSize: 14
            text: "Verified release · " + (channels.offer?.arch || "") + " · up to " +
                  Math.ceil((channels.offer?.size || 0) / 1048576) + " MiB"
        }
        Tool {
            objectName: "installUpdate"
            Layout.fillWidth: true; implicitHeight: 44; selected: true
            text: "Download and install"; symbol: "download"
            enabled: !!channels.offer && !channels.backend?.softwareBusy
            onClicked: { channels.approved = channels.offer; installPrompt.open() }
        }
    }
    Tool {
        objectName: "restartUpdate"
        visible: channels.queued && !channels.backend?.remoteSession
        enabled: !channels.backend?.softwareBusy
        Layout.fillWidth: true; implicitHeight: 44; selected: true
        text: "Restart to finish"
        onClicked: installPrompt.open()
    }
    Popup {
        id: installPrompt
        parent: Overlay.overlay
        anchors.centerIn: parent
        width: Math.min(parent.width - 24, 410)
        height: Math.min(parent.height - 24, installContent.implicitHeight + 32)
        modal: true; focus: true; padding: 16
        onOpened: cancelInstall.forceActiveFocus()
        onClosed: channels.approved = null
        background: Surface {}
        contentItem: ScrollView {
            clip: true; contentWidth: availableWidth
            ColumnLayout {
                id: installContent
                width: parent.width; spacing: 12
                MapleText {
                    Layout.fillWidth: true; wrapMode: Text.Wrap; emphasis: 650
                    text: channels.approved ? "Install maplOS " + channels.approved.tag.slice(1) + "?" : "Restart now?"
                }
                MapleText {
                    Layout.fillWidth: true; wrapMode: Text.Wrap; color: Style.muted; font.pixelSize: 14
                    text: channels.approved
                        ? "Back up important files first. After administrator approval, maplOS will download and verify the system image. You choose when to restart."
                        : "Save your work before restarting. All apps will close and remote sessions will end."
                }
                RowLayout {
                    Tool { id: cancelInstall; objectName: "cancelInstall"; text: "Cancel"; implicitHeight: 44; solid: true; onClicked: installPrompt.close() }
                    Item { Layout.fillWidth: true }
                    Tool {
                        objectName: "confirmInstall"; text: channels.approved ? "Install" : "Restart"
                        implicitHeight: 44; selected: true
                        enabled: !channels.backend?.softwareBusy && (channels.approved ?
                            channels.offer?.token === channels.approved.token && channels.offer?.channel === channels.approved.channel : channels.queued)
                        onClicked: {
                            const target = channels.approved
                            if (target) channels.backend.software("stage", target.channel + "/" + target.tag + "/" + target.token)
                            else channels.backend.software("restart", "")
                            installPrompt.close()
                        }
                    }
                }
            }
        }
    }
    Tool {
        id: advanced
        objectName: "advancedUpdates"
        text: "Advanced"
        symbol: checked ? "chevron-down" : "chevron-right"
        Layout.fillWidth: true; implicitHeight: 44; solid: true
        checkable: true
    }
    ColumnLayout {
        visible: advanced.checked
        Layout.fillWidth: true
        spacing: 8
        MapleText {
            text: channels.queued ? "Restart to use the selected system." : channels.recovery.stable
                ? "Last stable version · " + channels.recovery.stable.version
                : "No saved stable version is available on this device."
            Layout.fillWidth: true; wrapMode: Text.Wrap; font.pixelSize: 14; color: Style.muted
        }
        Repeater {
            model: ["stable", "previous"]
            Tool {
                required property string modelData
                readonly property var target: channels.recovery[modelData]
                readonly property bool stable: modelData === "stable"
                objectName: stable ? "restoreStable" : "restorePrevious"
                visible: !channels.queued && (stable || (!!target && target.digest !== channels.recovery.stable?.digest))
                enabled: !!target && !!channels.backend && !channels.backend.softwareBusy
                opacity: enabled ? 1 : .55
                implicitHeight: 44; Layout.fillWidth: true; solid: true
                symbol: "undo-2"
                text: stable ? "Roll back to stable" : "Roll back to previous system"
                onClicked: {
                    channels.requested = {kind:modelData,digest:target.digest,version:target.version || ""}
                    confirmRollback.open()
                }
            }
        }
        MapleText {
            visible: !channels.queued && !!channels.recovery.previous
            text: "The previous system may be a test build. It can differ from the last stable version."
            Layout.fillWidth: true; wrapMode: Text.Wrap; font.pixelSize: 14; color: Style.muted
        }
    }
    Popup {
        id: confirmRollback
        objectName: "rollbackPrompt"
        parent: Overlay.overlay
        anchors.centerIn: parent
        width: Math.min(parent.width - 24, 410)
        height: Math.min(parent.height - 24, confirmation.implicitHeight + 32)
        modal: true; focus: true; padding: 16
        onOpened: cancelRollback.forceActiveFocus()
        onClosed: channels.requested = null
        background: Surface {}
        contentItem: ScrollView {
            clip: true
            contentWidth: availableWidth
            ColumnLayout {
                id: confirmation
                width: parent.width
                spacing: 12
                MapleText {
                    Layout.fillWidth: true; wrapMode: Text.Wrap; emphasis: 650
                    text: channels.requested?.kind === "stable" ? "Restore maplOS " + channels.requested.version + "?" : "Restore the previous system?"
                }
                MapleText {
                    Layout.fillWidth: true; wrapMode: Text.Wrap; color: Style.muted; font.pixelSize: 14
                    text: "Image " + (channels.requested?.digest.slice(7,19) || "") + " will start on the next reboot. Personal files stay in place. System settings may revert and older apps may not read newer data. Back up important files first."
                }
                RowLayout {
                    Tool { id: cancelRollback; objectName: "cancelRollback"; text: "Cancel"; implicitHeight: 44; solid: true; onClicked: confirmRollback.close() }
                    Item { Layout.fillWidth: true }
                    Tool {
                        objectName: "confirmRollback"; text: "Roll back"; selected: true; implicitHeight: 44
                        enabled: !!channels.requested && !channels.backend?.softwareBusy && channels.recovery[channels.requested.kind]?.digest === channels.requested.digest
                        onClicked: {
                            channels.backend.software("rollback",channels.requested.kind + "/" + channels.requested.digest)
                            confirmRollback.close()
                        }
                    }
                }
            }
        }
    }
    // ListView spacing applies between rows, not between the header and row one.
    Item { Layout.preferredHeight: 10 }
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
