import QtQuick
import "."

Rectangle {
    id: surface
    property bool floating: true
    color: Style.surface
    radius: floating ? Style.panelRadius : 0
    border.color: floating ? Style.rule : "transparent"
    // The software renderer clips at each native window. Reserve a gutter
    // in the host and keep even the last, faintest layer inside that gutter.
    property int shadowExtent: 12
    readonly property int gutter: floating ? shadowExtent : 0
    Repeater {
        model: surface.gutter
        Rectangle {
            required property int index
            readonly property real distance: (index + 1) / surface.gutter
            z: -1
            anchors.fill: parent
            anchors.margins: -Math.ceil((index + 1) * .83)
            anchors.topMargin: -Math.ceil((index + 1) * .50)
            anchors.bottomMargin: -(index + 1)
            radius: surface.radius + (index + 1) * .8
            antialiasing: true
            color: "#0c0809"
            opacity: (Style.light ? .041 : .060) * (1 - distance * .95)
        }
    }
}
