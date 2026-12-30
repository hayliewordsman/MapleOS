import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts
import "MapleUI"

SwipeView {
    id: pages
    required property MapleTheme theme
    required property string draft
    required property string noteTitle
    signal personalRequested(string name)
    property alias personalHost: personalHost
    property alias hubPage: hubPage
    property alias officePage: officePage
    property bool officeEnabled: false
    property bool officeOpen: false
    property string officeTitle: ""
    signal officeRequested()
    property alias filesPage: fileHost
    property alias musicPage: musicPage
    property bool musicOpen: false
    property alias notePage: notePage
    property bool showCalls: true
    property bool liveSession: false
    property var installed: []
    signal refreshApps()
    signal launchExternal(string key)
    property var tasks: []
    property bool musicEnabled: false
    signal musicRequested()
    signal taskAction(int ident, string verb)
    signal categoryRequested(string category)
    property string activeApp: ""
    // Horizontal drags inside a running app belong to its content.
    interactive: !activeApp
    property alias settingsPage: settingsPage
    readonly property var samples: [
        {name: "Notes", icon: "notebook-pen", tone: 0},
        {name: "Messages", icon: "message-circle", tone: 2, type: "Texts"},
        {name: "Thunderbird", icon: "mail", tone: 3},
        {name:"App Market",icon:"layout-grid",tone:0},
        {name: "Calls", icon: "phone", tone: 4, type: "Calls"},
        {name: "Weather", icon: "cloud-sun", tone: 3, type: "Apps"},
        {name: "Hub", icon: "inbox", tone: 0, type: "All categories"},
        {name: "Settings", icon: "settings", tone: 5},
        {name:"Music",icon:"headphones",tone:2},
        {name:"Office",icon:"file",tone:1},
        {name:"Files",icon:"folder",tone:1},
        {name:"mapl Browser",icon:"globe",tone:3}
    ]
    function launch(app) {
        if (["Thunderbird","App Market","mapl Browser"].includes(app.name)) personalRequested(app.name)
        else if (app.name === "Office") officeRequested()
        else if (app.name === "Music") musicRequested()
        else if (app.name === "Notes" || app.name === "Settings" || app.name === "Files") {
            setCurrentIndex(1)
            activeApp = app.name
        } else categoryRequested(app.type)
    }
    clip: true
    currentIndex: 1
    // Keep the physical direction of the Hub gesture independent of text direction.
    LayoutMirroring.enabled: false

    function navigate(index) {
        activeApp = ""
        setCurrentIndex(index)
    }
    onCurrentIndexChanged: {
        if (currentIndex !== 1) activeApp = ""
        if (liveSession && currentIndex === 2) refreshApps()
    }

    Item { id: hubPage }

    Item {
        Item {
            id: notePage
            anchors.fill: parent
            visible: pages.activeApp === "Notes"
        }
        Item { id: personalHost; anchors.fill: parent; visible: pages.activeApp === "App Market" }
        Item { id: settingsPage; anchors.fill: parent; visible: pages.activeApp === "Settings" }
        Item { id: officePage; anchors.fill:parent; visible: pages.activeApp === "Office" }
        Item { id: fileHost; anchors.fill:parent; visible: pages.activeApp === "Files" }
        Item { id: musicPage; anchors.fill:parent; visible: pages.activeApp === "Music" }
        Cards { visible: !pages.activeApp && !pages.liveSession; overview: true }
        TaskList {
            visible: !pages.activeApp && pages.liveSession
            anchors.fill: parent
            anchors.margins: 12
            noteTitle: pages.noteTitle
            groups: pages.tasks
            includeOffice: pages.officeOpen
            officeTitle: pages.officeTitle
            includeMusic: pages.musicOpen
            onBuiltIn: name => pages.launch(pages.samples[name === "Notes" ? 0 : name === "Office" ? 9 : 8])
            onChoose: (ident, verb) => pages.taskAction(ident,verb)
        }
    }

    Item {
        Loader { anchors.fill: parent; active: !pages.liveSession; sourceComponent: Component { Cards { overview: false } } }
        ColumnLayout {
            visible: pages.liveSession
            anchors.fill: parent
            anchors.margins: height < 330 ? 7 : 18
            spacing: 12
            TextField {
                id: appSearch
                visible: pages.height > 405 || activeFocus
                Layout.fillWidth: true
                implicitHeight: 46
                leftPadding: 16; font.family: Style.sans; font.pixelSize: 16
                placeholderText: "Search apps"; Accessible.name: placeholderText
                color: Style.ink; placeholderTextColor: Style.muted
                background: Rectangle { radius: 14; color: Style.field; border.color: appSearch.activeFocus ? Style.accent : Style.rule }
                onAccepted: if (appGrid.count) appGrid.open(appGrid.model[0])
            }
            GridView {
                id: appGrid
                Layout.fillHeight: true; Layout.fillWidth: true; Layout.minimumHeight: 0
                clip: true
                cellWidth: width / Math.max(3, Math.floor(width / 92))
                cellHeight: height < 350 ? 77 : 105
                ScrollBar.vertical: ScrollBar {}
                readonly property var builtins: [0,9,8,1,2,10,3,11,6,7,4].filter(i =>
                    (i !== 4 || pages.showCalls) && (i !== 9 || pages.officeEnabled) && (i !== 8 || pages.musicEnabled)).map(i => pages.samples[i])
                model: !pages.liveSession ? [] : builtins.concat(pages.installed.slice().sort((a,b) => a.name.localeCompare(b.name))).filter(app =>
                    app.name.toLowerCase().includes(appSearch.text.trim().toLowerCase()))
                function open(app) {
                    appSearch.focus = false
                    if (app.key) pages.launchExternal(app.key)
                    else pages.launch(app)
                    appSearch.clear()
                }
                delegate: AbstractButton {
                    id: launcher
                    required property var modelData
                    objectName: "launch" + modelData.name
                    width: appGrid.cellWidth; height: appGrid.cellHeight
                    padding: 3
                    Accessible.name: modelData.name
                    onClicked: appGrid.open(modelData)
                    background: Rectangle { radius: 15; color: launcher.down || launcher.visualFocus ? Style.selected : "transparent" }
                    contentItem: Column {
                        spacing: 6
                        topPadding: 3
                        Button {
                            visible: !!launcher.modelData.themeIcon
                            anchors.horizontalCenter: parent.horizontalCenter
                            enabled: false; Accessible.ignored: true
                            width: launcher.height > 90 ? 56 : 40; height: width
                            icon.name: launcher.modelData.themeIcon || ""
                            icon.width: width; icon.height: height
                            padding: 0; icon.color: "transparent"; background: null
                        }
                        Tile {
                            visible: !launcher.modelData.themeIcon
                            anchors.horizontalCenter: parent.horizontalCenter
                            appKey: launcher.modelData.key || (launcher.modelData.name === "Thunderbird" ? "email" : "")
                            symbol: launcher.modelData.icon; tone: launcher.modelData.tone
                            raised: true; size: launcher.height > 90 ? 56 : 40
                        }
                        MapleText {
                            width: parent.width; elide: Text.ElideRight
                            horizontalAlignment: Text.AlignHCenter
                            text: launcher.modelData.name; color: "#fff8ef"
                            font.pixelSize: 14; emphasis: 600
                            style: Text.Raised; styleColor: "#55100a0a"
                        }
                    }
                }
            }
        }
    }

    component Cards: ColumnLayout {
        id: grid
        required property bool overview
        readonly property bool landscape: width > 530 && height < 480
        anchors.fill: parent
        anchors.margins: height < 300 ? 8 : 18
        spacing: height < 300 ? 6 : 20
        MapleText {
            visible: grid.height > 310
            Layout.topMargin: 22
            color: "#fff8ef"
            text: grid.overview ? "Overview" : "Apps"
            font.pixelSize: 35
            font.letterSpacing: -1
            emphasis: 600
        }
        GridLayout {
            Layout.fillWidth: true
            Layout.fillHeight: true
            columns: grid.overview ? (grid.landscape ? 4 : 2)
                       : pages.officeEnabled ? (grid.landscape ? 5 : 3) : grid.landscape ? 8 : 4
            columnSpacing: grid.overview ? 12 : 3
            rowSpacing: !grid.overview && pages.officeEnabled && grid.height < 380 ? 3 : 14
            Repeater {
                model: grid.overview ? [0, 5, 2, 1]
                    : pages.officeEnabled ? [0, 9, pages.musicEnabled ? 8 : 5, 1, 3, 10, 2, 6, 7]
                    : [0, 1, 2, 3, 4, pages.musicEnabled ? 8 : 5, 6, 7].filter(i => i !== 4 || pages.showCalls)
                Button {
                    id: card
                    required property int modelData
                    readonly property var app: pages.samples[modelData]
                    readonly property bool small: grid.overview && height < 195
                    objectName: (grid.overview ? "card" : "launch") + app.name
                    Layout.fillWidth: true
                    Layout.fillHeight: true
                    Layout.minimumWidth: 0
                    Layout.minimumHeight: 0
                    Layout.preferredWidth: 1
                    Layout.preferredHeight: grid.overview ? 222 : 110
                    Layout.maximumHeight: Layout.preferredHeight
                    Layout.alignment: Qt.AlignTop
                    padding: 0
                    Accessible.name: app.name
                    onClicked: pages.launch(app)
                    background: Rectangle {
                        radius: 19
                        color: card.hovered || card.down ? pages.theme.raised : grid.overview ? Style.light ? Style.paper : "#fc221e1f" : "transparent"
                        border.color: card.visualFocus ? pages.theme.focus : grid.overview ? Style.rule : "transparent"
                    }
                    contentItem: Item {
                        clip: true
                        Column {
                            visible: !grid.overview
                            anchors.centerIn: parent
                            spacing: 8
                            Tile {
                                raised: true
                                anchors.horizontalCenter: parent.horizontalCenter
                                size: Math.min(60, card.width - 12, Math.max(36, card.height - 26))
                                symbol: card.app.icon
                                tone: card.app.tone
                            }
                            MapleText {
                                anchors.horizontalCenter: parent.horizontalCenter
                                text: card.app.name
                                color: "#fff8ef"
                                emphasis: 600
                                font.pixelSize: card.width < 80 ? 12 : 14
                                style: Text.Raised
                                styleColor: "#55100a0a"
                            }
                        }
                        ColumnLayout {
                            visible: grid.overview
                            anchors.fill: parent
                            anchors.margins: card.small || card.width < 160 ? 10 : 14
                            spacing: card.small ? 5 : 9
                            RowLayout {
                                Glyph { symbol: card.app.icon; size: 18; tint: Style.tints[0] }
                                MapleText { text: card.app.name; font.pixelSize: 14; emphasis: 550 }
                            }
                            Rectangle { Layout.fillWidth: true; color: Style.rule; height: 1 }
                            ColumnLayout {
                                visible: !card.small && card.app.name === "Notes"
                                spacing: 8
                                MapleText {
                                    text: pages.noteTitle
                                    Layout.fillWidth: true; elide: Text.ElideRight
                                    font.family: Style.serif
                                    font.variableAxes: Style.noteAxes
                                    font.pixelSize: card.width < 160 ? 18 : 21
                                }
                                MapleText {
                                    Layout.fillWidth: true
                                    Layout.minimumHeight: 0
                                    text: pages.draft
                                    font.pixelSize: 13
                                    wrapMode: Text.Wrap
                                    color: pages.theme.muted
                                    maximumLineCount: 4
                                    elide: Text.ElideRight
                                }
                            }
                            ColumnLayout {
                                visible: !card.small && card.app.name === "Weather"
                                Layout.alignment: Qt.AlignHCenter
                                spacing: 2
                                Glyph { Layout.alignment: Qt.AlignHCenter; symbol: "cloud-sun"; size: 38; tint: Style.tints[1] }
                                MapleText { Layout.alignment: Qt.AlignHCenter; text: "14°"; emphasis: 600; font.pixelSize: 40 }
                                MapleText { text: "North Shore"; font.pixelSize: 14; color: pages.theme.muted }
                            }
                            ColumnLayout {
                                visible: !card.small && card.app.name === "Thunderbird"
                                Layout.alignment: Qt.AlignHCenter
                                Glyph { Layout.alignment: Qt.AlignHCenter; symbol: "mail"; size: 38; tint: Style.tints[3] }
                                MapleText { text: "Thunderbird"; font.pixelSize: 16; emphasis: 600 }
                            }
                            ColumnLayout {
                                visible: !card.small && card.app.name === "Messages"
                                spacing: 10
                                MapleText { text: "Sam Rivera"; font.pixelSize: 17; emphasis: 600 }
                                Rectangle {
                                    Layout.fillWidth: true
                                    implicitHeight: message.implicitHeight + 18
                                    radius: 11; color: pages.theme.raised
                                    MapleText {
                                        id: message
                                        x: 10; y: 9; width: parent.width - 20
                                        text: "See you at the trailhead at nine?"
                                        font.pixelSize: 13
                                        wrapMode: Text.Wrap
                                    }
                                }
                            }
                            MapleText {
                                visible: card.small
                                Layout.fillWidth: true
                                text: [pages.noteTitle, "Sam Rivera", "Photo walk", "", "", "14°  North Shore"][card.modelData] || ""
                                font.family: card.modelData === 0 ? Style.serif : Style.sans
                                font.variableAxes: card.modelData === 0 ? Style.noteAxes : ({"wght":600})
                                font.pixelSize: card.modelData === 0 ? 19 : 16
                                elide: Text.ElideRight
                            }
                            MapleText {
                                visible: card.small && card.height >= 104
                                Layout.fillWidth: true
                                color: pages.theme.muted
                                font.pixelSize: 13
                                text: [pages.draft, "See you at the trailhead at nine?", "Today, 9:00 AM", "", "", "Partly cloudy"][card.modelData] || ""
                                wrapMode: Text.Wrap
                                maximumLineCount: card.height > 123 ? 2 : 1
                                elide: Text.ElideRight
                            }
                            Item { Layout.fillHeight: true }
                        }
                    }
                }
            }
        }
        Item { Layout.fillHeight: true; Layout.preferredHeight: 1 }
    }
}
