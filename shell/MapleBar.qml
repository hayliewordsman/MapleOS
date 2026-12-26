import QtQuick
import QtQuick.Layouts
import "MapleUI"

Item {
    id: bar
    required property string label
    required property string glyph
    property string detail: ""
    property bool expanded: false
    property bool mobile: false
    property bool touch: false
    property bool compact: false
    property color accent: Style.accent
    signal minimize
    signal resizeWindow
    signal closeWindow
    signal startMove
    signal moveWindow(real dx, real dy)
    implicitHeight: compact ? 38 : 58
    RowLayout {
        anchors.fill: parent
        anchors.leftMargin: 20
        anchors.rightMargin: 9
        spacing: 8
        Glyph {
            symbol: bar.glyph
            tint: bar.accent
            size: 19
        }
        MapleText {
            text: bar.label
            emphasis: 600
        }
        MapleText {
            visible: bar.detail.length > 0
            text: " /   " + bar.detail
            color: Style.muted
            font.pixelSize: 15
            elide: Text.ElideRight
            Layout.maximumWidth: Math.max(0, bar.width - (bar.mobile ? 178 : 305))
        }
        Item {
            Layout.fillWidth: true
        }
        Tool {
            implicitWidth: bar.touch ? 48 : 36; implicitHeight: implicitWidth
            visible: !bar.mobile
            symbol: "minus"
            size: 17
            hint: "Minimize"
            onClicked: bar.minimize()
        }
        Tool {
            implicitWidth: bar.touch ? 48 : 36; implicitHeight: implicitWidth
            visible: !bar.mobile
            symbol: bar.expanded ? "copy" : "square"
            size: 14
            hint: "Toggle size"
            onClicked: bar.resizeWindow()
        }
        Tool {
            implicitWidth: bar.touch ? 48 : 36; implicitHeight: implicitWidth
            symbol: bar.mobile ? "arrow-left" : "x"
            size: 18
            hint: "Close"
            onClicked: bar.closeWindow()
        }
    }
    MouseArea {
        anchors.fill: parent
        anchors.rightMargin: bar.touch ? 174 : 141
        enabled: !bar.mobile
        property point start
        onPressed: mouse => {
            start = mapToItem(null, mouse.x, mouse.y);
            bar.startMove();
        }
        onPositionChanged: mouse => {
            const p = mapToItem(null, mouse.x, mouse.y);
            if (pressed)
                bar.moveWindow(p.x - start.x, p.y - start.y);
            start = p;
        }
        onDoubleClicked: bar.resizeWindow()
    }
}
