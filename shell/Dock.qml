import QtQuick
import QtQuick.Controls.Basic
import "MapleUI"

Surface {
    id: dock
    required property int unread
    required property bool hubVisible
    required property bool notesVisible
    signal launch(string destination)

    readonly property var items: [
        ["Overview", "layout-grid", 5], ["Hub", "inbox", 0], ["Messages", "message-circle", 2],
        ["Mail", "mail", 3], ["Files", "folder", 1], ["Notes", "notebook-pen", 0],
        ["Calendar", "calendar-days", 2], ["Calls", "phone-incoming", 4], ["Controls", "settings", 5]
    ]
    readonly property int tileSize: Math.min(50, Math.floor((parent.width - 70) / items.length) - 8)
    width: strip.width + 30
    height: tileSize + 28
    radius: 23
    color: "#f3262022"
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
                    visible: index === 1 || index === 8
                    anchors.verticalCenter: parent.verticalCenter
                    width: 1; height: 32; color: "#44ffffff"
                }
                AbstractButton {
                    id: action
                    readonly property string label: modelData[0]
                    objectName: "dock" + label
                    width: dock.tileSize; height: width
                    Accessible.name: label
                    hoverEnabled: true
                    ToolTip.text: label
                    ToolTip.visible: hovered
                    ToolTip.delay: 500
                    onClicked: dock.launch(label)
                    contentItem: Tile {
                        symbol: modelData[1]; tone: modelData[2]
                        raised: true
                        size: dock.tileSize
                        border.color: action.visualFocus ? "#ffd49b" : "transparent"
                        scale: action.down ? .95 : action.hovered ? 1.09 : 1
                        Behavior on scale { NumberAnimation { duration: Style.quick; easing.type: Easing.OutCubic } }
                    }
                    Rectangle {
                        visible: action.label === "Hub" && dock.unread > 0
                        x: parent.width - 15; y: -6; z: 2
                        height: 23; width: 23; radius: 12
                        color: "#e49b82"; border.width: 2; border.color: "#291e20"
                        MapleText { anchors.centerIn: parent; emphasis: 700; font.pixelSize: 13; color: "#231817"; text: dock.unread }
                    }
                    Rectangle {
                        visible: action.label === "Hub" && dock.hubVisible || action.label === "Notes" && dock.notesVisible
                        anchors.horizontalCenter: parent.horizontalCenter; y: parent.height + 6
                        color: "#f8ccad"; width: 5; height: 5; radius: 3
                    }
                }
            }
        }
    }
}
