import QtQuick
import QtQuick.Controls.Basic
import "MapleUI"

Surface {
    id: dock
    shadowExtent: 6
    required property bool notesVisible
    signal launch(string destination)

    property var tasks: []
    property string personal: ""
    property bool settingsVisible: false
    property bool filesVisible: false
    property bool musicEnabled: false
    property bool officeVisible: false
    property bool musicVisible: false
    signal taskAction(int ident, string verb)
    signal options(string key)
    signal startPinned(string key)
    readonly property var fixed: [
        ["Apps", "layout-grid", 5],
        ["Thunderbird", "mail", 3], ["Files", "folder", 1], ["Notes", "notebook-pen", 0],
        ["Calls", "phone-incoming", 4]
    ]
    // Keep delegates alive while a pointer press transfers focus to the Dock.
    readonly property string keys: JSON.stringify(tasks.map(g => g.key))
    readonly property var items: {
        let result = fixed.map(entry => entry.slice())
        if (personal === "App Market") result.push(["App Market","layout-grid",0])
        if (officeVisible) result.push(["Office", "file", 1])
        if (musicEnabled) result.push(["Music", "headphones", 2])
        for (const key of JSON.parse(keys)) {
            if (key === "thunderbird") result.find(tile => tile[0] === "Thunderbird")[3] = key
            else result.push(["", "", 0, key])
        }
        result.push(["Settings", "settings", 5])
        return result
    }
    readonly property int tileSize: Math.max(42, Math.min(50, Math.floor((parent.width - 65) / items.length) - 11))
    readonly property bool overflow: strip.width + 30 > parent.width - 20
    width: Math.min(strip.width + 30, parent.width - 20)
    height: tileSize + 28
    radius: 23
    color: Style.light ? "#f9fffaf4" : "#f3262022"
    function scrollBy(amount) {
        viewport.contentX = Math.max(0, Math.min(viewport.contentWidth - viewport.width, viewport.contentX + amount))
    }
    Tool {
        objectName: "dockPrevious"
        visible: dock.overflow
        enabled: viewport.contentX > 0
        anchors.left: parent.left; anchors.verticalCenter: parent.verticalCenter
        symbol: "chevron-right"; rotation: 180; hint: "Previous apps"
        onClicked: dock.scrollBy(-viewport.width + dock.tileSize)
    }
    Tool {
        objectName: "dockNext"
        visible: dock.overflow
        enabled: viewport.contentX < viewport.contentWidth - viewport.width
        anchors.right: parent.right; anchors.verticalCenter: parent.verticalCenter
        symbol: "chevron-right"; hint: "More apps"
        onClicked: dock.scrollBy(viewport.width - dock.tileSize)
    }
    Flickable {
        id: viewport
        objectName: "dockViewport"
        anchors.fill: parent
        anchors.leftMargin: dock.overflow ? 36 : 15
        anchors.rightMargin: anchors.leftMargin
        contentWidth: strip.width
        contentHeight: height
        clip: dock.overflow
        interactive: dock.overflow
        boundsBehavior: Flickable.StopAtBounds
        onContentWidthChanged: Qt.callLater(dock.scrollBy, 0)
        onWidthChanged: Qt.callLater(dock.scrollBy, 0)
        Row {
            id: strip
            y: 11; spacing: 11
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
                        onActiveFocusChanged: if (activeFocus && dock.overflow) {
                            const pos = mapToItem(viewport, 0, 0).x
                            if (pos < 0) dock.scrollBy(pos)
                            else if (pos + width > viewport.width) dock.scrollBy(pos + width - viewport.width)
                        }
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
                            appKey: action.group?.key || (action.label === "Thunderbird" ? "email" : action.label === "Office" ? "office" : "")
                            symbol: action.group?.icon || modelData[1]; tone: action.group?.tone ?? modelData[2]
                            raised: true
                            size: dock.tileSize
                            border.color: action.visualFocus ? Style.focus : "transparent"
                            scale: action.down ? .95 : action.hovered ? 1.09 : 1
                            Behavior on scale { NumberAnimation { duration: Style.quick; easing.type: Easing.OutCubic } }
                        }
                        Rectangle {
                            visible: action.group ? action.group.windows.length > 0
                                  : action.label === dock.personal || action.label === "Notes" && dock.notesVisible
                                    || action.label === "Settings" && dock.settingsVisible
                                    || action.label === "Office" && dock.officeVisible
                                    || action.label === "Music" && dock.musicVisible || action.label === "Files" && dock.filesVisible
                            anchors.horizontalCenter: parent.horizontalCenter; y: parent.height + 6
                            color: Style.accentText; width: 5; height: 5; radius: 3
                        }
                    }
                }
            }
        }
    }
}
