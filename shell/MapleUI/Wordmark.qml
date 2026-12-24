import QtQuick
import "."

// Two font runs share a typographic baseline and one accessible name.
Item {
    id: mark
    property int pixelSize: 18
    property color ink: Style.ink
    readonly property string name: stem.text + suffix.text
    implicitWidth: Math.ceil(suffix.x + suffix.implicitWidth)
    implicitHeight: Math.ceil(Math.max(stem.height, suffix.y + suffix.height))
    baselineOffset: stem.baselineOffset
    Accessible.role: Accessible.StaticText
    Accessible.name: name

    Text {
        id: stem
        objectName: "wordmarkStem"
        text: "mapl"
        font.family: Style.serif
        font.pixelSize: mark.pixelSize
        font.variableAxes: ({ "wght": 500, "opsz": Math.max(9, Math.min(144, mark.pixelSize)) })
        font.letterSpacing: -0.025 * mark.pixelSize
        color: mark.ink
        Accessible.ignored: true
    }
    Text {
        id: suffix
        objectName: "wordmarkSuffix"
        anchors.baseline: stem.baseline
        x: stem.implicitWidth
        text: "OS"
        font.family: Style.sans
        font.pixelSize: mark.pixelSize
        font.variableAxes: ({ "wght": 400 })
        font.letterSpacing: -0.04 * mark.pixelSize
        color: mark.ink
        Accessible.ignored: true
    }
}
