import QtQuick
import QtQuick.Controls.Basic
import "."

Button {
    id: control
    property string symbol: ""
    property string hint: text
    property int size: 19
    property bool selected: false
    property bool solid: false
    property color tint: selected ? Style.accentText : Style.ink
    implicitWidth: text ? Math.max(40, implicitContentWidth + 24) : 36
    implicitHeight: 36
    font.family: Style.sans
    font.weight: Font.DemiBold
    font.pixelSize: 15
    padding: 0
    spacing: 7
    hoverEnabled: true
    Accessible.name: hint
    ToolTip.text: hint
    ToolTip.visible: hovered && hint !== "" && hint !== text
    ToolTip.delay: 600
    icon.source: symbol ? Style.icon(symbol) : ""
    icon.width: size
    icon.height: size
    icon.color: tint
    palette.buttonText: tint
    background: Rectangle {
        radius: 11
        border.color: control.visualFocus ? Style.focus : "transparent"
        color: control.selected ? Style.selected : control.hovered || control.down ? Style.hover
               : control.solid ? Style.raised : "transparent"
        Behavior on color { ColorAnimation { duration: Style.quick } }
    }
}
