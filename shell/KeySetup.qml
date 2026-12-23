import QtQuick
import QtQuick.Layouts
import QtQuick.Controls.Basic
import QtCore
import "MapleUI"

Popup {
    id: setup
    required property MapleTheme theme
    signal action(string name)
    readonly property Settings preferences: Settings {
        location: StandardPaths.writableLocation(StandardPaths.GenericConfigLocation)
                  + "/MapleOS/shortcuts.ini"
        category: "MapleKeys"
    }
    readonly property var actions: [
        ["off", "Off", "minus"], ["hub", "Hub", "inbox"],
        ["overview", "Overview", "panels-top-left"], ["apps", "Apps", "layout-grid"],
        ["notes", "Notes", "notebook-pen"], ["controls", "Control Center", "settings-2"],
        ["texts", "Messages", "message-circle"], ["email", "Mail", "mail"],
        ["calendar", "Calendar", "calendar-days"], ["calls", "Calls", "phone"]
    ]
    property bool configured: false
    property string choosing: ""
    property string triangle: "off"
    property string square: "off"

    function lookup(name) {
        return actions.find(item => item[0] === name) || actions[0]
    }
    function start() {
        configured = String(preferences.value("complete", false)) === "true"
        if (!configured) edit()
    }
    function edit() {
        triangle = lookup(preferences.value("triangle", "off"))[0]
        square = lookup(preferences.value("square", "off"))[0]
        choosing = ""
        open()
    }
    function save() {
        preferences.setValue("triangle", triangle)
        preferences.setValue("square", square)
        preferences.setValue("complete", true)
        preferences.sync()
        configured = true
        close()
    }
    function trigger(key) {
        if (visible || !configured || (key !== "triangle" && key !== "square")) return
        const name = lookup(preferences.value(key, "off"))[0]
        if (name !== "off") action(name)
    }
    function back() {
        if (choosing) choosing = ""
        else if (configured) close()
    }

    modal: true
    focus: true
    closePolicy: Popup.NoAutoClose
    width: Math.min(440, parent.width)
    height: Math.min(460, parent.height)
    anchors.centerIn: parent
    padding: width < 340 ? 12 : 18
    topPadding: height < 355 ? 8 : 18
    bottomPadding: topPadding
    background: Rectangle { color: Style.surface; radius: setup.width < setup.parent.width ? 20 : 0 }
    Shortcut { sequence: "Escape"; enabled: setup.visible; onActivated: setup.back() }

    BackEdge {
        parent: setup.background
        enabled: setup.configured || !!setup.choosing
        onBack: setup.back()
    }
    contentItem: ColumnLayout {
        spacing: setup.height < 355 ? 6 : 10
        RowLayout {
            Layout.fillWidth: true
            Tool {
                visible: !!setup.choosing
                symbol: "arrow-left"; hint: "Back"
                objectName: "backToKeys"
                onClicked: setup.back()
            }
            MapleText {
                Layout.fillWidth: true
                text: !setup.choosing ? "Keyboard shortcuts"
                      : setup.choosing === "triangle" ? "Triangle key" : "Square key"
                font.pixelSize: setup.width < 345 ? 22 : 25
                font.letterSpacing: -.7
                emphasis: 650
            }
            Glyph { visible: !setup.choosing; symbol: "keyboard"; size: 24; tint: setup.theme.maple }
        }
        MapleText {
            visible: !setup.choosing
            Layout.fillWidth: true
            text: "Choose what each key opens."
            color: setup.theme.muted
            font.pixelSize: 15
        }
        Repeater {
            model: ["triangle", "square"]
            Button {
                id: keyButton
                required property string modelData
                readonly property bool leftKey: modelData === "triangle"
                readonly property var choice: setup.lookup(leftKey ? setup.triangle : setup.square)
                objectName: "assign-" + modelData
                visible: !setup.choosing
                Layout.fillWidth: true
                Layout.preferredHeight: 52
                Accessible.name: (leftKey ? "Triangle, " : "Square, ") + choice[1]
                onClicked: {
                    setup.choosing = modelData
                    options.currentIndex = setup.actions.indexOf(choice)
                    options.forceActiveFocus()
                    options.positionViewAtIndex(options.currentIndex, ListView.Contain)
                }
                background: Rectangle {
                    color: keyButton.hovered || keyButton.down ? setup.theme.line : setup.theme.raised
                    radius: 13
                    border.color: keyButton.visualFocus ? setup.theme.focus : Style.rule
                }
                padding: 12
                contentItem: RowLayout {
                    spacing: 9
                    Glyph {
                        symbol: keyButton.modelData
                        rotation: keyButton.leftKey ? -90 : 0
                        size: 19
                        tint: setup.theme.maple
                    }
                    MapleText { text: keyButton.leftKey ? "Triangle" : "Square"; emphasis: 600 }
                    MapleText {
                        Layout.fillWidth: true
                        text: keyButton.choice[1]
                        color: setup.theme.muted
                        font.pixelSize: 14
                        horizontalAlignment: Text.AlignRight
                        elide: Text.ElideRight
                    }
                    Glyph { symbol: "chevron-right"; size: 16; tint: setup.theme.muted }
                }
            }
        }
        RowLayout {
            visible: !setup.choosing
            Layout.fillWidth: true
            spacing: 10
            Glyph { symbol: "fingerprint"; size: 24; tint: setup.theme.muted }
            MapleText {
                Layout.fillWidth: true
                text: "The centre sensor only scans fingerprints."
                font.pixelSize: 14
                color: setup.theme.muted
                wrapMode: Text.Wrap
            }
        }
        Item { visible: !setup.choosing; Layout.fillHeight: true }
        RowLayout {
            visible: !setup.choosing
            Layout.fillWidth: true
            Tool {
                visible: setup.configured
                text: "Cancel"
                objectName: "cancelKeys"
                onClicked: setup.close()
            }
            Button {
                id: saveButton
                objectName: "saveKeys"
                Layout.fillWidth: true
                Layout.preferredHeight: 44
                text: setup.configured ? "Save" : "Continue"
                Accessible.name: text
                onClicked: setup.save()
                background: Rectangle {
                    color: saveButton.down || saveButton.hovered ? Style.accentText : setup.theme.maple
                    border.color: saveButton.visualFocus ? setup.theme.ink : "transparent"
                    border.width: 2; radius: 13
                }
                contentItem: MapleText {
                    text: saveButton.text
                    color: setup.theme.canvas
                    emphasis: 700
                    horizontalAlignment: Text.AlignHCenter
                    verticalAlignment: Text.AlignVCenter
                }
            }
        }
        ListView {
            id: options
            objectName: "shortcutOptions"
            visible: !!setup.choosing
            Layout.fillWidth: true
            Layout.fillHeight: true
            clip: true
            model: setup.actions
            boundsBehavior: Flickable.StopAtBounds
            ScrollBar.vertical: ScrollBar {}
            Keys.onReturnPressed: currentItem.clicked()
            Keys.onEnterPressed: currentItem.clicked()
            delegate: ItemDelegate {
                id: option
                required property var modelData
                readonly property bool chosen: modelData[0] === (setup.choosing === "triangle" ? setup.triangle : setup.square)
                objectName: "pick-" + modelData[0]
                width: options.width
                height: 48
                Accessible.name: modelData[1]
                Accessible.selected: chosen
                onClicked: {
                    if (setup.choosing === "triangle") setup.triangle = modelData[0]
                    else if (setup.choosing === "square") setup.square = modelData[0]
                    setup.choosing = ""
                    saveButton.forceActiveFocus()
                }
                contentItem: RowLayout {
                    spacing: 13
                    Glyph { symbol: option.modelData[2]; tint: setup.theme.maple }
                    MapleText { Layout.fillWidth: true; text: option.modelData[1] }
                    Glyph { visible: option.chosen; symbol: "check"; tint: setup.theme.maple }
                }
                background: Rectangle {
                    radius: 11
                    color: option.chosen ? Style.selected : option.hovered ? setup.theme.raised : "transparent"
                    border.color: option.ListView.isCurrentItem && options.visualFocus ? setup.theme.focus : "transparent"
                }
            }
        }
    }
}
