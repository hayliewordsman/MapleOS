import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts
import "MapleUI"

Surface {
    id: notes
    required property MapleTheme theme
    required property bool mobile
    property bool nativeWindow: false
    required property bool maximized
    readonly property bool compact: mobile && height < 370
    property alias editor: editor
    property int checkedItems: 1
    signal minimize()
    signal maximize()
    signal closeNote()
    signal moved(real dx, real dy)
    floating: !mobile && !maximized
    color: "#221e1f"

    ColumnLayout {
        anchors.fill: parent
        spacing: 0
        RowLayout {
            Layout.fillWidth: true
            Layout.leftMargin: 20
            Layout.rightMargin: 9
            Layout.preferredHeight: notes.compact ? 38 : 50
            spacing: 8
            Glyph { symbol: "notebook-pen"; tint: notes.theme.maple; size: 19 }
            MapleText { text: "Notes"; emphasis: 600 }
            Item {
                Layout.fillWidth: true; Layout.fillHeight: true
                MouseArea {
                    anchors.fill: parent
                    enabled: !notes.mobile
                    property point start
                    onPressed: mouse => {
                        if (notes.nativeWindow) notes.Window.window.startSystemMove()
                        else start = mapToItem(null, mouse.x, mouse.y)
                    }
                    onPositionChanged: mouse => {
                        const p = mapToItem(null, mouse.x, mouse.y)
                        if (pressed && !notes.maximized && !notes.nativeWindow)
                            notes.moved(p.x - start.x, p.y - start.y)
                        start = p
                    }
                    onDoubleClicked: notes.maximize()
                }
            }
            Tool { visible: !notes.mobile; symbol: "minus"; size: 17; hint: "Minimize"; onClicked: notes.minimize() }
            Tool { visible: !notes.mobile; symbol: notes.maximized ? "copy" : "square"; size: 14; hint: "Toggle size"; onClicked: notes.maximize() }
            Tool { symbol: notes.mobile ? "arrow-left" : "x"; size: 18; hint: "Return to workspace"; onClicked: notes.closeNote() }
        }
        Rectangle { Layout.fillWidth: true; height: 1; color: Style.rule }
        RowLayout {
            visible: !notes.compact
            Layout.leftMargin: 23; Layout.rightMargin: 13
            Layout.preferredHeight: 54
            spacing: 12
            Glyph { symbol: "book-open"; size: 17; tint: notes.theme.muted }
            MapleText { text: "Personal"; color: notes.theme.muted; font.pixelSize: 15 }
            Glyph { symbol: "chevron-right"; size: 14; tint: notes.theme.muted }
            MapleText { text: "Outdoors"; color: notes.theme.muted; font.pixelSize: 15 }
            Item { Layout.fillWidth: true }
            Tool { symbol: "clipboard-copy"; hint: "Copy note"; size: 17; onClicked: {
                const pos = editor.cursorPosition
                editor.selectAll()
                editor.copy()
                editor.cursorPosition = pos
            } }
        }
        ScrollView {
            Layout.fillWidth: true; Layout.fillHeight: true
            Layout.minimumHeight: 0
            clip: true
            contentWidth: availableWidth
            Column {
                width: parent.width
                spacing: 0
                readonly property int margin: notes.compact ? 18 : Math.max(19, Math.min(42, width * .08))
                Item { width: 1; height: notes.compact ? 10 : 19 }
                MapleText {
                    leftPadding: parent.margin
                    text: "SATURDAY, OCTOBER 10"
                    font.pixelSize: 12; emphasis: 600; font.letterSpacing: 1.8
                    color: notes.theme.maple
                }
                Item { width: 1; height: notes.compact ? 4 : 13 }
                MapleText {
                    leftPadding: parent.margin
                    font.family: Style.serif; font.pixelSize: notes.compact ? 30 : notes.width < 400 ? 38 : 46
                    font.variableAxes: Style.noteAxes
                    objectName: "noteTitle"
                    font.letterSpacing: -1.1
                    text: "Field notes"
                }
                TextArea {
                    id: editor
                    objectName: "note"
                    focus: true
                    persistentSelection: true
                    width: parent.width
                    leftPadding: parent.margin; rightPadding: parent.margin
                    wrapMode: TextEdit.Wrap
                    color: "#e4d6cf"
                    selectionColor: notes.theme.maple
                    selectedTextColor: notes.theme.canvas
                    font.family: Style.sans; font.pixelSize: notes.compact ? 15 : 17
                    textFormat: TextEdit.PlainText
                    background: null
                    text: "The first maples are turning along the north trail. The colours are brightest just past the footbridge."
                }
                Item { width: 1; height: 16 }
                MapleText { text: "For the photo walk"; leftPadding: parent.margin; font.pixelSize: 17; emphasis: 700 }
                Item { width: 1; height: 6 }
                Repeater {
                    model: ["Charge camera batteries", "Pack the 35 mm lens", "Bring the trail map"]
                    CheckBox {
                        id: task
                        required property int index
                        required property string modelData
                        x: parent.margin; height: notes.mobile ? 44 : 34
                        width: parent.width - 2 * x
                        checked: !!(notes.checkedItems & (1 << index))
                        onToggled: notes.checkedItems ^= 1 << index
                        text: modelData
                        padding: 0
                        indicator: null
                        background: Rectangle { radius: 7; color: task.visualFocus ? notes.theme.line : "transparent" }
                        contentItem: Row {
                            spacing: 11
                            Glyph { anchors.verticalCenter: parent.verticalCenter; size: 19; symbol: task.checked ? "circle-check" : "circle"; tint: task.checked ? notes.theme.sage : notes.theme.muted }
                            MapleText {
                                anchors.verticalCenter: parent.verticalCenter
                                text: task.text
                                font.pixelSize: 17
                                font.strikeout: task.checked
                                color: task.checked ? notes.theme.muted : notes.theme.ink
                            }
                        }
                    }
                }
                Item { width: 1; height: 18 }
            }
        }
        Rectangle { Layout.fillWidth: true; color: Style.rule; height: 1 }
        RowLayout {
            Layout.leftMargin: 13; Layout.rightMargin: 20; Layout.preferredHeight: notes.compact ? 40 : 52
            Tool { symbol: "undo-2"; hint: "Undo"; opacity: editor.canUndo ? 1 : .55; onClicked: editor.undo() }
            Tool { symbol: "redo-2"; hint: "Redo"; opacity: editor.canRedo ? 1 : .55; onClicked: editor.redo() }
            Tool { symbol: "list-checks"; hint: "Add a list item"; onClicked: {
                editor.insert(editor.cursorPosition, "\n• ")
                editor.forceActiveFocus()
            } }
            Item { Layout.fillWidth: true }
            Glyph { symbol: "pencil"; tint: notes.theme.maple; size: 14 }
            MapleText { text: "Local draft"; color: notes.theme.muted; font.pixelSize: 14 }
        }
    }
}
