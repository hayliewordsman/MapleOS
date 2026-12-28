import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts
import "MapleUI"

ColumnLayout {
    id: library
    required property var entries
    required property int current
    required property bool compact
    signal chosen(int index)
    spacing: compact ? 6 : 12
    function reset() {
        search.clear()
        list.positionViewAtBeginning()
    }
    readonly property var results: {
        const query = search.text.trim().toLowerCase()
        const ids = []
        for (let i = entries.length - 1; i >= 0; --i) {
            const row = entries[i]
            if ((row.title.trim() || "Untitled").toLowerCase().includes(query)
                    || row.body.toLowerCase().includes(query)) ids.push(i)
        }
        return ids
    }
    TextField {
        id: search
        objectName: "searchNotes"
        Layout.fillWidth: true
        Layout.leftMargin: 16; Layout.rightMargin: 16
        implicitHeight: library.compact ? 37 : 44
        leftPadding: 38; rightPadding: 36
        placeholderText: "Search titles and text"
        Accessible.name: placeholderText
        font.family: Style.sans; font.pixelSize: 15
        color: Style.ink; placeholderTextColor: Style.muted
        selectionColor: Style.selected; selectedTextColor: Style.ink
        background: Rectangle {
            radius: 12; color: Style.field
            border.color: search.activeFocus ? Style.focus : Style.rule
        }
        Glyph { x: 12; anchors.verticalCenter: parent.verticalCenter; symbol: "search"; size: 17; tint: Style.muted }
        Tool {
            visible: search.text.length > 0
            anchors.right: parent.right; anchors.verticalCenter: parent.verticalCenter
            symbol: "x"; size: 16; hint: "Clear search"
            onClicked: { search.clear(); search.forceActiveFocus() }
        }
        onAccepted: if (library.results.length) library.chosen(library.results[0])
    }
    ListView {
        id: list
        objectName: "notesList"
        Layout.fillWidth: true; Layout.fillHeight: true; Layout.minimumHeight: 0
        Layout.leftMargin: 16; Layout.rightMargin: 16
        Layout.bottomMargin: library.compact ? 6 : 16
        model: library.results
        clip: true; spacing: 7
        boundsBehavior: Flickable.StopAtBounds
        ScrollBar.vertical: ScrollBar {}
        MapleText {
            anchors.centerIn: parent
            visible: !list.count
            text: library.entries.length ? "No matching notes" : "No notes yet"
            color: Style.muted
        }
        delegate: AbstractButton {
            id: card
            required property int modelData
            readonly property var entry: library.entries[modelData]
            readonly property bool chosen: library.current === modelData
            objectName: "savedNote-" + modelData
            width: list.width - 5
            height: library.compact ? 64 : 82
            padding: library.compact ? 8 : 14
            hoverEnabled: true
            text: entry.title.trim() || "Untitled"
            onClicked: library.chosen(modelData)
            background: Rectangle {
                radius: 12
                color: card.chosen ? Style.selected : card.hovered ? Style.hover : Style.field
                border.color: card.visualFocus ? Style.focus : "transparent"
            }
            contentItem: ColumnLayout {
                spacing: 2
                RowLayout {
                    Layout.fillWidth: true
                    MapleText {
                        Layout.fillWidth: true
                        font.family: Style.serif; font.variableAxes: Style.noteAxes
                        font.pixelSize: library.compact ? 19 : 23
                        text: card.text; elide: Text.ElideRight
                    }
                    Glyph {
                        symbol: card.chosen ? "pencil" : "chevron-right"
                        size: 16; tint: card.chosen ? Style.accentText : Style.muted
                    }
                }
                MapleText {
                    Layout.fillWidth: true
                    text: card.entry.body.trim().replace(/\s+/g, " ") || "Empty note"
                    elide: Text.ElideRight
                    color: card.chosen ? Style.accentText : Style.muted
                    font.pixelSize: 14
                }
            }
        }
    }
}
