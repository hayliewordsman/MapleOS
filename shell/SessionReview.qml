import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts
import "MapleUI"

// Isolated appearance study. Never use this entry point for authentication.
Preview {
    id: session
    title: "maplOS • Session preview"
    property string scene: "boot"
    property real progress: 0
    NumberAnimation on progress {
        id: startup
        duration: 3500
        from: 0; to: 1
        easing.type: Easing.InOutCubic
        onFinished: if (session.scene === "boot") session.scene = "login"
    }
    function advance() {
        if (scene === "boot") scene = "login"
        else if (scene === "lock") scene = "login"
        else scene = "desktop"
    }
    Shortcut { sequence: "Ctrl+Alt+L"; onActivated: session.scene = "lock" }
    Shortcut { sequence: "Ctrl+Alt+B"; onActivated: { session.scene = "boot"; startup.restart() } }
    Popup {
        id: cover
        parent: Overlay.overlay
        visible: session.scene !== "desktop"
        width: parent.width; height: parent.height
        modal: true; focus: true; padding: 0
        closePolicy: Popup.NoAutoClose
        background: Rectangle {
            color: session.scene === "boot" ? Style.darkSurface : "#191617"
            Image {
                visible: session.scene !== "boot"
                anchors.fill: parent
                source: "MapleUI/NorthShore.jpg"
                fillMode: Image.PreserveAspectCrop
                horizontalAlignment: session.mobile ? Image.AlignRight : Image.AlignHCenter
                opacity: session.scene === "login" ? .43 : .83
                Rectangle {
                    anchors.fill: parent
                    gradient: Gradient {
                        GradientStop { position: 0; color: "#7d180e16" }
                        GradientStop { position: .43; color: "#01180e16" }
                        GradientStop { position: 1; color: "#69180e16" }
                    }
                }
            }
        }
        contentItem: Item {
            Keys.onReturnPressed: session.advance()
            Keys.onSpacePressed: session.advance()
            focus: true
            Column {
                anchors.centerIn: parent
                visible: session.scene === "boot"
                spacing: session.compact ? 12 : 21
                Image {
                    anchors.horizontalCenter: parent.horizontalCenter
                    source: "maple.svg"
                    sourceSize: Qt.size(session.mobile ? 72 : 104,session.mobile ? 72 : 104)
                    opacity: Math.min(1, session.progress * 7 + .25)
                }
                Wordmark { anchors.horizontalCenter: parent.horizontalCenter; pixelSize: session.mobile ? 50 : 76; ink: "#fff2e4" }
                Rectangle {
                    anchors.horizontalCenter: parent.horizontalCenter
                    height: 4; width: 140; radius: 2; color: "#553a34"
                    Rectangle { height: 4; radius: 2; width: parent.width * session.progress; color: "#e49b82" }
                }
            }
            Column {
                visible: session.scene === "lock"
                y: parent.height * .105
                anchors.horizontalCenter: parent.horizontalCenter
                Glyph { anchors.horizontalCenter: parent.horizontalCenter; symbol: "lock"; tint: "#fff2e4"; size: 24 }
                MapleText {
                    anchors.horizontalCenter: parent.horizontalCenter
                    text: Qt.formatTime(session.now,"h:mm")
                    font.family: Style.serif
                    font.variableAxes: ({"wght": 430, "opsz": 100})
                    font.pixelSize: session.mobile ? 77 : 121
                    font.letterSpacing: -3
                    color: "#fff2e4"
                }
                MapleText {
                    anchors.horizontalCenter: parent.horizontalCenter
                    text: Qt.formatDate(session.now, "dddd, MMMM d")
                    font.pixelSize: session.mobile ? 18 : 23
                    color: "#fff2e4"
                }
            }
            Column {
                visible: session.scene === "login"
                anchors.centerIn: parent
                spacing: 14
                Rectangle {
                    anchors.horizontalCenter: parent.horizontalCenter
                    width: session.mobile ? 68 : 92; height: width; radius: width / 2
                    color: "#f4cab4"
                    MapleText {
                        anchors.centerIn: parent
                        text: "A"; font.family: Style.serif; font.pixelSize: parent.height * .56
                        color: "#733e34"
                    }
                }
                MapleText {
                    anchors.horizontalCenter: parent.horizontalCenter
                    text: "Alex"; font.pixelSize: 30; emphasis: 600; color: "#fff2e4"
                }
                Button {
                    objectName: "enterPreview"
                    text: "Enter preview"
                    font.family: Style.sans
                    font.pixelSize: 16
                    font.weight: Font.DemiBold
                    palette.buttonText: "#2c1816"
                    width: 202; height: 46
                    background: Rectangle { radius: 23; color: parent.hovered ? "#ffd0bd" : "#e9aa92" }
                    onClicked: session.advance()
                }
            }
            MouseArea {
                anchors.fill: parent
                enabled: session.scene === "lock"
                onClicked: session.advance()
                property real origin
                onPressed: mouse => origin = mouse.y
                onPositionChanged: mouse => { if (pressed && origin - mouse.y > 48) session.advance() }
            }
            MapleText {
                anchors.horizontalCenter: parent.horizontalCenter
                anchors.bottom: parent.bottom
                anchors.bottomMargin: session.compact ? 24 : 48
                visible: session.scene !== "boot"
                text: session.scene === "lock" ? "Swipe up or click to continue" : "Preview session  ·  No authentication"
                font.pixelSize: 14; color: "#ffecdc"
            }
        }
    }
}
