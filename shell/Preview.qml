import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts

ApplicationWindow {
    id: root
    width: 1000
    height: 650
    minimumWidth: 320
    minimumHeight: 440
    visible: true
    title: "MapleOS  •  Hub preview"
    color: theme.canvas
    MapleTheme { id: theme; objectName: "theme" }

    readonly property bool wide: width >= 800
    property bool pinned: false
    property bool opened: false
    property bool peeking: false
    readonly property bool alongside: wide && pinned && opened
    readonly property bool showing: opened || peeking
    property int unread: 3

    function openHub() {
        peeking = false
        opened = true
        closeButton.forceActiveFocus()
    }
    function dismiss() {
        opened = peeking = pinned = false
        note.forceActiveFocus()
    }
    Shortcut {
        sequence: "Ctrl+Shift+H"
        onActivated: root.opened ? root.dismiss() : root.openHub()
    }
    Shortcut { sequence: "Escape"; enabled: root.showing; onActivated: root.dismiss() }

    component ActionButton: Button {
        id: action
        property bool accent: false
        implicitWidth: label.implicitWidth + 30
        implicitHeight: 44
        hoverEnabled: true
        contentItem: Text {
            id: label
            text: action.text
            color: action.accent ? theme.canvas : theme.ink
            horizontalAlignment: Text.AlignHCenter
            verticalAlignment: Text.AlignVCenter
            font.pixelSize: 14
            font.weight: Font.DemiBold
        }
        background: Rectangle {
            radius: 12
            color: action.accent ? (action.hovered ? theme.focus : theme.maple)
                                : (action.hovered || action.down ? theme.line : theme.raised)
            border.width: action.visualFocus ? 2 : 0
            border.color: action.accent ? theme.canvas : theme.focus
        }
    }

    header: Rectangle {
        height: 68
        color: theme.panel
        RowLayout {
            anchors.fill: parent
            anchors.leftMargin: 16
            anchors.rightMargin: 16
            spacing: 10
            Image { source: "maple.svg"; sourceSize: Qt.size(29, 29) }
            Text { text: "MapleOS"; color: theme.ink; font.pixelSize: 18; font.bold: true }
            Item { Layout.fillWidth: true }
            ActionButton {
                objectName: "peek"
                visible: !root.opened
                text: "Peek"
                onClicked: root.peeking = !root.peeking
            }
            ActionButton {
                objectName: "hub"
                text: root.opened ? "Hide Hub" : "Hub  ·  " + root.unread
                accent: !root.opened
                onClicked: root.opened ? root.dismiss() : root.openHub()
            }
        }
    }

    Item {
        anchors.fill: parent
        anchors.leftMargin: root.alongside ? panel.width : 0
        enabled: !root.showing || root.alongside
        ColumnLayout {
            anchors.fill: parent
            anchors.margins: root.wide ? 48 : 24
            spacing: 18
            Text { text: "NOTES   /   LOCAL DRAFT"; color: theme.maple; font.letterSpacing: 2; font.pixelSize: 12 }
            Text { text: "Field notes"; color: theme.ink; font.pixelSize: 34; font.weight: Font.DemiBold }
            Rectangle { Layout.fillWidth: true; height: 1; color: theme.line }
            ScrollView {
                Layout.fillWidth: true
                Layout.fillHeight: true
                TextArea {
                    id: note
                    objectName: "note"
                    focus: true
                    padding: 0
                    wrapMode: TextEdit.Wrap
                    color: theme.ink
                    selectionColor: theme.maple
                    selectedTextColor: theme.canvas
                    font.pixelSize: 18
                    background: null
                    text: "The first maples are turning along the north trail.\n\nBring the camera and a spare battery on Saturday."
                }
            }
            Text {
                Layout.fillWidth: true
                text: root.wide ? "Ctrl + Shift + H    Open Hub      /      Esc    Dismiss"
                                : "Swipe up from the bar, then right for Hub"
                color: theme.muted
                font.pixelSize: 13
                wrapMode: Text.Wrap
            }
        }
    }
    Rectangle {
        visible: root.showing && !root.alongside
        anchors.fill: parent
        color: "#88000000"
        MouseArea { anchors.fill: parent; onClicked: root.dismiss() }
    }
    Rectangle {
        id: panel
        visible: root.showing
        width: Math.min(root.width, 390)
        height: parent.height
        color: theme.panel
        ColumnLayout {
            anchors.fill: parent
            anchors.margins: 16
            spacing: 12
            RowLayout {
                Layout.fillWidth: true
                Text { text: root.peeking ? "Peek" : "Hub"; font.pixelSize: 28; font.bold: true; color: theme.ink }
                Item { Layout.fillWidth: true }
                ActionButton {
                    objectName: "pin"
                    visible: root.wide && root.opened
                    text: root.pinned ? "Unpin" : "Pin"
                    onClicked: root.pinned = !root.pinned
                }
                ActionButton {
                    id: closeButton
                    objectName: "close"
                    text: "Close"
                    onClicked: root.dismiss()
                }
            }
            Text {
                text: root.unread + " unread   /   Sample inbox"
                color: theme.muted
                font.pixelSize: 14
            }
            ListView {
                id: inbox
                Layout.fillWidth: true
                Layout.fillHeight: true
                spacing: 8
                clip: true
                model: ListModel {
                    ListElement { sourceName: "Messages"; titleText: "Sam Rivera"; summary: "See you at the trailhead at nine?"; readItem: false }
                    ListElement { sourceName: "Mail"; titleText: "North Shore Park"; summary: "Your campsite reservation"; readItem: false }
                    ListElement { sourceName: "Calendar"; titleText: "Photo walk"; summary: "Saturday, 9:00–11:00"; readItem: false }
                }
                delegate: ItemDelegate {
                    id: message
                    required property int index
                    required property string sourceName
                    required property string titleText
                    required property string summary
                    required property bool readItem
                    width: inbox.width
                    height: 105
                    padding: 14
                    enabled: root.opened
                    hoverEnabled: true
                    Accessible.name: sourceName + " " + titleText + (readItem ? " Mark unread" : " Mark read")
                    onClicked: {
                        root.unread += readItem ? 1 : -1
                        inbox.model.setProperty(index, "readItem", !readItem)
                    }
                    background: Rectangle {
                        radius: 14
                        color: message.hovered ? theme.line : theme.raised
                        border.color: message.visualFocus ? theme.focus : "transparent"
                    }
                    contentItem: Column {
                        spacing: 6
                        Text {
                            text: message.sourceName + (message.readItem ? "   ·   Read" : "   ·   Unread")
                            color: [theme.maple, theme.amber, theme.sage][message.index]
                            font.pixelSize: 13
                        }
                        Text { text: message.titleText; color: theme.ink; font.bold: !message.readItem; font.pixelSize: 17 }
                        Text { text: message.summary; color: theme.muted; font.pixelSize: 14; width: parent.width; elide: Text.ElideRight }
                    }
                }
            }
            ActionButton {
                visible: root.peeking
                text: "Open Hub"
                accent: true
                onClicked: root.openHub()
            }
            Text { visible: root.opened; text: "Select an item to toggle read status."; color: theme.muted; font.pixelSize: 13 }
        }
    }

    footer: Item {
        height: 36
        Rectangle { anchors.centerIn: parent; width: 95; height: 5; radius: 3; color: theme.muted }
        MouseArea {
            objectName: "gesture"
            anchors.fill: parent
            enabled: !root.opened
            property real startX
            property real startY
            property bool lifted
            onPressed: mouse => {
                startX = mouse.x
                startY = mouse.y
                lifted = false
            }
            onPositionChanged: mouse => {
                if (!lifted && startY - mouse.y > 40 && Math.abs(mouse.x - startX) < 48) {
                    lifted = true
                    root.peeking = true
                }
            }
            onReleased: mouse => {
                if (lifted && mouse.x - startX > 64 && startY - mouse.y > 32)
                    root.openHub()
                else if (lifted)
                    root.dismiss()
            }
            onCanceled: if (lifted) root.dismiss()
        }
    }
}
