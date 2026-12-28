pragma Singleton
import QtQuick
import "."

QtObject {
    readonly property FontLoader ui: FontLoader { source: "fonts/DMSans.ttf" }
    readonly property FontLoader editorial: FontLoader { source: "fonts/Fraunces.ttf" }
    readonly property FontLoader markStem: FontLoader { source: "fonts/mapl-Serif-SemiBold.ttf" }
    readonly property FontLoader markSuffix: FontLoader { source: "fonts/mapl-Sans-Medium.ttf" }
    readonly property string sans: ui.name
    readonly property string serif: editorial.name
    readonly property var noteAxes: ({ "wght": 460, "opsz": 44, "SOFT": 25 })
    readonly property bool light: Preferences.light
    readonly property string version: "1.0.0-beta.3"
    readonly property color darkSurface: "#211d1e"
    readonly property color surface: light ? "#fffaf4" : darkSurface
    readonly property color rule: light ? "#252b1814" : "#1cffffff"
    readonly property color selected: light ? "#f3d6c8" : "#5b3a34"
    readonly property color accentText: light ? "#762e1e" : "#ffd0bd"
    readonly property color ink: light ? "#30201c" : "#f5eae0"
    readonly property color muted: light ? "#644f48" : "#cfbdb2"
    readonly property color accent: light ? "#973f29" : "#e49b82"
    readonly property color focus: light ? "#8b341f" : "#ffd49b"
    readonly property color raised: light ? "#f0e5db" : "#392e2d"
    readonly property color hover: light ? "#eadace" : "#493a37"
    readonly property color field: light ? "#f5ece4" : "#302829"
    readonly property color paper: light ? "#fffaf4" : "#221e1f"
    readonly property color canvas: light ? "#f6efe7" : "#191617"
    readonly property color panel: light ? "#fff8f1" : "#272122"
    readonly property color amber: light ? "#775019" : "#dfb87d"
    readonly property color sage: light ? "#475f37" : "#b2c3a1"
    readonly property var tints: light ? ["#883c28","#74501b","#35532c","#305065","#5d3860","#5e4339"] : ["#f2a589", "#ecc388", "#bfd3ac", "#b5cedd", "#dfc6e6", "#f2e2d6"]
    readonly property var backgrounds: light ? ["#f5d6c7","#f2e3c8","#e1ebd8","#dce9f1","#eedff1","#f0e1d9"] : ["#50342f", "#483929", "#343e33", "#303b44", "#423644", "#433b39"]
    readonly property int panelRadius: 21
    readonly property int quick: Preferences.reducedMotion ? 0 : 150
    readonly property int motion: Preferences.reducedMotion ? 0 : 240
    function icon(name) { return Qt.resolvedUrl("icons/" + name + ".svg") }
}
