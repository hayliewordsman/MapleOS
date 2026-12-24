import QtQuick
import "."

Text {
    font.family: Style.sans
    property int emphasis: 400
    font.variableAxes: ({ "wght": emphasis, "opsz": 14 })
    font.pixelSize: 16
    color: Style.ink
    textFormat: Text.PlainText
}
