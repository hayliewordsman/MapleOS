import QtQuick
import "."

// Two font runs share a typographic baseline and one accessible name.
Item {
    id: mark
    property string product: "OS"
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
        font.family: Style.markStem.name
        font.pixelSize: mark.pixelSize
        font.weight: Font.DemiBold
        font.letterSpacing: -0.025 * mark.pixelSize
        color: mark.ink
        Accessible.ignored: true
    }
    Text {
        id: suffix
        objectName: "wordmarkSuffix"
        anchors.baseline: stem.baseline
        x: stem.implicitWidth
        text: mark.product === "OS" ? "OS" : " " + mark.product
        font.family: Style.markSuffix.name
        font.pixelSize: mark.pixelSize
        font.weight: Font.Medium
        font.letterSpacing: -0.04 * mark.pixelSize
        color: mark.ink
        Accessible.ignored: true
    }
}
