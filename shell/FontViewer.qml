import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts
import "MapleUI"

Window {
    id: frame
    required property var viewer
    readonly property var face: viewer.info
    property bool installed: face.installed
    property string note: face.message || (face.installed ? "This family and style are already installed." :
                                          "Only your account will use this font.")
    title: "mapl Fonts"
    width: 680; height: 558
    minimumWidth: 410; minimumHeight: 430
    flags: Qt.Window | Qt.FramelessWindowHint
    color: "transparent"
    visible: true
    Shortcut { sequences: [StandardKey.Close]; onActivated: frame.close() }
    Shortcut { sequence: "Escape"; onActivated: frame.close() }
    Surface {
        id: card
        anchors.fill: parent
        floating: frame.visibility !== Window.Maximized
        anchors.margins: gutter
        ColumnLayout {
            anchors.fill: parent
            spacing: 0
            MapleBar {
                label: "Fonts"; glyph: "eye"; detail: frame.face.file
                Layout.fillWidth: true
                expanded: !card.floating
                onStartMove: frame.startSystemMove()
                onResizeWindow: card.floating ? frame.showMaximized() : frame.showNormal()
                onMinimize: frame.showMinimized()
                onCloseWindow: frame.close()
            }
            Rectangle { Layout.fillWidth: true; height: 1; color: Style.rule }
            ColumnLayout {
                Layout.margins: 22
                Layout.fillWidth: true; Layout.fillHeight: true
                spacing: 14
                ColumnLayout {
                    Layout.fillWidth: true; spacing: 3
                    MapleText {
                        Layout.fillWidth: true
                        objectName: "family"
                        text: frame.face.family || "Can’t preview this font"
                        textFormat: Text.PlainText
                        elide: Text.ElideRight
                        font.pixelSize: 26; emphasis: 600
                    }
                    MapleText {
                        Layout.fillWidth: true
                        visible: frame.face.ready
                        elide: Text.ElideRight; color: Style.muted
                        textFormat: Text.PlainText
                        text: [frame.face.style, frame.face.kind, frame.face.variable ? "Variable" : ""].filter(Boolean).join("  ·  ")
                    }
                }
                Rectangle {
                    Layout.fillHeight: true; Layout.fillWidth: true
                    radius: 15; color: Style.field
                    border.color: sample.activeFocus ? Style.focus : Style.rule
                    visible: frame.face.ready
                    ScrollView {
                        anchors.fill: parent; anchors.margins: 14
                        clip: true
                        contentWidth: availableWidth
                        TextArea {
                            id: sample
                            objectName: "sample"
                            Accessible.name: "Editable font preview"
                            textFormat: TextEdit.PlainText
                            wrapMode: TextEdit.Wrap
                            text: frame.face.sample || ""
                            placeholderText: "Type your own text"
                            placeholderTextColor: Style.muted
                            selectByMouse: true
                            font.family: frame.face.preview || Style.sans
                            font.styleName: frame.face.style || ""
                            font.pixelSize: size.value
                            color: Style.ink
                            selectedTextColor: Style.ink; selectionColor: Style.selected
                            background: null
                        }
                    }
                }
                RowLayout {
                    visible: frame.face.ready
                    Layout.fillWidth: true
                    MapleText { text: "Size"; color: Style.muted }
                    Slider {
                        id: size
                        objectName: "fontSize"
                        from: 12; to: 96; value: 38; stepSize: 1
                        Layout.fillWidth: true
                        Accessible.name: "Preview size"
                        palette.highlight: Style.accent; palette.mid: Style.hover
                        palette.button: Style.accent
                    }
                    MapleText { text: Math.round(size.value) + " px"; Layout.minimumWidth: 54 }
                    Tool { text: "Reset"; onClicked: { size.value = 38; sample.text = frame.face.sample || "" } }
                }
                Item { visible: !frame.face.ready; Layout.fillHeight: true }
                Rectangle { height: 1; color: Style.rule; Layout.fillWidth: true }
                RowLayout {
                    Layout.fillWidth: true; spacing: 12
                    MapleText {
                        objectName: "fontStatus"
                        Layout.fillWidth: true
                        text: frame.note
                        color: frame.installed ? Style.sage : Style.muted
                        font.pixelSize: 14; wrapMode: Text.Wrap
                    }
                    Tool {
                        objectName: "installFont"
                        visible: frame.face.ready && !frame.installed
                        symbol: "download"; text: "Install for me"
                        selected: true; implicitHeight: 44
                        onClicked: {
                            const result = frame.viewer.install()
                            frame.note = result.message
                            frame.installed = result.ok
                        }
                    }
                    Tool {
                        visible: !frame.face.ready || frame.installed
                        text: "Done"; selected: true; implicitHeight: 44
                        onClicked: frame.close()
                    }
                }
            }
        }
    }
}
