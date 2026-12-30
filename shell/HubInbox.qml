import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts
import "MapleUI"

ColumnLayout {
    id: hub
    required property MapleTheme theme
    required property bool preview
    required property bool compact
    property bool showTexts: true
    property bool showCalls: true
    readonly property var categories: ["All categories", ...(showTexts ? ["Texts"] : []),
        "Email", ...(showCalls ? ["Calls"] : []), "Calendar", "Apps"]
    property bool tablet: false
    property bool live: false
    property var backend: null
    signal manage()
    readonly property bool composing: composer.composing && !preview
    function leaveReply() { composer.back() }
    property int status: 0
    property bool grouped: false
    readonly property string category: categoryPicker.currentText
    readonly property int unread: events.filter(e => !e.read).length
    readonly property int categoryUnread: events.filter(e => !e.read && (!categoryPicker.currentIndex || e.type === category)).length
    readonly property int count: inbox.count
    spacing: compact ? 4 : 10

    // A single record per event keeps flags and read state consistent across views.
    // Retain VoIP alerts and their actions under Apps on a computer.
    property var events: backend ? backend.events.map(e => !showCalls && e.type === "Calls"
        ? Object.assign({}, e, {type: "Apps"}) : e)
        : live ? [] : samples.filter(e => showCalls || e.type !== "Calls")
    property var samples: [
        {id: 1, day: "Today", time: "9:38", type: "Texts", title: "Sam Rivera", body: "See you at the trailhead at nine?", read: false, flagged: false},
        {id: 2, day: "Today", time: "9:24", type: "Email", title: "North Shore Park", body: "Your campsite reservation", detail: "We’ve held site 12 by the lake. Will you arrive before sunset?", read: false, flagged: true},
        {id: 3, day: "Today", time: "8:52", type: "Calendar", title: "Photo walk", body: "Saturday, 9:00–11:00", read: false, flagged: false},
        {id: 4, day: "Today", time: "8:16", type: "Calls", title: "Maya Chen", body: "Missed call at 8:16", read: true, flagged: false},
        {id: 5, day: "Yesterday", time: "6:45 PM", type: "Email", title: "Avery Bennett", body: "October field guide", detail: "Could you send the trail photos for the next edition?", read: true, flagged: false},
        {id: 6, day: "Yesterday", time: "4:20 PM", type: "Texts", title: "Trail crew", body: "Finn shared a location", read: true, flagged: true},
        {id: 7, day: "Yesterday", time: "1:03 PM", type: "Apps", title: "Files", body: "12 photos imported", read: true, flagged: false},
        {id: 8, day: "Yesterday", time: "12:54 PM", type: "Apps", title: "Weather", body: "Light rain expected after 4 PM", read: true, flagged: false}
    ]
    readonly property var sources: ({
        Texts: ["message-circle", 0], Email: ["mail", 1], Calendar: ["calendar-days", 2],
        Calls: ["phone-incoming", 3], Apps: ["folder", 3]
    })
    function toggle(eventId, key) {
        if (preview) return
        if (backend) { backend.eventAction(eventId, key); return }
        const next = events.slice()
        const index = next.findIndex(e => e.id === eventId)
        next[index] = Object.assign({}, next[index])
        next[index][key] = !next[index][key]
        events = next
    }
    function selectCategory(name) {
        leaveReply()
        categoryPicker.currentIndex = Math.max(0, categoryPicker.model.indexOf(name))
        status = 0
    }
    palette.button: theme.raised
    palette.buttonText: theme.ink
    palette.window: theme.panel
    palette.windowText: theme.ink
    palette.base: theme.canvas
    palette.text: theme.ink
    palette.highlight: theme.maple
    palette.highlightedText: theme.canvas

    HubReply {
        id: composer
        backend: hub.backend
        objectName: "replyPane"
        visible: hub.composing
        theme: hub.theme
        Layout.fillWidth: true
        Layout.fillHeight: true
    }
    RowLayout {
        visible: !hub.tablet && !hub.preview && !hub.composing
        Layout.fillWidth: true
        MapleText {
            visible: hub.compact
            text: "Hub"
            font.pixelSize: 23
            emphasis: 650
            font.letterSpacing: -.6
            rightPadding: 7
        }
        ComboBox {
            id: categoryPicker
            objectName: "category"
            Accessible.name: "Notification category"
            Layout.fillWidth: true
            Layout.preferredHeight: hub.compact ? 36 : 44
            model: hub.categories
            onModelChanged: currentIndex = 0
            font.family: Style.sans
            font.pixelSize: 15
            leftPadding: 13
            rightPadding: 34
            indicator: Glyph {
                x: parent.width - width - 12
                anchors.verticalCenter: parent.verticalCenter
                symbol: "chevron-down"
                size: 16
            }
            background: Rectangle {
                color: hub.theme.raised
                radius: 12
                border.color: categoryPicker.visualFocus ? hub.theme.focus : "transparent"
            }
        }
        Tool {
            id: sortButton
            symbol: hub.grouped ? "arrow-down-a-z" : "arrow-down-wide-narrow"
            size: 16
            implicitWidth: 105
            objectName: "sort"
            Layout.preferredHeight: hub.compact ? 36 : 44
            text: hub.grouped ? "By type" : "Newest"
            Accessible.name: hub.grouped ? "Sort by newest" : "Sort by category"
            onClicked: hub.grouped = !hub.grouped
            background: Rectangle {
                color: sortButton.hovered ? hub.theme.line : hub.theme.raised
                radius: 12
                border.color: sortButton.visualFocus ? hub.theme.focus : "transparent"
            }
        }
    }
    RowLayout {
        visible: !hub.preview && !hub.composing
        Layout.fillWidth: true
        Repeater {
            model: ["All", "Unread", "Flagged"]
            Button {
                id: filter
                required property int index
                required property string modelData
                objectName: "filter" + modelData
                Layout.preferredWidth: implicitContentWidth + 32
                Layout.preferredHeight: hub.tablet ? 48 : 36
                Accessible.selected: hub.status === index
                onClicked: hub.status = index
                contentItem: MapleText {
                    text: filter.modelData
                    color: hub.status === filter.index ? Style.accentText : hub.theme.ink
                    font.pixelSize: 14
                    horizontalAlignment: Text.AlignHCenter
                    verticalAlignment: Text.AlignVCenter
                }
                background: Rectangle {
                    color: hub.status === filter.index ? Style.selected : Style.field
                    border.color: filter.visualFocus ? hub.theme.focus : "transparent"
                    radius: 20
                }
            }
        }
        Item { Layout.fillWidth: true }
        Tool {
            visible: !!hub.backend; symbol: "settings-2"
            objectName: "manageHub"; hint: "Hub settings"
            onClicked: hub.manage()
        }
    }
    ListView {
        id: inbox
        visible: !hub.composing
        readonly property int rowHeight: hub.compact ? 58 : Math.max(63, Math.min(70, Math.floor((height - 60) / 8)))
        objectName: "inbox"
        Layout.fillWidth: true
        Layout.fillHeight: true
        Layout.minimumHeight: 0
        spacing: 0
        boundsBehavior: Flickable.StopAtBounds
        clip: true
        model: {
            if (hub.preview) return hub.events
            const rows = hub.events.filter(e =>
                (categoryPicker.currentIndex === 0 || e.type === hub.category)
                && (hub.status === 0 || (hub.status === 1 ? !e.read : e.flagged)))
            if (hub.grouped) rows.sort((a,b) => a.type.localeCompare(b.type) || a.id - b.id)
            return rows
        }
        MapleText {
            visible: inbox.count === 0
            anchors.centerIn: parent
            text: "No matching notifications"
            color: hub.theme.muted
        }
        delegate: Item {
            id: row
            required property var modelData
            required property int index
            readonly property string groupKey: hub.grouped && !hub.preview ? "type" : "day"
            readonly property bool section: (!hub.compact || hub.grouped) && (index === 0 || (index > 0 && inbox.model[index - 1]
                && inbox.model[index - 1][groupKey] !== modelData[groupKey]))
            readonly property var sourceInfo: hub.sources[modelData.type]
            readonly property string summary: Preferences.previews && !Preferences.quiet ? modelData.body : modelData.type
            width: inbox.width
            height: (section ? 30 : 0) + inbox.rowHeight
            Rectangle { width: parent.width; height: 1; color: Style.rule }
            MapleText {
                visible: row.section
                y: 9
                text: row.modelData[row.groupKey]
                color: Style.tints[0]
                font.pixelSize: 13
                emphasis: 600
            }
            ItemDelegate {
                id: entry
                objectName: "event" + row.modelData.id
                anchors.bottom: parent.bottom
                width: parent.width - flag.width - (answer.visible ? answer.width : 0) - remove.width
                height: inbox.rowHeight - 1
                enabled: !hub.preview
                padding: 0
                background: Rectangle {
                    color: entry.hovered || entry.down ? hub.theme.raised : "transparent"
                    border.color: entry.visualFocus ? hub.theme.focus : "transparent"
                    radius: 10
                }
                Accessible.name: row.modelData.type + " " + row.modelData.title + ", " + row.summary
                                 + (row.modelData.read ? " Mark unread" : " Mark read")
                onClicked: {
                    if (row.modelData.actionable) hub.backend.eventAction(row.modelData.id, "open")
                    else hub.toggle(row.modelData.id, "read")
                }
                contentItem: RowLayout {
                    spacing: 11
                    Tile {
                        size: row.width < 315 || hub.compact ? 34 : 41
                        tone: row.sourceInfo[1]
                        symbol: row.modelData.title === "Weather" ? "cloud-sun" : row.sourceInfo[0]
                    }
                    ColumnLayout {
                        Layout.fillWidth: true
                        spacing: 4
                        RowLayout {
                            spacing: 6
                            MapleText {
                                text: row.modelData.title
                                emphasis: row.modelData.read ? 500 : 670
                                font.pixelSize: hub.compact ? 15 : 16
                                Layout.minimumWidth: 0
                                elide: Text.ElideRight
                            }
                            Rectangle {
                                visible: !row.modelData.read
                                width: 7; height: 7; radius: 4
                                color: Style.tints[0]
                            }
                            Item { Layout.fillWidth: true }
                            MapleText {
                                text: row.modelData.time
                                color: hub.theme.muted
                                font.pixelSize: 12
                            }
                        }
                        MapleText {
                            Layout.fillWidth: true
                            text: row.summary
                            color: hub.theme.muted
                            font.pixelSize: 14
                            elide: Text.ElideRight
                        }
                    }
                }
            }
            Tool {
                id: answer
                objectName: "reply" + row.modelData.id
                visible: !hub.preview && (hub.backend ? !!row.modelData.recipient : row.modelData.type === "Texts" || row.modelData.type === "Email")
                anchors.right: flag.left
                anchors.verticalCenter: entry.verticalCenter
                width: hub.tablet ? 48 : 36; height: 48
                symbol: "reply"; size: 18; tint: hub.theme.maple
                hint: "Reply to " + row.modelData.title
                onClicked: {
                    const message = row.modelData
                    composer.begin(message)
                    if (!message.read) hub.toggle(message.id, "read")
                }
            }
            Tool {
                id: flag
                objectName: "flag" + row.modelData.id
                anchors.right: remove.left
                anchors.verticalCenter: entry.verticalCenter
                width: hub.tablet ? 48 : 38; height: 48
                enabled: !hub.preview
                hint: (row.modelData.flagged ? "Unflag " : "Flag ") + row.modelData.title
                onClicked: hub.toggle(row.modelData.id, "flagged")
                symbol: "flag"
                size: 16
                tint: row.modelData.flagged ? Style.amber : Style.muted
            }
            Tool {
                id: remove
                objectName: "dismiss" + row.modelData.id
                anchors.right: parent.right
                anchors.verticalCenter: entry.verticalCenter
                visible: !!hub.backend && !hub.preview
                width: visible ? (hub.tablet ? 48 : 32) : 0; height: 48
                symbol: "x"; size: 16; tint: Style.muted
                hint: "Dismiss"
                onClicked: {
                    const message = row.modelData
                    if (hub.backend.draft(message.id)) composer.begin(message)
                    else hub.backend.eventAction(message.id, "dismiss")
                }
            }
        }
    }
}
