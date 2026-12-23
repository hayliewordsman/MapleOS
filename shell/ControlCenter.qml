import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts
import "MapleUI"

Rectangle {
    id: center
    required property MapleTheme theme
    readonly property bool compact: height < 310
    property var media: null
    property bool hasShortcutKeys: false
    signal editKeys()
    signal dismiss()
    color: theme.panel
    radius: 18
    implicitHeight: 354
    clip: true

    // These controls are local to the preview. No host radio or power settings change.
    Flickable {
        anchors.fill: parent
        contentHeight: controls.implicitHeight + 36
        ColumnLayout {
            id: controls
            x: 18; y: center.compact ? 6 : 16
            width: parent.width - 36
            spacing: center.compact ? 6 : 12
            RowLayout {
                Layout.fillWidth: true
                MapleText { text: "Control Center"; font.pixelSize: 23; color: center.theme.ink; emphasis: 700 }
                Item { Layout.fillWidth: true }
                Tool {
                    visible: center.hasShortcutKeys
                    objectName: "editKeys"
                    symbol: "keyboard"; hint: "Keyboard shortcuts"
                    tint: center.theme.maple
                    onClicked: center.editKeys()
                }
                Tool {
                    id: done
                    objectName: "done"
                    text: "Done"
                    palette.buttonText: center.theme.ink
                    background: Rectangle { radius: 11; color: center.theme.raised }
                    onClicked: center.dismiss()
                }
            }
            RowLayout {
                visible: (center.media?.index ?? -1) >= 0
                Layout.fillWidth: true
                MapleText { text: center.media?.title || ""; Layout.fillWidth:true; elide: Text.ElideRight }
                Tool { symbol:center.media?.playing ? "pause" : "play";hint:center.media?.playing ? "Pause" : "Play";onClicked:center.media.toggle() }
                Tool { symbol:"skip";hint:"Next track";onClicked:center.media.step(1) }
            }
            GridLayout {
                Layout.fillWidth: true
                columns: 2
                columnSpacing: 10; rowSpacing: 10
                Repeater {
                    model: ["Wi-Fi", "Bluetooth", "Airplane mode", "Do not disturb"]
                    Button {
                        id: tile
                        required property int index
                        required property string modelData
                        Layout.fillWidth: true
                        Layout.preferredWidth: 1
                        Layout.preferredHeight: center.compact ? 60 : 86
                        objectName: modelData
                        checkable: true
                        checked: index < 2
                        Accessible.name: modelData
                        background: Rectangle {
                            radius: 14
                            color: tile.checked ? center.theme.maple : center.theme.raised
                            border.color: tile.visualFocus ? center.theme.focus : "transparent"
                        }
                        contentItem: Column {
                            spacing: center.compact ? 2 : 6
                            padding: 4
                            topPadding: center.compact ? 0 : 10
                            Glyph {
                                anchors.horizontalCenter: parent.horizontalCenter
                                symbol: ["wifi", "bluetooth", "plane", "moon"][tile.index]
                                tint: tile.checked ? center.theme.canvas : center.theme.ink
                                size: center.compact ? 20 : 24
                            }
                            MapleText {
                                anchors.horizontalCenter: parent.horizontalCenter
                                text: tile.modelData
                                emphasis: 600
                                color: tile.checked ? center.theme.canvas : center.theme.ink
                                font.pixelSize: 14
                            }
                        }
                    }
                }
            }
            RowLayout {
                Glyph { symbol: "sun"; tint: center.theme.maple }
                MapleText { font.pixelSize: 14; text: "Brightness"; color: center.theme.ink }
                Slider {
                    Layout.fillWidth: true
                    value: 0.7
                    Accessible.name: "Brightness"
                    palette.highlight: center.theme.maple
                }
            }
            MapleText { text: "Preview controls only"; font.pixelSize: 13; color: center.theme.muted }
        }
    }
}
