import QtQuick
import QtQuick.Controls.Basic
import "MapleUI"

Row {
    id: bar
    required property MapleTheme theme
    required property int page
    property string prefix: "tab"
    required property int unread
    signal navigate(int destination)

    Repeater {
        model: ["Hub", "Overview", "Apps"]
        Button {
            id: tab
            required property int index
            required property string modelData
            readonly property bool current: index === bar.page
            objectName: bar.prefix + modelData
            width: bar.width / 3
            height: bar.height
            Accessible.role: Accessible.PageTab
            Accessible.name: modelData + (index === 0 ? ", " + bar.unread + " unread" : "")
            Accessible.selected: current
            onClicked: bar.navigate(index)
            background: Rectangle {
                color: tab.hovered || tab.down ? bar.theme.raised : "transparent"
                border.color: tab.visualFocus ? bar.theme.focus : "transparent"
                radius: 12
            }
            contentItem: Column {
                spacing: 4
                Item {
                    anchors.horizontalCenter: parent.horizontalCenter
                    width: 24; height: 24
                    Glyph {
                        symbol: ["inbox", "panels-top-left", "layout-grid"][tab.index]
                        tint: tab.current ? bar.theme.maple : bar.theme.muted
                        size: 24
                    }
                    Rectangle {
                        x: 18; y: -4
                        visible: tab.index === 0 && Preferences.badges && !Preferences.quiet && bar.unread > 0
                        width: 17; height: 17; radius: 9
                        color: bar.theme.maple
                        MapleText {
                            anchors.centerIn: parent
                            text: bar.unread
                            emphasis: 700; font.pixelSize: 11
                            color: bar.theme.canvas
                        }
                    }
                }
                MapleText {
                    anchors.horizontalCenter: parent.horizontalCenter
                    text: tab.modelData
                    color: tab.current ? bar.theme.maple : bar.theme.muted
                    font.pixelSize: 13
                    emphasis: tab.current ? 700 : 400
                }
            }
        }
    }
}
