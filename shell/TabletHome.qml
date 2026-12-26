import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts
import "MapleUI"

// The tablet's three pages live behind native application windows.
SwipeView {
    id: pages
    required property var shell
    required property var inbox
    required property var catalog
    required property bool working
    property alias hubHost: messages
    signal launch(string key, bool external)
    readonly property int inset: width >= 970 ? 48 : 22
    currentIndex: 1
    clip: true
    onCurrentIndexChanged: {
        if (!visible) return
        if (currentIndex === 2) shell.scanApps()
        shell.tabletHome()
    }
    function navigate(index) {
        if (currentIndex === index) shell.tabletHome()
        else setCurrentIndex(index)
    }
    component Heading: MapleText {
        font.family: Style.serif
        font.variableAxes: Style.noteAxes
        font.pixelSize: pages.height < 520 ? 32 : 40
    }
    component LaunchTile: AbstractButton {
        id: app
        required property var entry
        objectName: "tabletApp-" + entry.key
        Accessible.name: entry.name
        hoverEnabled: true
        onClicked: pages.launch(entry.key, !!entry.external)
        background: Rectangle {
            color: app.hovered || app.down ? Style.raised : "transparent"
            radius: 18; border.color: app.visualFocus ? Style.focus : "transparent"
        }
        contentItem: Column {
            spacing: 9
            Tile {
                anchors.horizontalCenter: parent.horizontalCenter
                size: 60; symbol: app.entry.icon; tone: app.entry.tone; raised: true
                visible: !app.entry.themeIcon
            }
            Button {
                anchors.horizontalCenter: parent.horizontalCenter
                visible: !!app.entry.themeIcon
                enabled: false; background: null; width: 60; height: 60
                icon.name: app.entry.themeIcon || ""; icon.color: "transparent"
                icon.width: 52; icon.height: 52
                Accessible.ignored: true
            }
            MapleText {
                width: parent.width; text: app.entry.name
                horizontalAlignment: Text.AlignHCenter; maximumLineCount: 2
                wrapMode: Text.Wrap; elide: Text.ElideRight
                emphasis: 550; font.pixelSize: 15
            }
        }
    }
    // Keep the same notification model, replies and filters across layouts.
    Item {
        Surface {
            anchors.fill: parent; anchors.margins: pages.inset / 2
            RowLayout {
                anchors.fill: parent; anchors.margins: 18; spacing: 18
                ColumnLayout {
                    Layout.preferredWidth: Math.min(246, pages.width * .28); Layout.maximumWidth: Layout.preferredWidth
                    Layout.fillHeight: true; spacing: 6
                    Heading { text: "Hub"; Layout.leftMargin: 10; Layout.bottomMargin: 8 }
                    ListView {
                        id: categories
                        Layout.fillWidth: true; Layout.fillHeight: true; Layout.minimumHeight: 0
                        clip: true; spacing: 4
                        model: ["All categories", "Texts", "Email", "Calls", "Calendar", "Apps"]
                        delegate: AbstractButton {
                            id: group
                            required property int index
                            required property string modelData
                            readonly property bool chosen: pages.inbox.category === modelData
                            readonly property int unread: pages.inbox.events.filter(e => !e.read && (!index || e.type === modelData)).length
                            objectName: "tabletCategory" + index
                            Accessible.name: modelData
                            width: categories.width; height: 54; padding: 10
                            onClicked: pages.inbox.selectCategory(modelData)
                            background: Rectangle {
                                color: group.chosen ? Style.selected : group.down ? Style.hover : "transparent"
                                border.color: group.visualFocus ? Style.focus : "transparent"; radius: 14
                            }
                            contentItem: RowLayout {
                                spacing: 10
                                Glyph { symbol: group.index ? pages.inbox.sources[group.modelData][0] : "inbox"; tint: Style.accent }
                                MapleText { text: group.index ? group.modelData : "All"; Layout.fillWidth: true; emphasis: 600; elide: Text.ElideRight }
                                MapleText { visible: group.unread && Preferences.badges && !Preferences.quiet; text: group.unread; color: Style.accentText }
                            }
                        }
                    }
                }
                Rectangle { width: 1; Layout.fillHeight: true; color: Style.rule }
                Item { id: messages; Layout.preferredWidth: 500; Layout.fillWidth: true; Layout.fillHeight: true }
            }
        }
    }
    Item {
        ColumnLayout {
            visible: !pages.working
            anchors.centerIn: parent
            width: Math.min(942, parent.width - pages.inset * 2)
            height: Math.min(pages.width < 760 && pages.height > 680 ? 650 : 455, parent.height - 30)
            spacing: 16
            RowLayout {
                Layout.fillWidth: true
                Heading { text: "Overview"; color: "#fffaf4" }
                Item { Layout.fillWidth: true }
                MapleText { text: Qt.formatDate(pages.shell.now, "dddd, MMMM d"); color: "#fffaf4"; emphasis: 600 }
            }
            GridLayout {
                Layout.fillHeight: true; Layout.fillWidth: true
                columns: pages.width < 760 && pages.height > 680 ? 1 : 2
                rowSpacing: 16; columnSpacing: 16
                Surface {
                    Layout.fillWidth: true; Layout.fillHeight: true; Layout.preferredWidth: 5; Layout.preferredHeight: 1
                    color: Style.panel
                    ColumnLayout {
                        anchors.fill: parent; anchors.margins: 18
                        RowLayout {
                            Tile { symbol: "notebook-pen"; tone: 0; size: 38 }
                            MapleText { text: "Notes"; Layout.fillWidth: true; emphasis: 600 }
                            Glyph { symbol: "chevron-right"; tint: Style.muted }
                        }
                        MapleText {
                            text: pages.shell.notebook.currentTitle; font.family: Style.serif
                            font.variableAxes: Style.noteAxes; font.pixelSize: 27
                            Layout.fillWidth: true; Layout.topMargin: 14; elide: Text.ElideRight
                        }
                        MapleText {
                            Layout.fillWidth: true; Layout.fillHeight: true; Layout.minimumHeight: 0
                            text: pages.shell.note.text || "Start writing…"
                            wrapMode: Text.Wrap; color: Style.muted; clip: true; elide: Text.ElideRight
                            lineHeight: 1.3
                        }
                    }
                    AbstractButton {
                        objectName: "tabletResume"; anchors.fill: parent
                        Accessible.name: "Resume Notes"
                        onClicked: pages.launch("notes", false)
                        background: Rectangle { radius: 21; color: "transparent"; border.color: parent.visualFocus ? Style.focus : "transparent" }
                    }
                }
                Surface {
                    Layout.fillWidth: true; Layout.fillHeight: true; Layout.preferredWidth: 4; Layout.preferredHeight: 1
                    ColumnLayout {
                        anchors.fill: parent; anchors.margins: 16; spacing: 8
                        MapleText { text: "Windows"; emphasis: 600; font.pixelSize: 20; Layout.leftMargin: 4 }
                        TaskList {
                            Layout.fillWidth: true; Layout.fillHeight: true; Layout.minimumHeight: 0
                            noteTitle: pages.shell.notebook.currentTitle
                            groups: pages.shell.tasks
                            includeFiles: pages.shell.filesOpen
                            includeMusic: pages.shell.musicVisible
                            includeOffice: pages.shell.officeVisible
                            includeSettings: pages.shell.settingsOpen
                            officeTitle: pages.shell.officeTitle
                            onBuiltIn: name => pages.launch(name.toLowerCase(), false)
                            onChoose: (ident,verb) => pages.shell.taskAction(ident,verb)
                        }
                        Tool {
                            objectName: "tabletPair"; text: "Notes and Files"; symbol: "panels-top-left"
                            Layout.fillWidth: true; implicitHeight: 48; selected: true
                            onClicked: pages.shell.pairWindows()
                        }
                    }
                }
            }
        }
    }
    Item {
        Surface {
            anchors.fill: parent; anchors.margins: pages.inset / 2
            ColumnLayout {
                anchors.fill: parent; anchors.margins: 24; spacing: 16
                RowLayout {
                    Layout.fillWidth: true
                    Heading { text: "Apps" }
                    Item { Layout.fillWidth: true }
                    TextField {
                        id: search
                        objectName: "tabletSearch"
                        Layout.preferredWidth: Math.min(320, pages.width * .43); implicitHeight: 48
                        font.family: Style.sans; font.pixelSize: 16; leftPadding: 42
                        placeholderText: "Search apps"; placeholderTextColor: Style.muted
                        Accessible.name: placeholderText; color: Style.ink
                        background: Rectangle { color: Style.field; radius: 15; border.color: search.activeFocus ? Style.focus : Style.rule }
                        Glyph { x: 14; anchors.verticalCenter: parent.verticalCenter; symbol: "search"; size: 19 }
                        onAccepted: if (apps.count) pages.launch(apps.model[0].key, !!apps.model[0].external)
                    }
                }
                GridView {
                    id: apps
                    Layout.fillWidth: true; Layout.fillHeight: true
                    clip: true; cellWidth: width / Math.max(3, Math.floor(width / 132)); cellHeight: 132
                    model: pages.catalog.filter(app => app.name.toLowerCase().includes(search.text.trim().toLowerCase()))
                    delegate: LaunchTile { required property var modelData; entry: modelData; width: apps.cellWidth; height: apps.cellHeight; padding: 10 }
                    MapleText { anchors.centerIn: parent; visible: !apps.count; text: "No matching apps"; color: Style.muted }
                    ScrollBar.vertical: ScrollBar {}
                }
            }
        }
    }
}
