import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts
import "MapleUI"

ListView {
    id: list
    property var groups: []
    required property string noteTitle
    property bool includeNotes: true
    property bool includeSettings: false
    property bool includeFiles: false
    property bool includeOffice: false
    property string officeTitle: ""
    property bool includeMusic: false
    signal choose(int ident, string verb)
    signal builtIn(string name)
    clip: true
    spacing: 6
    boundsBehavior: Flickable.StopAtBounds
    ScrollBar.vertical: ScrollBar {}
    model: {
        const rows = [];
        if (includeNotes)
            rows.push({
                id: -1,
                label: "Notes",
                title: list.noteTitle,
                icon: "notebook-pen",
                tone: 0
            });
        if (includeSettings)
            rows.push({id: -5, label: "Settings", title: "System preferences", icon: "settings", tone: 5});
        if (includeFiles)
            rows.push({
                id: -3,
                label: "Files",
                title: "File browser",
                icon: "folder",
                tone: 1
            });
        if (includeOffice)
            rows.push({id: -4, label: "Office", title: list.officeTitle, icon: "file", tone: 1});
        if (includeMusic)
            rows.push({
                id: -2,
                label: "Music",
                title: "Now playing",
                icon: "headphones",
                tone: 2
            });
        for (const group of groups)
            for (const win of group.windows)
                rows.push(win);
        return rows;
    }
    delegate: Item {
        id: item
        required property var modelData
        readonly property var task: modelData
        width: ListView.view.width - 8
        height: 62
        Button {
            id: activate
            objectName: "task" + item.task.id
            anchors.fill: parent
            anchors.rightMargin: actions.width
            Accessible.name: item.task.label + " " + item.task.title
            onClicked: item.task.id < 0 ? list.builtIn(item.task.label) : list.choose(item.task.id, "focus")
            background: Rectangle {
                radius: 14
                color: activate.hovered ? Style.hover : Style.raised
                border.color: activate.visualFocus ? Style.focus : Style.rule
            }
            contentItem: RowLayout {
                spacing: 10
                Tile {
                    Layout.leftMargin: 5
                    appKey: item.task.key || (item.task.label === "Office" ? "office" : "")
                    symbol: item.task.icon
                    tone: item.task.tone
                    size: 38
                }
                ColumnLayout {
                    Layout.fillWidth: true
                    spacing: 1
                    MapleText {
                        Layout.fillWidth: true
                        text: item.task.label
                        emphasis: 600
                        elide: Text.ElideRight
                    }
                    MapleText {
                        Layout.fillWidth: true
                        elide: Text.ElideRight
                        text: (item.task.hidden ? "Minimized · " : "") + item.task.title
                        color: Style.muted
                        font.pixelSize: 13
                    }
                }
            }
        }
        Row {
            id: actions
            anchors.right: parent.right
            anchors.verticalCenter: parent.verticalCenter
            Tool {
                visible: item.task.id > 0 && !item.task.hidden
                symbol: "minus"
                hint: "Minimize"
                onClicked: list.choose(item.task.id, "hide")
            }
            Tool {
                visible: item.task.id > 0
                symbol: "x"
                hint: "Close"
                onClicked: list.choose(item.task.id, "close")
            }
        }
    }
}
