import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts
import "MapleUI"

Surface {
    id: app
    required property MapleTheme theme
    required property string layoutName
    required property size displaySize
    required property bool hasShortcutKeys
    property bool about: false
    readonly property bool compact: height < 365
    signal dismiss()
    signal editKeys()
    floating: layoutName !== "Mobile"
    function back() {
        if (about) about = false
        else dismiss()
    }

    component Setting: AbstractButton {
        id: control
        required property string symbol
        required property int tone
        Layout.fillWidth: true
        implicitHeight: app.compact ? 49 : 62
        padding: 10
        hoverEnabled: true
        Accessible.name: text
        Accessible.role: checkable ? Accessible.CheckBox : Accessible.Button
        Accessible.checked: checked
        background: Rectangle {
            radius: 14
            color: control.hovered || control.down ? app.theme.line : "#302829"
            border.color: control.visualFocus ? app.theme.focus : "transparent"
        }
        contentItem: RowLayout {
            spacing: 10
            Tile { size: app.compact ? 30 : 36; symbol: control.symbol; tone: control.tone }
            MapleText {
                Layout.fillWidth: true
                text: control.text
                elide: Text.ElideRight
                emphasis: 550
                font.pixelSize: app.width < 350 ? 14 : 16
            }
            Glyph {
                visible: !control.checkable
                symbol: "chevron-right"
                tint: app.theme.muted
            }
            Rectangle {
                visible: control.checkable
                implicitWidth: 40
                implicitHeight: 24
                radius: 12
                color: control.checked ? app.theme.maple : "#635859"
                Rectangle {
                    width: 18; height: 18; radius: 9
                    y: 3; x: control.checked ? 19 : 3
                    color: control.checked ? app.theme.canvas : app.theme.ink
                }
            }
        }
    }

    ColumnLayout {
        anchors.fill: parent
        anchors.margins: app.compact ? 12 : 22
        anchors.topMargin: app.compact ? 5 : 16
        spacing: app.compact ? 6 : 14
        RowLayout {
            Layout.fillWidth: true
            Tool {
                visible: app.about || !app.floating
                objectName: "settingsBack"
                symbol: "arrow-left"
                hint: app.about ? "Back to Settings" : "Back to Apps"
                onClicked: app.back()
            }
            MapleText {
                text: app.about ? "About" : "Settings"
                Layout.fillWidth: true
                font.pixelSize: app.compact ? 22 : 26
                font.letterSpacing: -0.6
                emphasis: 650
            }
            Tool {
                objectName: "closeSettings"
                visible: app.floating
                symbol: "x"
                hint: "Close Settings"
                onClicked: app.dismiss()
            }
        }
        Flickable {
            id: list
            visible: !app.about
            Layout.fillHeight: true
            Layout.fillWidth: true
            clip: true
            contentHeight: options.implicitHeight
            boundsBehavior: Flickable.StopAtBounds
            ScrollBar.vertical: ScrollBar {}
            ColumnLayout {
                id: options
                width: list.width
                spacing: app.compact ? 6 : 10
                Setting {
                    text: "Show Hub previews"
                    symbol: "eye"; tone: 3
                    objectName: "showPreviews"
                    checkable: true
                    checked: Preferences.previews
                    onToggled: Preferences.previews = checked
                }
                Setting {
                    text: "Unread badges"
                    symbol: "inbox"; tone: 0
                    objectName: "showBadges"
                    checkable: true
                    checked: Preferences.badges
                    onToggled: Preferences.badges = checked
                }
                Setting {
                    visible: app.hasShortcutKeys
                    text: "Keyboard shortcuts"
                    symbol: "keyboard"; tone: 2
                    objectName: "settingsKeys"
                    onClicked: app.editKeys()
                }
                Setting {
                    text: "About maplOS"
                    symbol: "settings"; tone: 1
                    objectName: "settingsAbout"
                    onClicked: app.about = true
                }
            }
        }
        Item {
            visible: app.about
            Layout.fillHeight: true
            Layout.fillWidth: true
            Column {
                anchors.centerIn: parent
                spacing: app.compact ? 3 : 8
                Image {
                    anchors.horizontalCenter: parent.horizontalCenter
                    source: "maple.svg"
                    sourceSize: Qt.size(app.compact ? 52 : 76, app.compact ? 52 : 76)
                }
                Wordmark {
                    objectName: "aboutWordmark"
                    anchors.horizontalCenter: parent.horizontalCenter
                    pixelSize: app.compact ? 44 : 60
                }
                MapleText {
                    anchors.horizontalCenter: parent.horizontalCenter
                    text: "Version 0.5-dev"
                    font.pixelSize: 15
                    color: app.theme.muted
                }
            }
        }
        Rectangle { visible: app.about; Layout.fillWidth: true; height: 1; color: Style.rule }
        RowLayout {
            visible: app.about
            Layout.fillWidth: true
            MapleText { text: app.layoutName; emphasis: 550 }
            Item { Layout.fillWidth: true }
            MapleText {
                text: Math.round(app.displaySize.width * Screen.devicePixelRatio) + " × "
                      + Math.round(app.displaySize.height * Screen.devicePixelRatio) + " px"
                color: app.theme.muted
                font.pixelSize: 14
            }
        }
    }
}
