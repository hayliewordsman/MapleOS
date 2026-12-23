import QtQuick
import QtQuick.Window
import "../../shell"
import "../../shell/MapleUI"

Window {
    id: frame
    property int rounding: Style.panelRadius
    property bool expanded
    property string document
    width: 784
    height: 59
    visible: true
    color: "transparent"
    Rectangle {
        width: parent.width
        height: parent.height + frame.rounding
        color: "#221e1f"
        radius: frame.expanded ? 0 : frame.rounding
        border.color: Style.rule
        MapleBar {
            width: parent.width
            height: 58
            label: "7-Zip"
            glyph: "archive"
            detail: frame.width > 410 ? frame.document : ""
            expanded: frame.expanded
        }
        Rectangle { y: 58; height: 1; width: parent.width; color: Style.rule }
    }
}
