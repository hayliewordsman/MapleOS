import QtQuick
import "MapleUI"

QtObject {
    // MapleOS starts in dark mode on every output.
    readonly property color canvas: Style.canvas
    readonly property color panel: Style.panel
    readonly property color raised: Style.raised
    readonly property color line: Style.hover
    readonly property color ink: Style.ink
    readonly property color muted: Style.muted
    readonly property color maple: Style.accent
    readonly property color amber: Style.amber
    readonly property color sage: Style.sage
    readonly property color focus: Style.focus
}
