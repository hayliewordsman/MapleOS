pragma Singleton
import QtQuick

QtObject {
    readonly property FontLoader ui: FontLoader { source: "fonts/DMSans.ttf" }
    readonly property FontLoader editorial: FontLoader { source: "fonts/Fraunces.ttf" }
    readonly property string sans: ui.name
    readonly property string serif: editorial.name
    readonly property var noteAxes: ({ "wght": 460, "opsz": 44, "SOFT": 25 })
    readonly property color surface: "#211d1e"
    readonly property color rule: "#1cffffff"
    readonly property color selected: "#5b3a34"
    readonly property color accentText: "#ffd0bd"
    readonly property var tints: ["#f2a589", "#ecc388", "#bfd3ac", "#b5cedd", "#dfc6e6", "#f2e2d6"]
    readonly property var backgrounds: ["#50342f", "#483929", "#343e33", "#303b44", "#423644", "#433b39"]
    readonly property int panelRadius: 21
    readonly property int quick: 150
    readonly property int motion: 240
    function icon(name) { return Qt.resolvedUrl("icons/" + name + ".svg") }
}
