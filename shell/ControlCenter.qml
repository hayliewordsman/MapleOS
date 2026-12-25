import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts
import "MapleUI"

Rectangle {
    id: center
    required property MapleTheme theme
    readonly property bool compact: height < 310
    required property var status
    required property bool live
    signal control(string key, int value)
    property var media: null
    property bool hasShortcutKeys: false
    signal editKeys()
    signal dismiss()
    signal settingsRequested(string section)
    color: theme.panel
    radius: 18
    implicitHeight: 354
    clip: true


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
                MapleText { text: "Control Center"; font.pixelSize: center.width < 380 ? 18 : 23; color: center.theme.ink; emphasis: 700 }
                Item { Layout.fillWidth: true }
                Tool {
                    objectName: "controlSettings"
                    symbol: "settings"; hint: "Open Settings"
                    tint: center.theme.maple
                    onClicked: center.settingsRequested("")
                }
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
                    model: ["Wi-Fi", "Bluetooth", "Mute", "Do not disturb"]
                    Button {
                        id: tile
                        required property int index
                        required property string modelData
                        Layout.fillWidth: true
                        Layout.preferredWidth: 1
                        Layout.preferredHeight: center.compact ? 60 : 86
                        objectName: modelData
                        checkable: true
                        readonly property string command: ["wifi","bluetooth","muted","quiet"][index]
                        readonly property string section: index < 2 ? "Connections" : index === 2 ? "Sound & display" : "Hub"
                        enabled: index === 3 || center.status[command] !== undefined
                        checked: index === 3 ? Preferences.quiet : !!center.status[command]
                        onPressAndHold: center.settingsRequested(section)
                        TapHandler {
                            acceptedButtons: Qt.RightButton
                            onTapped: center.settingsRequested(tile.section)
                        }
                        ToolTip.text: "Right-click or hold for " + section
                        ToolTip.visible: hovered && !pressed
                        ToolTip.delay: 600
                        opacity: enabled ? 1 : .45
                        onToggled: center.control(command, checked ? 1 : 0)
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
                                symbol: ["wifi", "bluetooth", "volume-2", "moon"][tile.index]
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
                Tool {
                    objectName: "brightnessSettings"
                    symbol: "sun"; text: "Brightness"; hint: "Sound & display settings"
                    font.pixelSize: 14
                    onClicked: center.settingsRequested("Sound & display")
                }
                Slider {
                    Layout.fillWidth: true
                    enabled: center.status.brightness !== undefined
                    from: 5; to: 100
                    value: center.status.brightness ?? 5
                    onPressedChanged: if (!pressed && enabled) center.control("brightness", Math.round(value))
                    onMoved: if (!pressed) center.control("brightness", Math.round(value))
                    Accessible.name: "Brightness"
                    palette.highlight: center.theme.maple
                }
            }
            MapleText { text: !center.live ? "Preview controls only" : center.status.error || (center.status.network || "No active network"); font.pixelSize: 13; color: center.theme.muted }
        }
    }
}
