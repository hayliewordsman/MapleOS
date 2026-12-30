import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts
import "MapleUI"

Popup {
    id: menu
    required property MapleTheme theme
    required property var installed
    required property bool musicEnabled
    property bool terminalEnabled: false
    property bool officeEnabled: false
    signal launch(string key, bool external)
    property string category: "All apps"
    readonly property var entries: {
        const builtins = [
            {name: "Thunderbird", key: "email", group: "Communication", icon: "mail", tone: 3, keywords: "mail calendar contacts address book"},
            {name: "App Market", key: "market", group: "System", icon: "layout-grid", tone: 0},
            {name: "Hub", key: "hub", group: "Communication", icon: "inbox", tone: 0},
            {name: "Files", key: "files", group: "Utilities", icon: "folder", tone: 1},
            {name: "Notes", key: "notes", group: "Office", icon: "notebook-pen", tone: 0},
            {name: "Settings", key: "settings", group: "System", icon: "settings", tone: 5}
        ]
        if (terminalEnabled)
            builtins.push({name:"mapl Browser",key:"browser",group:"Internet",icon:"globe",tone:3})
        if (terminalEnabled)
            builtins.push({name:"Terminal", key:"terminal", group:"Utilities", icon:"square-terminal", tone:4})
        if (officeEnabled)
            builtins.push({name: "mapl office", key: "office", group: "Office", icon: "file", tone: 1})
        if (musicEnabled)
            builtins.push({name: "Music", key: "music", group: "Media", icon: "headphones", tone: 2})
        return builtins.concat(installed.map(app => Object.assign({external:true}, app)))
                       .sort((a,b) => a.name.localeCompare(b.name))
    }
    readonly property var categories: {
        const result = [{name: "All apps", icon: "layout-grid"}]
        for (const app of entries)
            if (!result.some(c => c.name === app.group))
                result.push({name: app.group, icon: app.icon})
        return result.slice(0,1).concat(result.slice(1).sort((a,b) => a.name.localeCompare(b.name)))
    }
    readonly property string query: search.text.trim().toLowerCase()
    readonly property var matches: entries.filter(entry => query ?
        (entry.name+" "+(entry.keywords || "")).toLowerCase().includes(query) :
        category === "All apps" || category === entry.group)
    function choose(app) {
        if (!app) return
        close()
        Qt.callLater(menu.launch, app.key, !!app.external)
    }
    function selectGroup(name) {
        search.clear()
        category = name
        results.currentIndex = 0
        search.forceActiveFocus()
    }
    onAboutToShow: {
        selectGroup("All apps")
        groups.positionViewAtBeginning()
    }
    onOpened: search.forceActiveFocus()
    padding: 16
    focus: true
    modal: true
    dim: false
    width: Math.min(552, parent.width - 24)
    height: Math.min(552, parent.height - 166)
    background: Surface {}
    contentItem: ColumnLayout {
        spacing: 12
        TextField {
            id: search
            objectName: "appSearch"
            Layout.fillWidth: true
            implicitHeight: 44
            leftPadding: 42
            rightPadding: 36
            placeholderText: "Search applications"
            Accessible.name: placeholderText
            font.family: Style.sans
            font.pixelSize: 16
            color: menu.theme.ink
            placeholderTextColor: menu.theme.muted
            selectionColor: Style.selected
            background: Rectangle {
                color: Style.field
                border.color: search.activeFocus ? menu.theme.maple : Style.rule
                radius: 13
            }
            Glyph { x: 13; anchors.verticalCenter: parent.verticalCenter; symbol: "search"; tint: menu.theme.muted }
            Tool {
                visible: !!search.text
                anchors.right: parent.right
                anchors.verticalCenter: parent.verticalCenter
                symbol: "x"; hint: "Clear search"
                onClicked: menu.selectGroup("All apps")
            }
            onTextChanged: results.currentIndex = 0
            Keys.onDownPressed: results.incrementCurrentIndex()
            Keys.onUpPressed: results.decrementCurrentIndex()
            onAccepted: menu.choose(menu.matches[results.currentIndex])
        }
        RowLayout {
            Layout.fillWidth: true
            Layout.fillHeight: true
            spacing: 12
            ListView {
                id: groups
                Layout.preferredWidth: 182
                Layout.fillHeight: true
                clip: true
                spacing: 3
                model: menu.categories
                ScrollBar.vertical: ScrollBar { policy: size < 1 ? ScrollBar.AlwaysOn : ScrollBar.AlwaysOff }
                delegate: AbstractButton {
                    id: group
                    required property var modelData
                    objectName: "category-" + modelData.name
                    readonly property bool current: modelData.name === (menu.query ? "All apps" : menu.category)
                    width: ListView.view.width - 8
                    height: 41
                    padding: 10
                    hoverEnabled: true
                    Accessible.name: modelData.name
                    Accessible.selected: current
                    onClicked: menu.selectGroup(modelData.name)
                    background: Rectangle {
                        radius: 11
                        color: group.current ? Style.selected : group.hovered ? menu.theme.raised : "transparent"
                        border.color: group.visualFocus ? menu.theme.focus : "transparent"
                    }
                    contentItem: RowLayout {
                        spacing: 10
                        Glyph { symbol: group.modelData.icon; size: 18; tint: group.current ? Style.accentText : menu.theme.muted }
                        MapleText { text: group.modelData.name; emphasis: 550; font.pixelSize: 15; Layout.fillWidth: true }
                    }
                }
            }
            Rectangle { Layout.fillHeight: true; implicitWidth: 1; color: Style.rule }
            ListView {
                id: results
                objectName: "appResults"
                Layout.fillHeight: true
                Layout.fillWidth: true
                clip: true
                model: menu.matches
                spacing: 3
                ScrollBar.vertical: ScrollBar { policy: size < 1 ? ScrollBar.AlwaysOn : ScrollBar.AlwaysOff }
                MapleText { visible: !results.count; anchors.centerIn: parent; color: menu.theme.muted; text: "No matching applications" }
                delegate: AbstractButton {
                    id: result
                    required property var modelData
                    required property int index
                    objectName: "app-" + modelData.key
                    width: ListView.view.width - 8
                    height: 48
                    padding: 7
                    hoverEnabled: true
                    Accessible.name: modelData.name
                    onClicked: menu.choose(modelData)
                    background: Rectangle {
                        radius: 12
                        color: result.hovered || (search.activeFocus && results.currentIndex === result.index) ? menu.theme.raised : "transparent"
                        border.color: result.visualFocus ? menu.theme.focus : "transparent"
                    }
                    contentItem: RowLayout {
                        spacing: 12
                        Tile {
                            visible: !result.modelData.themeIcon
                            appKey: result.modelData.key; size: 34; symbol: result.modelData.icon; tone: result.modelData.tone
                        }
                        Button {
                            visible: !!result.modelData.themeIcon
                            icon.name: result.modelData.themeIcon || ""
                            icon.width: 30; icon.height: 30
                            icon.color: "transparent"
                            enabled: false
                            Accessible.ignored: true
                            background: null
                            padding: 2
                            implicitWidth: 34; implicitHeight: 34
                        }
                        MapleText { Layout.fillWidth: true; text: result.modelData.name; elide: Text.ElideRight; emphasis: 550 }
                    }
                }
            }
        }

        Rectangle { Layout.fillWidth: true; height: 1; color: Style.rule }
        RowLayout {
            Layout.fillWidth: true
            Tool {
                objectName: "menuSettings"
                text: "Settings"
                symbol: "settings"
                onClicked: menu.choose({key:"settings"})
            }
            Item { Layout.fillWidth: true }
            MapleText {
                text: menu.matches.length + (menu.matches.length === 1 ? " app" : " apps")
                color: menu.theme.muted
                font.pixelSize: 14
                Layout.rightMargin: 8
            }
        }
    }
}
