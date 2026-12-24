import QtQuick
import QtQuick.Controls.Basic
import "MapleUI"

Surface {
    id: dock
    required property int unread
    required property bool hubVisible
    required property bool notesVisible
    signal launch(string destination)

    property var tasks: []
    property bool filesVisible: false
    property bool musicEnabled: false
    property bool musicVisible: false
    signal taskAction(int ident, string verb)
    signal options(string key)
    signal startPinned(string key)
    readonly property var fixed: [
        ["Overview", "layout-grid", 5], ["Hub", "inbox", 0], ["Messages", "message-circle", 2],
        ["Mail", "mail", 3], ["Files", "folder", 1], ["Notes", "notebook-pen", 0],
        ["Calendar", "calendar-days", 2], ["Calls", "phone-incoming", 4]
    ]
    readonly property int limit: Math.max(0, Math.floor((parent.width - 58) / 49) - fixed.length - 2)
    // Keep delegates alive while a pointer press transfers focus to the Dock.
    readonly property string keys: JSON.stringify(tasks.slice(0, limit).map(g => g.key))
    readonly property var items: {
        let result = fixed.slice()
        if (musicEnabled) result.push(["Music", "headphones", 2])
        for (const key of JSON.parse(keys)) result.push(["", "", 0, key])
        result.push(["Settings", "settings", 5])
        return result
    }
    readonly property int tileSize: Math.min(50, Math.floor((parent.width - 47) / items.length) - 11)
    width: strip.width + 30
    height: tileSize + 28
    radius: 23
    color: Style.light ? "#f9fffaf4" : "#f3262022"
    Row {
        id: strip
        x: 15; y: 11; spacing: 11
        Repeater {
            model: dock.items
            Row {
                required property var modelData
                required property int index
                spacing: 11
                Rectangle {
                    visible: index === 1 || index === dock.items.length - 1
                    anchors.verticalCenter: parent.verticalCenter
                    width: 1; height: 32; color: Style.rule
                }
                AbstractButton {
                    id: action
                    readonly property string label: group ? group.label : modelData[0]
                    readonly property var group: modelData[3] ? dock.tasks.find(g => g.key === modelData[3]) : null
                    property bool wasFocused: false
                    onPressed: wasFocused = !!group?.windows[0]?.focused
                    objectName: "dock" + (group ? group.key : label)
                    width: dock.tileSize; height: width
                    Accessible.name: label
                    hoverEnabled: true
                    ToolTip.text: label
                    ToolTip.visible: hovered
                    ToolTip.delay: 500
                    onClicked: {
                        if (!group) dock.launch(label)
                        else if (!group.windows.length) dock.startPinned(group.key)
                        else if (group.windows.length > 1) dock.options(group.key)
                        else {
                            const win = group.windows[0]
                            dock.taskAction(win.id, wasFocused && !win.hidden ? "hide" : "focus")
                        }
                    }
                    TapHandler {
                        acceptedButtons: Qt.RightButton
                        enabled: !!action.group
                        onTapped: dock.options(action.group.key)
                    }
                    contentItem: Tile {
                        symbol: action.group?.icon || modelData[1]; tone: action.group?.tone ?? modelData[2]
                        raised: true
                        size: dock.tileSize
                        border.color: action.visualFocus ? Style.focus : "transparent"
                        scale: action.down ? .95 : action.hovered ? 1.09 : 1
                        Behavior on scale { NumberAnimation { duration: Style.quick; easing.type: Easing.OutCubic } }
                    }
                    Rectangle {
                        visible: !action.group && action.label === "Hub" && Preferences.badges && dock.unread > 0
                        x: parent.width - 15; y: -6; z: 2
                        height: 23; width: 23; radius: 12
                        color: Style.accent; border.width: 2; border.color: Style.surface
                        MapleText { anchors.centerIn: parent; emphasis: 700; font.pixelSize: 13; color: Style.canvas; text: dock.unread }
                    }
                    Rectangle {
                        visible: action.group ? action.group.windows.length > 0
                              : action.label === "Hub" && dock.hubVisible || action.label === "Notes" && dock.notesVisible
                                || action.label === "Music" && dock.musicVisible || action.label === "Files" && dock.filesVisible
                        anchors.horizontalCenter: parent.horizontalCenter; y: parent.height + 6
                        color: Style.accentText; width: 5; height: 5; radius: 3
                    }
                }
            }
        }
    }
}
