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
    required property var status
    required property bool live
    property string section: ""
    readonly property bool about: section === "About maplOS"
    readonly property bool compact: height < 365
    readonly property bool split: width >= 620
    readonly property var categories: [
        ["Appearance", "sun", 0], ["Connections", "wifi", 3],
        ["Sound & display", "volume-2", 2], ["Hub", "inbox", 1],
        ...(hasShortcutKeys ? [["Keyboard shortcuts", "keyboard", 4]] : []),
        ["About maplOS", "settings", 5]
    ]
    readonly property string page: section || (split ? "Appearance" : "")
    signal control(string key, int value)
    signal dismiss()
    signal editKeys()
    floating: layoutName !== "Mobile"
    function back() {
        if (section && !split) section = ""
        else dismiss()
    }

    component Setting: AbstractButton {
        id: option
        required property string symbol
        required property int tone
        property bool side: false
        property bool active: false
        Layout.fillWidth: true
        implicitHeight: app.compact ? 40 : side ? 48 : 58
        padding: app.compact ? 6 : 10
        hoverEnabled: true
        opacity: enabled ? 1 : .6
        Accessible.name: text
        Accessible.role: checkable ? Accessible.CheckBox : Accessible.Button
        Accessible.checked: checked
        background: Rectangle {
            radius: 12
            color: option.active ? Style.selected : option.hovered || option.down ? Style.hover : option.side ? "transparent" : Style.field
            border.color: option.visualFocus ? Style.focus : "transparent"
        }
        contentItem: RowLayout {
            spacing: 10
            Tile { size: app.compact || option.side ? 28 : 34; symbol: option.symbol; tone: option.tone }
            MapleText {
                Layout.fillWidth: true
                text: option.text
                color: option.active ? Style.accentText : Style.ink
                elide: Text.ElideRight
                emphasis: 550
                font.pixelSize: app.width < 350 || option.side ? 14 : 16
            }
            Glyph { visible: !option.checkable && !option.side; symbol: "chevron-right"; tint: Style.muted }
            Rectangle {
                visible: option.checkable
                implicitWidth: 40; implicitHeight: 24; radius: 12
                color: option.checked ? Style.accent : "#847673"
                Rectangle {
                    width: 18; height: 18; radius: 9
                    y: 3; x: option.checked ? 19 : 3
                    color: option.checked ? Style.canvas : "#fff4ee"
                }
            }
        }
    }
    component Level: ColumnLayout {
        id: level
        required property string label
        required property string key
        Layout.fillWidth: true
        RowLayout {
            MapleText { Layout.fillWidth: true; text: level.label; emphasis: 550 }
            MapleText { color: Style.muted; text: bar.enabled ? Math.round(bar.value) + "%" : "Unavailable" }
        }
        Slider {
            id: bar
            objectName: level.key
            enabled: app.status[level.key] !== undefined
            Accessible.name: level.label
            Layout.fillWidth: true
            from: level.key === "brightness" ? 5 : 0
            to: 100
            value: app.status[level.key] ?? from
            palette.highlight: Style.accent
            onPressedChanged: if (!pressed && enabled) app.control(level.key, Math.round(value))
            onMoved: if (!pressed) app.control(level.key, Math.round(value))
        }
    }
    RowLayout {
        anchors.fill: parent
        spacing: 0
        ColumnLayout {
            visible: app.split || !app.page
            Layout.fillHeight: true
            Layout.fillWidth: !app.split
            Layout.preferredWidth: app.split ? 215 : -1
            Layout.margins: app.compact ? 8 : 16
            spacing: app.compact ? 4 : 13
            RowLayout {
                Layout.fillWidth: true
                Tool {
                    visible: !app.split
                    symbol: "arrow-left"; hint: "Back to Apps"
                    onClicked: app.dismiss()
                }
                MapleText { text: "Settings"; leftPadding: app.split ? 8 : 0; font.pixelSize: 25; emphasis: 650 }
            }
            Flickable {
                id: nav
                Layout.fillHeight: true
                Layout.fillWidth: true
                contentHeight: links.implicitHeight
                clip: true
                boundsBehavior: Flickable.StopAtBounds
                ScrollBar.vertical: ScrollBar {}
                ColumnLayout {
                    id: links
                    width: nav.width
                    spacing: app.compact ? 3 : 6
                    Repeater {
                        model: app.categories
                        Setting {
                            required property var modelData
                            text: modelData[0]; symbol: modelData[1]; tone: modelData[2]
                            objectName: text === "Keyboard shortcuts" ? "settingsKeys" : text === "About maplOS" ? "settingsAbout" : "settings" + text
                            side: app.split
                            active: app.split && text === app.page
                            onClicked: if (text === "Keyboard shortcuts") app.editKeys(); else app.section = text
                        }
                    }
                }
            }
            Wordmark { visible: app.split; Layout.leftMargin: 8; pixelSize: 21; ink: Style.muted }
        }
        Rectangle { visible: app.split; Layout.fillHeight: true; color: Style.rule; width: 1 }
        ColumnLayout {
            visible: !!app.page
            Layout.fillWidth: true
            Layout.fillHeight: true
            Layout.margins: app.compact ? 10 : 22
            spacing: app.compact ? 6 : 16
            RowLayout {
                Layout.fillWidth: true
                Tool {
                    visible: !app.split
                    objectName: "settingsBack"
                    symbol: "arrow-left"; hint: "Back to Settings"
                    onClicked: app.back()
                }
                MapleText {
                    text: app.about ? "About" : app.page
                    Layout.fillWidth: true
                    font.pixelSize: app.compact ? 22 : 25
                    emphasis: 650
                }
                Tool {
                    objectName: "closeSettings"
                    visible: app.floating
                    symbol: "x"; hint: "Close Settings"
                    onClicked: app.dismiss()
                }
            }
            ColumnLayout {
                visible: app.page === "Appearance"
                Layout.fillWidth: true
                spacing: 14
                MapleText { text: "Colour scheme"; color: Style.muted; font.pixelSize: 15 }
                RowLayout {
                    spacing: 12
                    Repeater {
                        model: ["dark mapl", "light mapl"]
                        AbstractButton {
                            id: mode
                            padding: 10
                            required property string modelData
                            required property int index
                            readonly property bool chosen: Style.light === (index === 1)
                            objectName: index ? "lightMode" : "darkMode"
                            Accessible.name: modelData
                            Accessible.selected: chosen
                            Layout.fillWidth: true
                            Layout.preferredWidth: 1
                            Layout.preferredHeight: app.compact ? 114 : 152
                            onClicked: Preferences.light = index === 1
                            background: Rectangle {
                                radius: 15
                                color: Style.field
                                border.color: mode.visualFocus ? Style.focus : mode.chosen ? Style.accent : Style.rule
                                border.width: 2
                            }
                            contentItem: ColumnLayout {
                                spacing: 6
                                Image {
                                    clip: true
                                    source: "MapleUI/NorthShore.jpg"
                                    sourceSize.width: 440
                                    fillMode: Image.PreserveAspectCrop
                                    Layout.fillWidth: true
                                    Layout.fillHeight: true
                                    Layout.minimumHeight: 0
                                    Layout.minimumWidth: 0
                                    Rectangle {
                                        anchors.centerIn: parent
                                        width: parent.width * .68; height: parent.height * .68; radius: 6
                                        color: mode.index ? "#fff6eb" : "#241f20"
                                        Column {
                                            anchors.centerIn: parent; width: parent.width * .73; spacing: 5
                                            Repeater {
                                                model: [.54, 1, .78]
                                                Rectangle {
                                                    required property real modelData
                                                    width: parent.width * modelData; height: 3; radius: 2
                                                    color: mode.index ? "#936151" : "#e7beab"
                                                }
                                            }
                                        }
                                    }
                                }
                                RowLayout {
                                    MapleText { text: mode.modelData; font.pixelSize: 14; Layout.fillWidth: true }
                                    Glyph { symbol: mode.chosen ? "circle-check" : "circle"; tint: mode.chosen ? Style.accent : Style.muted; size: 17 }
                                }
                            }
                        }
                    }
                }
            }
            ColumnLayout {
                visible: app.page === "Hub"
                Layout.fillWidth: true
                Setting {
                    text: "Show Hub previews"; symbol: "eye"; tone: 3
                    objectName: "showPreviews"
                    checkable: true; checked: Preferences.previews
                    onToggled: Preferences.previews = checked
                }
                Setting {
                    text: "Unread badges"; symbol: "inbox"; tone: 0
                    objectName: "showBadges"
                    checkable: true; checked: Preferences.badges
                    onToggled: Preferences.badges = checked
                }
            }
            ColumnLayout {
                visible: app.page === "Connections"
                Layout.fillWidth: true
                Repeater {
                    model: ["wifi", "bluetooth"]
                    Setting {
                        required property string modelData
                        objectName: "radio-" + modelData
                        text: (modelData === "wifi" ? "Wi-Fi" : "Bluetooth") + (enabled ? "" : " unavailable")
                        symbol: modelData; tone: 3
                        enabled: app.status[modelData] !== undefined
                        checkable: true
                        checked: !!app.status[modelData]
                        onToggled: app.control(modelData, checked ? 1 : 0)
                    }
                }
            }
            ColumnLayout {
                visible: app.page === "Sound & display"
                Layout.fillWidth: true
                Level { label: "Output volume"; key: "volume" }
                Level { label: "Brightness"; key: "brightness" }
            }
            MapleText {
                visible: ["Sound & display","Connections"].includes(app.page)
                color: Style.muted
                font.pixelSize: 13
                text: !app.live ? "Preview controls only" : app.status.error || (app.status.battery !== undefined ? "Battery  " + app.status.battery + "%" : "")
            }
            Item {
                Layout.fillHeight: true
                Layout.fillWidth: true
                Column {
                    visible: app.about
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
                        objectName: "aboutVersion"
                        text: "Version " + Style.version
                        font.pixelSize: 15; color: Style.muted
                    }
                    Wordmark {
                        objectName: "companyWordmark"
                        anchors.horizontalCenter: parent.horizontalCenter
                        product: "technologies"
                        ink: Style.muted
                        pixelSize: app.compact ? 16 : 20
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
                    color: Style.muted
                    font.pixelSize: 14
                }
            }
        }
    }
}
