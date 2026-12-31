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
    property var backend: null
    signal showFiles()
    property string section: ""
    readonly property bool about: section === "About maplOS"
    readonly property string creditsTitle: "Open source acknowledgements"
    readonly property bool credits: section === creditsTitle
    readonly property bool compact: height < 365
    readonly property bool split: width >= 620
    required property var installed
    signal refreshApps()
    readonly property var categories: [
        ["Appearance", "sun", 0, "theme colour dark light"],
        ["Connections", "wifi", 3, "network internet wi-fi wifi bluetooth ethernet vps dns gateway netmask ipv4"],
        ["Sound & display", "volume-2", 2, "volume mute audio brightness screen"],
        ["Hub", "inbox", 1, "notifications badges previews messages do not disturb quiet thunderbird email calendar contacts sms texts"],
        ...(hasShortcutKeys ? [["Keyboard shortcuts", "keyboard", 4, "keys buttons back recents"]] : []),
        ["General", "settings-2", 5, "accessibility reduce motion animation date time clock"],
        ["Privacy & security", "lock", 4, "login password security user sign in lock screen"],
        ["Apps", "layout-grid", 3, "applications installed android wine windows"],
        ["Power & storage", "battery-full", 2, "battery charging space disk free home"],
        ["System Update", "download", 0, "software upgrade bootc rollback recovery"],
        ...(layoutName === "Desktop" && !backend?.remoteSession ? [
            ["Users", "fingerprint", 4, "local accounts password"],
            ["Remote Desktop", "panels-top-left", 3, "users ssh vnc novnc remote access"]
        ] : []),
        ["About maplOS", "settings", 5, "version fedora linux resolution device open source acknowledgements contributors licences"]
    ]
    readonly property string query: search.text.trim().toLowerCase()
    readonly property var matches: categories.filter(c => query.split(/\s+/).every(
        term => (c[0] + " " + c[3]).toLowerCase().includes(term)))
    function resetNavigation(target = "") {
        search.clear()
        nav.contentY = 0
        section = target
    }
    function select(label) {
        if (!label) return
        if (label === "Keyboard shortcuts") { editKeys(); return }
        section = label
        if (!split) search.focus = false
    }
    onPageChanged: {
        if (page === "Apps" && live) refreshApps()
        if (split) Qt.callLater(revealPage)
    }
    function revealPage() {
        for (let i = 0; i < categoryRows.count; ++i) {
            const row = categoryRows.itemAt(i)
            if (row?.active) { row.reveal(); break }
        }
    }
    readonly property string page: section || (split ? "Appearance" : "")
    signal control(string key, int value)
    signal dismiss()
    signal minimize()
    signal pairNotes()
    readonly property bool windowed: layoutName !== "Mobile"
    readonly property bool touch: layoutName === "Tablet"
    readonly property bool expanded: windowed && Window.window?.visibility === Window.Maximized
    function zoom() {
        if (expanded) Window.window.showNormal()
        else Window.window.showMaximized()
    }
    signal editKeys()
    floating: windowed && !expanded
    function back() {
        if (credits) section = "About maplOS"
        else if (section && !split) section = ""
        else if (search.text) search.clear()
        else dismiss()
    }

    component Setting: AbstractButton {
        id: option
        required property string symbol
        required property int tone
        property bool side: false
        property bool active: false
        Layout.fillWidth: true
        implicitHeight: Math.max(side ? (app.touch ? 52 : 44) : app.compact ? 40 : 54,
                                 implicitContentHeight + topPadding + bottomPadding)
        padding: side ? 10 : app.compact ? 6 : 10
        verticalPadding: side ? 8 : padding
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
                wrapMode: option.side ? Text.Wrap : Text.NoWrap
                elide: option.side ? Text.ElideNone : Text.ElideRight
                emphasis: 550
                font.pixelSize: app.width < 350 || option.side || (app.width < 420 && option.text === app.creditsTitle) ? 14 : 16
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
    component FrameButton: Tool {
        ToolTip.visible: !app.touch && hovered
        implicitWidth: app.touch ? 48 : 38
        implicitHeight: implicitWidth
    }
    RowLayout {
        id: titlebar
        visible: app.windowed
        anchors.left: parent.left; anchors.right: parent.right; anchors.top: parent.top
        anchors.leftMargin: 18; anchors.rightMargin: 8
        height: visible ? (app.touch ? 58 : 48) : 0
        spacing: 4
        Glyph { symbol: "settings"; size: 21; tint: Style.accent }
        MapleText { text: "Settings"; Layout.leftMargin: 6; emphasis: 650; font.pixelSize: 18 }
        Item {
            Layout.fillWidth: true; Layout.fillHeight: true
            MouseArea {
                anchors.fill: parent
                onPressed: if (!app.expanded) app.Window.window.startSystemMove()
                onDoubleClicked: app.zoom()
            }
        }
        FrameButton {
            visible: app.live && app.width >= 400 &&
                     (app.displaySize.width >= 800 || app.displaySize.height >= 856)
            objectName: "pairSettings"; symbol: "panels-top-left"
            hint: "Arrange beside Notes"
            onClicked: app.pairNotes()
        }
        FrameButton { objectName: "minimizeSettings"; symbol: "minus"; hint: "Minimize Settings"; onClicked: app.minimize() }
        FrameButton { objectName: "zoomSettings"; symbol: app.expanded ? "copy" : "square"; size: 16
            hint: app.expanded ? "Restore size" : "Maximize Settings"; onClicked: app.zoom() }
        FrameButton { objectName: "closeSettings"; symbol: "x"; hint: "Close Settings"; onClicked: app.dismiss() }
    }
    Rectangle { anchors.top: titlebar.bottom; width: parent.width; height: 1; visible: app.windowed; color: Style.rule }
    RowLayout {
        anchors.fill: parent
        anchors.topMargin: titlebar.height
        spacing: 0
        ColumnLayout {
            visible: app.split || !app.page
            Layout.fillHeight: true
            Layout.fillWidth: !app.split
            Layout.preferredWidth: app.split ? 232 : -1
            Layout.margins: app.compact ? 8 : 16
            spacing: app.compact ? 4 : 13
            RowLayout {
                Layout.fillWidth: true
                visible: !app.windowed
                Tool {
                    visible: !app.split
                    symbol: "arrow-left"; hint: "Back to Apps"
                    onClicked: app.dismiss()
                }
                MapleText { text: "Settings"; leftPadding: app.split ? 8 : 0; font.pixelSize: 25; emphasis: 650 }
            }
            TextField {
                id: search
                objectName: "settingsSearch"
                Layout.fillWidth: true
                implicitHeight: app.compact ? 36 : 42
                leftPadding: 36; rightPadding: 32
                font.family: Style.sans
                font.pixelSize: 15
                placeholderText: "Search settings"
                Accessible.name: placeholderText
                color: Style.ink
                placeholderTextColor: Style.muted
                selectionColor: Style.selected
                background: Rectangle {
                    radius: 12; color: Style.field
                    border.color: search.activeFocus ? Style.focus : Style.rule
                }
                Glyph { x: 10; anchors.verticalCenter: parent.verticalCenter; symbol: "search"; tint: Style.muted; size: 17 }
                Tool {
                    visible: !!search.text
                    anchors.right: parent.right; anchors.verticalCenter: parent.verticalCenter
                    symbol: "x"; hint: "Clear search"; size: 16
                    onClicked: { search.clear(); search.forceActiveFocus() }
                }
                onTextChanged: nav.contentY = 0
                onAccepted: if (app.matches.length) app.select(app.matches[0][0])
            }
            Flickable {
                id: nav
                objectName: "settingsNavigation"
                Layout.minimumHeight: 0
                Layout.fillHeight: true
                Layout.fillWidth: true
                contentHeight: links.implicitHeight
                clip: true
                boundsBehavior: Flickable.StopAtBounds
                ScrollBar.vertical: ScrollBar {}
                ColumnLayout {
                    id: links
                    width: nav.width - (nav.contentHeight > nav.height ? 10 : 0)
                    spacing: app.split ? 4 : 3
                    MapleText {
                        visible: !app.matches.length
                        Layout.fillWidth: true
                        wrapMode: Text.Wrap; color: Style.muted; font.pixelSize: 14
                        text: "No matching settings"
                    }
                    Repeater {
                        id: categoryRows
                        model: app.matches
                        Setting {
                            required property var modelData
                            text: modelData[0]; symbol: modelData[1]; tone: modelData[2]
                            objectName: text === "Keyboard shortcuts" ? "settingsKeys" : text === "About maplOS" ? "settingsAbout" : "settings" + text
                            side: app.split
                            Layout.minimumHeight: implicitHeight
                            active: app.split && (text === app.page || (app.credits && text === "About maplOS"))
                            onClicked: app.select(text)
                            onActiveFocusChanged: if (activeFocus) reveal()
                            function reveal() {
                                if (y < nav.contentY) nav.contentY = y
                                else if (y + height > nav.contentY + nav.height)
                                    nav.contentY = y + height - nav.height
                            }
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
                    visible: !app.split || app.credits
                    objectName: "settingsBack"
                    symbol: "arrow-left"; hint: app.credits ? "Back to About" : "Back to Settings"
                    onClicked: app.back()
                }
                MapleText {
                    text: app.about ? "About" : app.page
                    maximumLineCount: 2; wrapMode: Text.WordWrap
                    elide: Text.ElideRight
                    Layout.fillWidth: true
                    font.pixelSize: app.credits && app.width < 480 ? 17 : app.compact ? 22 : 25
                    emphasis: 650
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
                    visible: !!app.backend
                    text: "Open Thunderbird"; symbol: "mail"; tone: 1
                    objectName: "openThunderbird"
                    onClicked: app.backend.thunderbird()
                }
                MapleText {
                    visible: !!app.backend
                    text: app.backend?.thunderbirdConnected ? "Thunderbird connected. Review replies there before sending." : "Open Thunderbird for mail, contacts and calendar. Enable maplOS Hub in Add-ons to review replies."
                    Layout.fillWidth: true; wrapMode: Text.Wrap; color: Style.muted; font.pixelSize: 13
                }
                Setting {
                    visible: !!app.backend && app.layoutName !== "Desktop"
                    enabled: !app.backend?.busy
                    text: "Check for texts"; symbol: "message-circle"; tone: 2
                    onClicked: app.backend.checkTexts()
                }
                MapleText {
                    visible: !!text
                    text: app.backend?.message || ""
                    Layout.fillWidth: true; wrapMode: Text.Wrap; color: Style.muted; font.pixelSize: 13
                }
                Setting {
                    text: "Do not disturb"; symbol: "moon"; tone: 4
                    objectName: "quietMode"
                    checkable: true; checked: Preferences.quiet
                    onToggled: app.control("quiet", checked ? 1 : 0)
                }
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
                MapleText {
                    visible: Preferences.quiet
                    text: "Badges and previews are paused. Messages still arrive in Hub."
                    Layout.fillWidth: true; wrapMode: Text.Wrap; color: Style.muted; font.pixelSize: 13
                }
            }
            ScrollView {
                id: connectionsPane
                visible: app.page === "Connections"
                Layout.fillWidth: true
                Layout.fillHeight: true
                Layout.minimumHeight: 0
                clip: true
                contentWidth: availableWidth
                ScrollBar.horizontal.policy: ScrollBar.AlwaysOff
                ScrollBar.vertical.policy: contentHeight > availableHeight ? ScrollBar.AlwaysOn : ScrollBar.AlwaysOff
                ColumnLayout {
                    width: connectionsPane.availableWidth - 10
                    spacing: 8
                    EthernetSetup {
                        Layout.fillWidth: true
                        backend: app.backend
                        device: app.live ? app.status.offlineEthernet || "" : ""
                    }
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
            }
            ColumnLayout {
                visible: app.page === "Sound & display"
                Layout.fillWidth: true
                Setting {
                    text: enabled ? "Mute" : "Mute unavailable"; symbol: "volume-2"; tone: 2
                    objectName: "muteOutput"
                    enabled: app.status.muted !== undefined
                    checkable: true; checked: !!app.status.muted
                    onToggled: app.control("muted", checked ? 1 : 0)
                }
                Level { label: "Output volume"; key: "volume" }
                Level { label: "Brightness"; key: "brightness" }
            }
            ColumnLayout {
                visible: app.page === "General"
                Layout.fillWidth: true
                Setting {
                    text: "24-hour clock"; symbol: "sun"; tone: 1
                    objectName: "clock24"; checkable: true; checked: Preferences.clock24
                    onToggled: Preferences.clock24 = checked
                }
                Setting {
                    text: "Show date on desktop"; symbol: "calendar-days"; tone: 3
                    checkable: true; checked: Preferences.showDate
                    onToggled: Preferences.showDate = checked
                }
                Setting {
                    text: "Reduce motion"; symbol: "settings-2"; tone: 4
                    checkable: true; checked: Preferences.reducedMotion
                    onToggled: Preferences.reducedMotion = checked
                }
            }
            Loader {
                id: remoteLoader
                Layout.fillWidth: true
                Layout.fillHeight: true
                Layout.minimumHeight: 0
                active: app.layoutName === "Desktop" && !!app.Window.window?.visible &&
                        !app.backend?.remoteSession && ["Users", "Remote Desktop"].includes(app.page)
                visible: active
                sourceComponent: RemoteSettings {
                    backend: app.backend
                    usersPage: app.page === "Users"
                    onNavigate: label => app.select(label)
                }
            }
            SettingsDetails {
                id: details
                header: app.page === "System Update" ? channels : null
                Component {
                    id: channels
                    UpdateChannels {
                        width: details.width - 8
                        backend: app.backend
                        recovery: app.status.recovery || ({})
                        staged: !!app.status.deployments?.staged
                        onHeightChanged: if (offer && height <= details.height) Qt.callLater(function() {
                            details.forceLayout()
                            details.positionViewAtBeginning()
                        })
                    }
                }
                Layout.fillWidth: true
                Layout.fillHeight: true
                Layout.minimumHeight: 0
                page: app.page
                status: app.status
                installed: app.installed
                live: app.live
                backend: app.backend
                onOpenSection: label => {
                    if (label === "Files") app.showFiles()
                    else if (label === "Lock") app.backend.lock()
                    else app.select(label)
                }
            }
            MapleText {
                objectName: "wiredResult"
                visible: app.page === "Connections" && !!text
                Layout.fillWidth: true
                wrapMode: Text.Wrap
                color: Style.accentText
                font.pixelSize: 14
                text: app.backend?.ethernetMessage || ""
            }
            MapleText {
                visible: ["Sound & display","Connections"].includes(app.page) && !!text
                color: Style.muted
                font.pixelSize: 13
                text: !app.live ? "Preview controls only" : app.status.error || (app.status.battery !== undefined ? "Battery  " + app.status.battery + "%" : "")
            }
            Item {
                visible: !details.visible && !connectionsPane.visible && !remoteLoader.active
                Layout.fillHeight: true
                Layout.fillWidth: true
                Column {
                    visible: app.about
                    anchors.centerIn: parent
                    spacing: app.compact ? 3 : 8
                    Image {
                        anchors.horizontalCenter: parent.horizontalCenter
                        source: "maple.svg"
                        sourceSize: Qt.size(app.compact ? 44 : 76, app.compact ? 44 : 76)
                    }
                    Wordmark {
                        objectName: "aboutWordmark"
                        anchors.horizontalCenter: parent.horizontalCenter
                        pixelSize: app.compact ? 38 : 60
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
            MapleText {
                visible: app.about && !!app.status.system?.board
                text: app.status.system?.board || ""
                color: Style.muted
                font.pixelSize: 14
            }
            Setting {
                visible: app.about
                objectName: "openSource"
                text: app.creditsTitle
                symbol: "book-open"; tone: 3
                onClicked: app.select(text)
            }
        }
    }

    // Provide an explicit edge target on frameless Wayland windows.
    MouseArea {
        objectName: "resizeSettings"
        anchors.right: parent.right; anchors.bottom: parent.bottom
        width: app.touch ? 36 : 22; height: width
        visible: app.windowed && !app.expanded
        cursorShape: Qt.SizeFDiagCursor
        onPressed: app.Window.window.startSystemResize(Qt.RightEdge | Qt.BottomEdge)
        Rectangle {
            anchors.centerIn: parent
            rotation: -45; width: app.touch ? 15 : 10; height: 3; radius: 1
            color: Style.muted
        }
    }
}
