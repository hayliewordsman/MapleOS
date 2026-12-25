import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts
import "MapleUI"

ColumnLayout {
    id: picker
    required property var documents
    signal imported(string title, string body)
    spacing: 8
    function refresh() {
        info.error = ""
        files.model = documents.listCopies()
        files.positionViewAtBeginning()
    }
    MapleText {
        id: info
        property string error: ""
        text: error || "Import text from Documents. Formatting and images are excluded. The original stays unchanged."
        color: error ? Style.amber : Style.muted
        font.pixelSize: 14
        wrapMode: Text.Wrap
        Layout.fillWidth: true
    }
    ListView {
        id: files
        Layout.fillHeight: true; Layout.minimumHeight: 0
        Layout.fillWidth: true; clip: true; spacing: 5
        ScrollBar.vertical: ScrollBar {}
        MapleText {
            visible: files.count === 0
            anchors.centerIn: parent
            text: "No .odt or .txt files found"
            color: Style.muted
            font.pixelSize: 14
        }
        delegate: AbstractButton {
            id: entry
            required property string modelData
            required property int index
            objectName: "importFile-" + index
            Accessible.name: modelData
            width: files.width - 6; height: 46; padding: 9
            hoverEnabled: true
            background: Rectangle {
                radius: 11; color: entry.hovered ? Style.hover : Style.field
                border.color: entry.visualFocus ? Style.focus : "transparent"
            }
            contentItem: RowLayout {
                Glyph { symbol: "file"; tint: Style.accent; size: 17 }
                MapleText { text: entry.modelData; font.pixelSize: 15; Layout.fillWidth: true; elide: Text.ElideMiddle }
                Glyph { symbol: "chevron-right"; tint: Style.muted; size: 16 }
            }
            onClicked: {
                const copy = picker.documents.importText(index)
                if (copy.error) info.error = copy.error
                else picker.imported(copy.title, copy.body)
            }
        }
    }
}
