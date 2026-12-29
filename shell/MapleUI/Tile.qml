import QtQuick
import "."

Rectangle {
    id: tile
    required property string symbol
    property string appKey: ""
    readonly property string artwork: {
        if (appKey === "email" || appKey === "thunderbird")
            return "file:///usr/share/icons/hicolor/128x128/apps/thunderbird.png"
        if (appKey === "office" || appKey === "libreoffice-startcenter")
            return "office/office.svg"
        if (/^libreoffice-(writer|calc|impress|draw|base|math)$/.test(appKey))
            return "office/" + appKey.substring(12) + ".svg"
        return ""
    }
    property int tone: 0
    property bool raised: false
    property int size: 42
    implicitWidth: size
    implicitHeight: size
    radius: size * 0.32
    color: art.status === Image.Ready ? "transparent" : Style.backgrounds[tone]
    Rectangle {
        visible: tile.raised && art.status !== Image.Ready
        anchors.fill: parent
        radius: parent.radius
        border.color: Style.rule
        gradient: Gradient {
            GradientStop { position: 0; color: "#34fff1dd" }
            GradientStop { position: 1; color: "#06fff1dd" }
        }
    }
    Image {
        id: art
        anchors.fill: parent
        fillMode: Image.PreserveAspectFit
        source: tile.artwork
        sourceSize: Qt.size(128,128)
    }
    Glyph {
        visible: art.status !== Image.Ready
        anchors.centerIn: parent
        symbol: tile.symbol
        size: Math.round(tile.size * .51)
        tint: Style.tints[tile.tone]
    }
}
