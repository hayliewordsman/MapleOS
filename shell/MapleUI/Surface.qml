import QtQuick
import "."

Rectangle {
    id: surface
    property bool floating: true
    color: Style.surface
    radius: floating ? Style.panelRadius : 0
    border.color: floating ? Style.rule : "transparent"
    // Soft edges on the software renderer without a shader dependency.
    Repeater {
        model: surface.floating ? 7 : 0
        Rectangle {
            required property int index
            z: -1
            anchors.fill: parent
            anchors.margins: -1 - index * 2
            anchors.topMargin: -index
            anchors.bottomMargin: -4 - index * 3
            radius: surface.radius + index * 2
            color: "#090305"
            opacity: 0.075 - index * .009
        }
    }
}
