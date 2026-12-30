import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts
import "MapleUI"

Surface {
    id: app
    required property string title
    required property var backend
    required property var catalog
    required property bool mobile
    required property MapleTheme theme
    signal closeRequested()
    signal launch(string key, bool external)
    signal rescan()
    property string pending: ""
    function focusSearch() {
        if (!visible || !title) return
        search.forceActiveFocus(Qt.ShortcutFocusReason)
        search.selectAll()
    }
    Shortcut {
        sequence: "Ctrl+F"; enabled: !!app.title && app.visible
        onActivated: app.focusSearch()
    }
    readonly property string query: search.text.trim().toLowerCase()
    readonly property var rows: {
        let result = []
        const available = backend?.catalogue || []
        result = catalog.filter(a => a.key !== "market").map(a => {
            const match = available.find(b => a.key === b.key)
            return {name:a.name, key:a.key, icon:a.icon, tone:a.tone, external:!!a.external, installed:true,
                    flat:!!a.flatpak && match?.group === "Flathub", caption:!a.external ? "maplOS" :
                    a.key.startsWith("waydroid") ? "Android" : a.key.startsWith("wine") ? "Wine" : a.group}
        })
        for (const a of available) {
            if (catalog.some(b => b.key === a.key || b.key === "waydroid." + a.key)) continue
            const android = a.group === "Waydroid"
            result.push({name:a.name,key:a.key,android:android,bundled:android && a.issue === "",
                         caption:android ? (a.issue || "Android · Included with maplOS") : a.group,
                         flat:a.group === "Flathub"})
        }
        result.sort((a,b) => Number(!!a.installed) - Number(!!b.installed) || a.name.localeCompare(b.name))
        return result.filter(a => (a.name+" "+a.caption).toLowerCase().includes(query))
    }
    floating: !mobile
    onTitleChanged: { search.clear(); pending = "" }
    Connections {
        target: app.backend
        function onSoftwareChanged() { if (!app.backend.softwareBusy) app.rescan() }
    }
    component Field: TextField {
        Layout.fillWidth: true; implicitHeight: 44
        leftPadding: 12; color: Style.ink; placeholderTextColor: Style.muted
        font.family: Style.sans; font.pixelSize: 15
        Accessible.name: placeholderText
        background: Rectangle { color: Style.field; radius: 12; border.color: parent.activeFocus ? Style.focus : Style.rule }
    }
    ColumnLayout {
        anchors.fill: parent; anchors.margins: app.height < 365 ? 8 : 16
        spacing: app.height < 365 ? 5 : 10
        RowLayout {
            Tile { size: 34; symbol: "layout-grid"; tone: 0 }
            MapleText { text: app.title; font.pixelSize: 21; emphasis: 650; Layout.leftMargin: 4 }
            Item {
                Layout.fillWidth: true; implicitHeight: 40
                MouseArea { anchors.fill: parent; enabled: !app.mobile; onPressed: app.Window.window.startSystemMove() }
            }
            Tool { visible: !app.mobile; hint: "Close"; symbol: "x"; onClicked: app.closeRequested() }
        }
        Field {
            id: search
            placeholderText: "Search App Market"; objectName: "searchMarket"
            focus: !app.mobile
            focusPolicy: Qt.StrongFocus
            onTextChanged: { app.pending = ""; listing.positionViewAtBeginning() }
            onPressed: forceActiveFocus(Qt.MouseFocusReason)
            background: Rectangle {
                radius: 12; color: Style.field
                border.color: search.activeFocus ? Style.accent : Style.rule
            }
        }
        MapleText {
            Layout.fillWidth: true; visible: !!text
            text: app.backend?.marketMessage || "Optional downloads and installed apps"
            color: Style.muted; font.pixelSize: 13; wrapMode: Text.Wrap
        }
        Tool {
            visible: !!app.backend?.offerAndroidDesktop
            objectName: "androidDesktop"
            text: "Retry inside Android"
            solid: true
            onClicked: app.backend.software("android-desktop", "")
        }
        ListView {
            id: listing
            Layout.fillWidth: true; Layout.fillHeight: true; Layout.minimumHeight: 0
            clip: true; spacing: 6
            model: app.rows
            ScrollBar.vertical: ScrollBar {}
            MapleText { visible: listing.count === 0; anchors.centerIn: parent; color: Style.muted; text: "No matches" }
            delegate: Rectangle {
                id: row
                required property var modelData
                readonly property var entry: modelData
                readonly property bool confirming: app.pending === entry.key
                width: listing.width - 8; height: info.implicitHeight + 20
                color: Style.field; radius: 14
                ColumnLayout {
                    id: info
                    anchors.centerIn: parent; width: parent.width - 20
                    RowLayout {
                        Layout.fillWidth: true
                        Tile {
                            visible: !!row.entry.installed && app.width > 350
                            size: 36; appKey: row.entry.key
                            symbol: row.entry.icon || "layout-grid"; tone: row.entry.tone ?? 0
                        }
                        ColumnLayout {
                            Layout.fillWidth: true; spacing: 3
                            MapleText { text: row.entry.name; Layout.fillWidth: true; emphasis: 600; elide: Text.ElideRight }
                            MapleText { objectName: row.entry.android ? "storeStatus-" + row.entry.key : ""; text: row.entry.caption; Layout.fillWidth: true; font.pixelSize: 14; color: Style.muted; wrapMode: Text.Wrap; maximumLineCount: 3; elide: Text.ElideRight }
                        }
                        Tool {
                            visible: !!row.entry.installed
                            selected: true; text: "Open"; implicitHeight: 44
                            onClicked: app.launch(row.entry.key,row.entry.external)
                        }
                        Tool {
                            objectName: row.entry.android ? "store-" + row.entry.key : ""
                            visible: !!row.entry.flat || !!row.entry.bundled
                            text: row.confirming ? "Cancel" : row.entry.android ? "Open" : row.entry.installed ? "Manage" : "Get"
                            enabled: !app.backend?.softwareBusy; implicitHeight: 44; solid: true
                            onClicked: app.pending = row.confirming ? "" : row.entry.key
                        }
                    }
                    MapleText {
                        visible: row.confirming
                        Layout.fillWidth: true; wrapMode: Text.Wrap; font.pixelSize: 14
                        text: row.entry.android ? "Start Waydroid and open " + row.entry.name + "? The first launch sets up Android and installs this store from the included files. The store can connect to third-party services." : row.entry.installed ? "Removing the app leaves its data on this device." : "Install " + row.entry.key + " and its dependencies? This adds Flathub to your account if needed and grants the app its packaged permissions."
                    }
                    RowLayout {
                        visible: row.confirming
                        Tool {
                            objectName: row.entry.android ? "startAndroid" : ""
                            text: row.entry.android ? "Start Android" : row.entry.installed ? "Remove" : "Install"; selected: true
                            onClicked: { app.backend.software(row.entry.android ? "android" : row.entry.installed ? "uninstall" : "install",row.entry.key); app.pending = "" }
                        }
                        Tool {
                            visible: !!row.entry.installed; text: "Reset permissions"
                            onClicked: { app.backend.software("reset-permissions",row.entry.key); app.pending = "" }
                        }
                    }
                }
            }
        }
    }
}
