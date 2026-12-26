import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts
import "MapleUI"

// Read-only system information is separate from controls that change state.
ListView {
    id: details
    property var backend: null
    required property string page
    readonly property string attribution: "maplOS is based on " + (status.baseOS || (live ? "Linux" : "Fedora Linux 44")) + "."
    required property var status
    required property bool live
    required property var installed
    signal openSection(string label)
    readonly property var system: status.system || {}
    readonly property var images: status.deployments || {}
    function runtime(found) {
        return !live ? "Requires a live session" : found === undefined ? "Unavailable"
                : found ? "Launcher detected" : "No launcher detected"
    }
    function space(bytes) {
        return bytes === undefined ? "Unavailable" : (bytes / 1073741824).toFixed(1) + " GiB"
    }
    model: {
        switch (page) {
        case "Open source acknowledgements":
            return [
                ["Fedora Project", attribution, "archive", 0],
                ["Sway and Wayland", "Window management and display protocol.", "panels-top-left", 3],
                ["Qt and PySide", "User interface and Python bindings.", "layout-grid", 2],
                ["LibreOffice", "mapl office uses the LibreOffice suite from The Document Foundation and contributors.", "file", 1],
                ["Fraunces and DM Sans", "Typefaces distributed under the SIL Open Font License.", "book-open", 1],
                ["Lucide and Feather", "Icons distributed under the ISC and MIT licences.", "eye", 4]
            ]
        case "Accounts & privacy":
            return [
                ["Local account", system.account || (live ? "Unavailable" : "Preview session"), "house", 3],
                ["Sign-in", "Local username and password.", "lock", 4],
                ["Lock screen", "Press Super+L in the installed Sway session.", "keyboard", 1, backend ? "Lock" : ""],
                ...(backend ? [["Mail & messages", backend.accounts.length + " mail accounts · Contacts and calendar", "mail", 1, "Mail & messages"],
                              ["App notifications", backend.connected ? "Delivered to Hub" : "Notification service unavailable", "inbox", 3]] : []),
                ["Message privacy", "Manage message previews and badges in Hub.", "eye", 0, "Hub"]
            ]
        case "Power & storage":
            return [
                ["Battery", status.battery === undefined ? "No battery reported" : status.battery + "%", "battery-full", 2],
                ["Home storage", space(system.free) + (system.total ? " free of " + space(system.total) : ""), "folder", 1, backend ? "Files" : ""],
                ["Screen brightness", "Adjust in Sound & display.", "sun", 0, "Sound & display"]
            ]
        case "Apps":
            return [
                ["Android · Waydroid", runtime(system.waydroid), "phone", 2],
                ["Windows · Wine", runtime(system.wine), "panels-top-left", 3],
                ["Desktop applications", live ? installed.length + " launchers found" : "Available in the installed session", "layout-grid", 0],
                ...installed.map(entry => [entry.name, entry.group, entry.icon, entry.tone])
            ]
        case "System updates":
            return [
                ["maplOS " + Style.version, "System version", "download", 0],
                ["System image", system.atomic ? "Booted from an OSTree deployment" : "No active deployment reported", "archive", 3],
                ...(images.booted ? [["Running image", images.booted, "circle-check", 2]] : []),
                ...(images.staged ? [["Ready on restart", images.staged, "download", 1]] : []),
                ...(images.rollback ? [["Previous image", images.rollback, "undo-2", 2]] : []),
                ["Update channel", "No public update channel is configured. Try new builds in a fresh virtual machine.", "cloud-sun", 1],
                ["Recovery", "If available, choose the previous deployment in the boot menu.", "undo-2", 2]
            ]
        default: return []
        }
    }
    visible: count > 0
    onPageChanged: positionViewAtBeginning()
    clip: true
    spacing: 8
    boundsBehavior: Flickable.StopAtBounds
    ScrollBar.vertical: ScrollBar {}
    delegate: Rectangle {
        id: row
        required property var modelData
        width: details.width - 8
        height: content.implicitHeight + 24
        radius: 14
        color: Style.field
        RowLayout {
            id: content
            anchors.verticalCenter: parent.verticalCenter
            x: 12; width: parent.width - 24; spacing: 12
            Tile { size: 32; symbol: row.modelData[2]; tone: row.modelData[3] }
            ColumnLayout {
                Layout.fillWidth: true
                spacing: 3
                MapleText { text: row.modelData[0]; Layout.fillWidth: true; wrapMode: Text.Wrap; emphasis: 600 }
                MapleText { objectName: row.modelData[0] === "Fedora Project" ? "attribution" : ""; text: row.modelData[1]; Layout.fillWidth: true; wrapMode: Text.Wrap; font.pixelSize: 14; color: Style.muted }
            }
            Tool {
                visible: !!row.modelData[4]
                hint: "Open " + (row.modelData[4] || "")
                symbol: "chevron-right"
                onClicked: details.openSection(row.modelData[4])
            }
        }
    }
}
