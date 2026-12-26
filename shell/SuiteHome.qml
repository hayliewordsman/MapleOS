import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts
import "MapleUI"

Item {
    id: home
    required property bool compact
    required property bool mobile
    required property string draftTitle
    signal launch(string module)
    signal draft()
    readonly property bool wide: width >= 570 && height >= 350
    readonly property int inset: compact ? 12 : wide ? 32 : 18
    readonly property var modules: [
        ["Writer", "Documents", "file", 3],
        ["Calc", "Spreadsheets", "layout-grid", 2],
        ["Impress", "Presentations", "panels-top-left", 0],
        ["Draw", "Drawings", "pencil", 1],
        ["Math", "Formulas", "calculator", 4],
        ["Base", "Databases", "archive", 5]
    ]
    Flickable {
        anchors.fill: parent
        clip: true
        contentHeight: layout.height + 2 * home.inset
        boundsBehavior: Flickable.StopAtBounds
        ScrollBar.vertical: ScrollBar {}
        ColumnLayout {
            id: layout
            x: home.inset; y: home.inset
            width: parent.width - 2 * x
            spacing: home.compact ? 8 : 16
            MapleText {
                visible: !home.compact
                text: "New file"
                font.family: Style.serif; font.variableAxes: Style.noteAxes
                font.pixelSize: 32
            }
            GridLayout {
                Layout.fillWidth: true
                columns: home.wide ? 3 : 2
                rowSpacing: home.compact ? 6 : 12
                columnSpacing: rowSpacing
                Repeater {
                    model: home.modules
                    delegate: AbstractButton {
                        id: tile
                        required property var modelData
                        objectName: "suite" + modelData[0]
                        Accessible.name: modelData[0] + ", " + modelData[1]
                        Layout.fillWidth: true
                        Layout.preferredWidth: 1
                        Layout.preferredHeight: home.compact ? 48 : home.wide ? 120 : 106
                        padding: home.compact ? 10 : 14
                        hoverEnabled: true
                        onClicked: home.launch(modelData[0].toLowerCase())
                        background: Rectangle {
                            radius: home.compact ? 12 : 16
                            color: tile.hovered || tile.down ? Style.hover : Style.field
                            border.color: tile.visualFocus ? Style.focus : Style.rule
                        }
                        contentItem: GridLayout {
                            columns: home.compact ? 2 : 1
                            columnSpacing: 9; rowSpacing: 2
                            Rectangle {
                                implicitWidth: home.compact ? 28 : 36
                                implicitHeight: implicitWidth
                                radius: 10
                                color: Style.backgrounds[tile.modelData[3]]
                                Glyph {
                                    anchors.centerIn: parent
                                    symbol: tile.modelData[2]
                                    size: home.compact ? 16 : 21
                                    tint: Style.tints[tile.modelData[3]]
                                }
                            }
                            MapleText {
                                Layout.fillWidth: true; elide: Text.ElideRight
                                text: tile.modelData[0] + (home.mobile && tile.modelData[0] === "Base" ? " *" : ""); emphasis: 600
                                font.pixelSize: home.compact ? 15 : 18
                            }
                            MapleText {
                                visible: !home.compact
                                Layout.fillWidth: true; elide: Text.ElideRight
                                text: tile.modelData[1]; color: Style.muted; font.pixelSize: 14
                            }
                        }
                    }
                }
            }
            AbstractButton {
                id: draft
                objectName: "quickDraft"
                Accessible.name: "Quick draft"
                Layout.fillWidth: true
                Layout.preferredHeight: home.compact ? 44 : 68
                padding: home.compact ? 10 : 15
                hoverEnabled: true
                onClicked: home.draft()
                background: Rectangle {
                    radius: 13
                    color: draft.down || draft.hovered ? Style.hover : Style.selected
                    border.color: draft.visualFocus ? Style.focus : "transparent"
                }
                contentItem: RowLayout {
                    spacing: 10
                    Glyph { symbol: "notebook-pen"; tint: Style.accentText; size: 20 }
                    ColumnLayout {
                        spacing: 0
                        Layout.fillWidth: true
                        MapleText { text: "Quick draft"; emphasis: 600; color: Style.accentText }
                        MapleText {
                            visible: !home.compact; Layout.fillWidth: true
                            text: home.draftTitle || "Write offline and save an ODT copy"
                            elide: Text.ElideRight; color: Style.muted; font.pixelSize: 13
                        }
                    }
                    Glyph { symbol: "chevron-right"; tint: Style.accentText; size: 18 }
                }
            }
            MapleText {
                Layout.fillWidth: true
                text: home.mobile ? "* Base works best on desktop" : "Powered by LibreOffice"
                horizontalAlignment: Text.AlignHCenter; color: Style.muted; font.pixelSize: 12
            }
        }
    }
}
