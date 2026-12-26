import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts
import "MapleUI"

ApplicationWindow {
    id: root
    width: 1280
    height: 800
    minimumWidth: 320
    minimumHeight: 320
    visible: true
    title: "maplOS  •  Hub preview"
    color: theme.canvas
    font.family: Style.sans
    font.pixelSize: 15
    readonly property string uiFont: Style.sans
    readonly property string titleFont: Style.serif
    readonly property bool compact: height < 460
    readonly property int margin: width > 1000 ? 20 : 12
    readonly property int hubWidth: Math.min(width - 2 * margin, width > 1200 ? 377 : width >= 950 ? 354 : 320)
    // A docked session can give the existing editor a real Wayland window.
    property Item noteHost: null
    property bool shellOnly: false
    property bool liveSession: false
    property var tasks: []
    property var deviceState: ({})
    property var simulated: ({wifi:true, bluetooth:true, volume:55, brightness:70, muted:false})
    readonly property var status: liveSession ? deviceState : simulated
    signal deviceRequest(string key, int value)
    function control(key, value) {
        if (key === "quiet") Preferences.quiet = !!value
        else if (liveSession) deviceRequest(key, value)
        else simulated = Object.assign({}, simulated, {[key]: value})
    }
    readonly property string timeFormat: Preferences.clock24 ? "HH:mm" : "h:mm AP"
    property date now: new Date()
    Timer { interval: 1000; running: root.visible; repeat: true; onTriggered: root.now = new Date() }
    property var installedApps: []
    signal scanApps()
    signal launchInstalled(string key)
    property var media: null
    property alias officePage: phone.officePage
    property bool officeEnabled: false
    property bool officeVisible: false
    property string officeTitle: ""
    signal requestOffice()
    signal officeBack()
    readonly property bool officeActive: phone.activeApp === "Office"
    function showOffice() { phone.navigate(1); phone.activeApp = "Office" }
    property alias musicPage: phone.musicPage
    readonly property bool musicActive: phone.activeApp === "Music"
    function showMusic() { phone.navigate(1); phone.activeApp = "Music" }
    property bool musicEnabled: false
    property bool musicVisible: false
    signal taskAction(int ident, string verb)
    signal showTasks(string key)
    signal launchPinned(string key)
    signal requestMusic()
    signal requestNotes()
    signal hideNotes()
    signal resizeNotes()
    function showOverview() { phone.navigate(1) }
    function editNote() { runShortcut("notes") }
    property bool maximized: false
    property bool minimized: false
    property real deltaX: 0
    property real deltaY: 0
    property alias notebook: notes
    property var noteExporter: null
    readonly property var note: notes.editor
    property alias checkedItems: notes.checkedItems
    background: Image {
        source: "MapleUI/NorthShore.jpg"
        fillMode: Image.PreserveAspectCrop
        horizontalAlignment: root.mobile ? Image.AlignRight : Image.AlignHCenter
        Rectangle { anchors.fill: parent; color: "#5624181a"; visible: root.mobile }
    }
    MapleTheme { id: theme; objectName: "theme" }
    readonly property MapleTheme paletteTokens: theme

    readonly property bool mobile: Math.min(width, height) < 600
    readonly property bool inApp: mobile && !!phone.activeApp
    readonly property bool wide: !mobile && width >= 800
    readonly property int page: phone.currentIndex
    property bool overlayOpen: true
    property bool pinned: true
    readonly property bool opened: mobile ? page === 0 : overlayOpen
    property bool peeking: false
    readonly property bool alongside: wide && pinned && opened
    readonly property bool showing: opened || peeking
    readonly property int unread: inbox.unread
    property bool controlsOpen: false
    property KeySetup shortcuts: null
    readonly property bool configuringKeys: shortcuts?.visible ?? false

    function togglePeek() {
        if (opened) return
        controlsOpen = false
        peeking = !peeking
    }
    function runShortcut(name) {
        if (configuringKeys || settingsPopup.visible) return
        if (name === "controls") {
            setControls(!controlsOpen)
            return
        }
        setControls(false)
        if (name === "notes") {
            if (noteHost || shellOnly) { requestNotes(); return }
            if (mobile) phone.launch(phone.samples[0])
            else {
                minimized = false
                filesOnTop = false
                if (opened && !alongside) dismiss()
            }
            note.forceActiveFocus()
        } else if (name === "overview" || name === "apps") {
            if (mobile) phone.navigate(name === "overview" ? 1 : 2)
            else if (name === "apps") applications.open()
            else if (liveSession) showTasks("")
            else previewOverview.open()
        } else {
            const categories = {texts: "Texts", email: "Email", calendar: "Calendar", calls: "Calls"}
            if (categories[name]) inbox.selectCategory(categories[name])
            openHub()
        }
    }

    function setControls(open) {
        peeking = false
        controlsOpen = open
        if (open)
            controls.forceActiveFocus()
    }

    onMobileChanged: {
        applications.close()
        previewOverview.close()
        settingsPopup.close()
        desktopMenu.close()
        paired = filesOpen = false
        peeking = false
        if (mobile)
            phone.navigate(overlayOpen ? 0 : 1)
        else
            overlayOpen = page === 0
    }
    function openHub() {
        setControls(false)
        paired = false
        if (mobile) {
            phone.navigate(0)
            inbox.forceActiveFocus()
        } else {
            overlayOpen = true
            closeButton.forceActiveFocus()
        }
    }
    function dismiss() {
        if (controlsOpen) {
            setControls(false)
            return
        }
        if (notes.browsing && notes.visible && !opened) {
            notes.resume()
            return
        }
        if (mobile && officeActive) { officeBack(); return }
        if (mobile && phone.activeApp === "Settings") {
            settings.back()
            return
        }
        if (opened && inbox.composing) {
            inbox.leaveReply()
            return
        }
        peeking = false
        if (mobile) {
            if (opened || phone.activeApp)
                phone.navigate(1)
        } else {
            overlayOpen = pinned = false
            note.forceActiveFocus()
        }
    }
    Shortcut {
        sequence: "Ctrl+Shift+H"
        enabled: !root.configuringKeys && !settingsPopup.visible && !applications.visible && !previewOverview.visible
        onActivated: root.controlsOpen ? root.openHub() : root.opened ? root.dismiss() : root.openHub()
    }
    Shortcut { sequence: "Escape"; enabled: !root.configuringKeys && !settingsPopup.visible && !applications.visible && !previewOverview.visible && (root.controlsOpen || root.showing || root.inApp || (notes.visible && notes.browsing && !root.noteHost)); onActivated: root.dismiss() }

    // The Sway session presents TaskList in its own managed window.
    Popup {
        id: previewOverview
        objectName: "previewOverview"
        parent: Overlay.overlay
        anchors.centerIn: parent
        modal: true
        focus: true
        width: Math.min(470, parent.width - 32)
        padding: 18
        background: Surface {}
        contentItem: ColumnLayout {
            objectName: "overviewPanel"
            spacing: 12
            RowLayout {
                MapleText { Layout.fillWidth: true; text: "Overview"; font.pixelSize: 24; emphasis: 600 }
                Tool { symbol: "x"; hint: "Close Overview"; onClicked: previewOverview.close() }
            }
            TaskList {
                Layout.fillWidth: true
                Layout.preferredHeight: Math.min(contentHeight, root.height - 150)
                noteTitle: notes.currentTitle
                includeFiles: root.filesOpen
                onBuiltIn: name => {
                    previewOverview.close()
                    if (name === "Files") root.openFiles()
                    else root.runShortcut("notes")
                }
            }
        }
    }
    Applications {
        id: applications
        parent: Overlay.overlay
        objectName: "applications"
        x: 12
        y: root.header.height + 6
        popupType: root.liveSession ? Popup.Window : Popup.Item
        theme: root.paletteTokens
        officeEnabled: root.officeEnabled
        musicEnabled: root.musicEnabled
        installed: root.installedApps
        onAboutToShow: root.scanApps()
        onLaunch: (key, external) => {
            if (external) root.launchInstalled(key)
            else if (key === "settings") root.openSettings()
            else if (key === "files") root.openFiles()
            else if (key === "office") root.requestOffice()
            else if (key === "music") root.requestMusic()
            else root.runShortcut(key)
        }
    }
    Shortcut {
        sequence: "Alt+F3"
        enabled: !root.mobile && !root.configuringKeys && !settingsPopup.visible
        onActivated: applications.visible ? applications.close() : applications.open()
    }

    signal snapRequested(string mode)
    property bool filesOpen: false
    property bool filesOnTop: true
    property bool paired: false
    property bool filesExpanded: false
    property real filesDx: 0
    property real filesDy: 0
    function openFiles() {
        filesOnTop = true
        filesOpen = true
        if (liveSession) filesWindow.requestActivate()
    }
    function pairWindows() {
        overlayOpen = false
        maximized = minimized = filesExpanded = false
        if (liveSession) {
            requestNotes()
            openFiles()
            snapDelay.restart()
        } else {
            openFiles()
            paired = true
        }
    }
    Timer { id: snapDelay; interval: 350; onTriggered: root.snapRequested("pair") }
    Window {
        id: filesWindow
        objectName: "filesWindow"
        title: "mapl files"
        flags: Qt.FramelessWindowHint | Qt.Window
        color: "transparent"
        width: 740; height: 515
        minimumWidth: 330; minimumHeight: 300
        visible: root.liveSession && root.filesOpen && root.visible && !root.mobile
        onClosing: event => { event.accepted = false; root.filesOpen = false }
    }
    Files {
        id: browser
        objectName: "files"
        nativeWindow: root.liveSession
        parent: nativeWindow ? filesWindow.contentItem : root.contentItem
        visible: root.filesOpen && !root.mobile
        z: root.liveSession || root.filesOnTop ? 1 : 0
        expanded: root.filesExpanded
        width: nativeWindow ? parent.width : expanded ? parent.width - 24 : root.paired ? notes.width : Math.min(750, parent.width - 38)
        height: nativeWindow ? parent.height : expanded || root.paired ? parent.height - 94 : Math.min(526, parent.height - 104)
        x: nativeWindow ? 0 : expanded || root.paired ? parent.width - width - 12 : Math.max(0,Math.min(parent.width - width,(parent.width-width)*.66 + root.filesDx))
        y: nativeWindow ? 0 : expanded || root.paired ? 12 : Math.max(0, Math.min(parent.height-height, (parent.height-height)*.34 + root.filesDy))
        onZoom: {
            root.filesExpanded = !root.filesExpanded
            if (nativeWindow) root.filesExpanded ? filesWindow.showFullScreen() : filesWindow.showNormal()
        }
        onMoveBy: (dx,dy) => {
            if (!root.paired && !expanded) { root.filesDx += dx; root.filesDy += dy }
        }
        onCloseFiles: {
            root.filesOpen = root.paired = root.filesExpanded = false
            if (nativeWindow && filesWindow.visibility === Window.FullScreen) filesWindow.hide()
        }
    }
    MouseArea {
        parent: root.contentItem
        anchors.fill: parent
        z: -1
        acceptedButtons: Qt.RightButton
        enabled: !root.mobile && !root.controlsOpen
        onClicked: mouse => {
            const pt = mapToItem(Overlay.overlay, mouse.x, mouse.y)
            desktopMenu.x = Math.max(8, Math.min(pt.x, root.width - desktopMenu.width - 10))
            desktopMenu.y = Math.max(45, Math.min(pt.y, root.height - desktopMenu.height - 12))
            desktopMenu.open()
        }
    }
    Popup {
        id: desktopMenu
        objectName: "desktopMenu"
        parent: Overlay.overlay
        popupType: root.liveSession ? Popup.Window : Popup.Item
        focus: true
        width: 265
        padding: 9
        background: Surface { radius: 17 }
        contentItem: Column {
            spacing: 3
            Repeater {
                model: [["Open Files","folder"],["Arrange Notes and Files","panels-top-left"],
                        ["Appearance","sun"],["Settings","settings"]]
                Tool {
                    required property int index
                    required property var modelData
                    width: parent.width
                    height: 42
                    objectName: "context" + index
                    text: modelData[0]
                    symbol: modelData[1]
                    contentItem: RowLayout {
                        spacing: 12
                        Glyph { Layout.leftMargin: 11; symbol: modelData[1]; tint: Style.accent; size: 18 }
                        MapleText { text: modelData[0]; Layout.fillWidth: true; font.pixelSize: 15; emphasis: 550 }
                    }
                    onClicked: {
                        desktopMenu.close()
                        if (index === 0) Qt.callLater(root.openFiles)
                        else if (index === 1) Qt.callLater(root.pairWindows)
                        else Qt.callLater(root.openSettings, index === 2 ? "Appearance" : "")
                    }
                }
            }
        }
    }

    function openSettings(section = "") {
        setControls(false)
        if (mobile) phone.launch({name: "Settings"})
        else settingsPopup.open()
        settings.resetNavigation(section)
    }

    Popup {
        id: settingsPopup
        objectName: "settingsPopup"
        parent: Overlay.overlay
        anchors.centerIn: parent
        modal: true
        focus: true
        popupType: root.liveSession ? Popup.Window : Popup.Item
        dim: popupType === Popup.Item
        Overlay.modal: Rectangle { color: "#aa100c0d" }
        padding: 0
        width: Math.min(868, parent.width - 32)
        height: Math.min(654, parent.height - 32)
        background: null
        contentItem: Item { id: desktopSettings }
        closePolicy: Popup.CloseOnPressOutside
        Shortcut { sequence: "Escape"; enabled: settingsPopup.visible; onActivated: settings.back() }
    }
    SettingsApp {
        id: settings
        objectName: "settingsApp"
        parent: root.mobile ? phone.settingsPage : desktopSettings
        anchors.fill: parent
        theme: root.paletteTokens
        installed: root.installedApps
        onRefreshApps: root.scanApps()
        layoutName: root.mobile ? "Mobile" : root.wide ? "Desktop" : "Tablet"
        displaySize: Qt.size(root.width, root.height)
        status: root.status
        live: root.liveSession
        onControl: (key,value) => root.control(key,value)
        hasShortcutKeys: !!root.shortcuts
        onEditKeys: root.shortcuts.edit()
        onDismiss: {
            if (root.mobile) phone.navigate(2)
            else settingsPopup.close()
        }
    }

    header: Rectangle {
        height: root.compact ? 28 : root.mobile ? 46 : 40
        color: root.mobile && !root.showing && !root.controlsOpen && !phone.activeApp && !Style.light ? "#30000000" : Style.surface
        RowLayout {
            anchors.fill: parent
            anchors.leftMargin: 18; anchors.rightMargin: 16
            spacing: root.width < 760 ? 6 : 13
            AbstractButton {
                id: brand
                objectName: "openApplications"
                visible: !root.mobile
                implicitWidth: logo.implicitWidth + 12
                implicitHeight: 34
                Layout.leftMargin: -6
                padding: 6
                hoverEnabled: true
                Accessible.name: "Applications"
                onClicked: applications.open()
                background: Rectangle {
                    radius: 8
                    color: applications.visible ? Style.selected : brand.hovered ? theme.raised : "transparent"
                    border.color: brand.visualFocus ? theme.focus : "transparent"
                }
                contentItem: RowLayout {
                    id: logo
                    spacing: 8
                    Image { source: "maple.svg"; sourceSize: Qt.size(22, 22) }
                    Wordmark { objectName: "headerWordmark"; Accessible.ignored: true }
                }
            }
            MapleText { visible: root.mobile; text: Qt.formatTime(root.now, Preferences.clock24 ? "HH:mm" : "h:mm"); emphasis: 700; font.pixelSize: 15 }
            Rectangle { visible: !root.mobile; color: Style.rule; width: 1; height: 16 }
            Tool {
                objectName: "desktopOverview"
                visible: !root.mobile
                symbol: "panels-top-left"
                text: "Overview"
                selected: previewOverview.visible
                onClicked: root.runShortcut("overview")
            }
            Tool {
                objectName: "hub"
                visible: !root.mobile
                symbol: "inbox"
                text: Preferences.badges && !Preferences.quiet && root.unread ? "Hub  ·  " + root.unread : "Hub"
                selected: root.showing
                hint: root.opened ? "Close Hub" : "Open Hub · Right-click or hold to peek"
                onClicked: root.opened && !root.controlsOpen ? root.dismiss() : root.openHub()
                onPressAndHold: root.togglePeek()
                TapHandler {
                    acceptedButtons: Qt.RightButton
                    onTapped: root.togglePeek()
                }
            }
            Item { Layout.fillWidth: true }
            AbstractButton {
                objectName: "openControls"
                implicitWidth: icons.implicitWidth + 8
                implicitHeight: parent.height
                Accessible.name: "Control Center"
                focusPolicy: Qt.StrongFocus
                onClicked: root.setControls(!root.controlsOpen)
                background: Rectangle { radius: 8; color: parent.hovered || parent.visualFocus ? theme.raised : "transparent" }
                contentItem: Row {
                    id: icons
                    spacing: root.mobile ? 8 : 14
                    MapleText { anchors.verticalCenter: parent.verticalCenter; visible: root.status.battery !== undefined; text: (root.status.battery ?? 0) + "%"; font.pixelSize: 14 }
                    Glyph { anchors.verticalCenter: parent.verticalCenter; visible: root.liveSession && !root.status.network && root.status.volume === undefined; symbol: "settings-2" }
                    Glyph { anchors.verticalCenter: parent.verticalCenter; visible: !root.liveSession || root.status.volume !== undefined; symbol: root.mobile && !root.liveSession ? "signal" : "volume-2"; opacity: root.status.muted ? .5 : 1; size: 18 }
                    Glyph { anchors.verticalCenter: parent.verticalCenter; visible: !root.liveSession || !!root.status.network; symbol: root.status.network === "ethernet" ? "globe" : "wifi"; opacity: root.status.network === "offline" || !root.liveSession && !root.status.wifi ? .4 : 1; size: 18 }
                    Glyph { anchors.verticalCenter: parent.verticalCenter; visible: !root.liveSession; symbol: "battery-full"; size: 22 }
                }
            }
            Rectangle { visible: !root.mobile; color: Style.rule; width: 1; height: 16 }
            MapleText { visible: !root.mobile; text: Qt.formatDateTime(root.now, (root.width >= 760 && Preferences.showDate ? "ddd, MMM d    " : "") + root.timeFormat); font.pixelSize: 14; emphasis: 500 }
        }
        DragHandler {
            target: null
            xAxis.enabled: false
            onActiveTranslationChanged: {
                if (active && activeTranslation.y > 45)
                    root.setControls(true)
            }
        }
    }

    MobilePages {
        id: phone
        objectName: "pages"
        anchors.fill: parent
        visible: root.mobile
        enabled: !root.controlsOpen
        theme: root.paletteTokens
        draft: note.text
        noteTitle: notes.currentTitle
        tasks: root.tasks
        liveSession: root.liveSession
        musicEnabled: root.musicEnabled
        officeEnabled: root.officeEnabled
        officeOpen: root.officeVisible
        officeTitle: root.officeTitle
        onOfficeRequested: root.requestOffice()
        musicOpen: root.musicVisible
        onMusicRequested: root.requestMusic()
        onTaskAction: (ident,verb) => root.taskAction(ident,verb)
        onActiveAppChanged: {
            if (activeApp === "Settings") settings.resetNavigation()
            if (root.noteHost && activeApp === "Notes") {
                navigate(1)
                root.requestNotes()
            }
        }
        onCategoryRequested: category => {
            inbox.selectCategory(category)
            root.openHub()
        }
    }
    Item {
        id: workspace
        z: !root.noteHost && !root.mobile && !root.filesOnTop ? 1 : 0
        parent: root.noteHost || (root.mobile ? phone.notePage : root.contentItem)
        anchors.fill: parent
        anchors.leftMargin: !root.noteHost && root.alongside ? root.hubWidth + 2 * root.margin : 0
        anchors.bottomMargin: root.noteHost || root.mobile ? 0 : dock.height + 28
        enabled: !!root.noteHost || (!root.controlsOpen && (!root.showing || root.alongside))
        visible: !!root.noteHost || (!root.shellOnly && (root.mobile || !root.minimized))
        Notes {
            id: notes
            exporter: root.noteExporter
            theme: root.paletteTokens
            mobile: !root.noteHost && root.mobile
            nativeWindow: !!root.noteHost
            maximized: root.maximized
            width: nativeWindow || !floating ? parent.width : root.paired ? Math.floor((parent.width - 36)/2) : Math.min(parent.width - 16, root.width >= 1200 ? 540 : 492)
            height: nativeWindow || !floating ? parent.height : root.paired ? parent.height - 2 : Math.min(parent.height - 24, 514)
            x: floating && !nativeWindow && root.paired ? 12 : floating && !nativeWindow ? Math.max(0, Math.min(parent.width - width,
                (parent.width - width) * (root.alongside ? .12 : .5) + root.deltaX)) : 0
            y: floating && !nativeWindow && root.paired ? 12 : floating && !nativeWindow ? Math.max(0, Math.min(parent.height - height, (parent.height - height) * .52 + root.deltaY)) : 0
            onMoved: (dx,dy) => {
                root.deltaX = x + dx - (parent.width - width) * (root.alongside ? .12 : .5)
                root.deltaY = y + dy - (parent.height - height) * .52
            }
            onMaximize: { if (nativeWindow) root.resizeNotes(); else root.maximized = !root.maximized }
            onMinimize: { if (nativeWindow) root.hideNotes(); else root.minimized = true }
            onCloseNote: { if (nativeWindow) root.hideNotes(); else if (root.mobile) phone.navigate(1); else root.minimized = true }
        }
    }
    Dock {
        id: dock
        objectName: "dock"
        z: 2
        visible: !root.mobile
        notesVisible: !root.minimized
        tasks: root.tasks
        musicEnabled: root.musicEnabled
        officeVisible: root.officeVisible
        musicVisible: root.musicVisible
        filesVisible: root.filesOpen
        onTaskAction: (ident,verb) => root.taskAction(ident,verb)
        onStartPinned: key => root.launchPinned(key)
        onOptions: key => root.showTasks(key)
        x: (parent.width - width) / 2 + (root.alongside ? Math.min(root.hubWidth / 2, (parent.width - width) / 2 - 5) : 0)
        y: parent.height - height - 6
        onLaunch: destination => {
            if (destination === "Apps") root.runShortcut("apps")
            else if (destination === "Files") root.openFiles()
            else if (destination === "Office") root.requestOffice()
            else if (destination === "Music") root.requestMusic()
            else if (destination === "Settings") root.openSettings()
            else if (destination === "Notes") root.runShortcut("notes")
            else {
                const types = {"Messages":"Texts", "Mail":"Email", "Files":"Apps", "Calls":"Calls", "Calendar":"Calendar"}
                inbox.selectCategory(types[destination] || "All categories")
                root.openHub()
            }
        }
    }
    Rectangle {
        z: 3
        visible: root.peeking || (!root.mobile && root.opened && !root.alongside)
        anchors.fill: parent
        color: "#88000000"
        MouseArea { anchors.fill: parent; onClicked: root.dismiss() }
    }
    Surface {
        id: panel
        z: 4
        parent: root.mobile && !root.peeking ? phone.hubPage : root.contentItem
        enabled: !root.controlsOpen
        visible: root.mobile || root.showing
        floating: !root.mobile
        x: root.mobile ? 0 : root.margin
        y: x
        width: root.mobile ? parent.width : root.hubWidth
        height: root.mobile ? parent.height : parent.height - y - (root.alongside && dock.x < x + width + 6 ? dock.height + 16 : 3)
        color: root.mobile ? Style.light ? Style.surface : "#1e1a1b" : Style.light ? Style.surface : "#fb211d1e"
        ColumnLayout {
            anchors.fill: parent
            anchors.leftMargin: parent.width < 360 ? 15 : 22
            anchors.rightMargin: anchors.leftMargin
            anchors.topMargin: root.compact ? 4 : root.mobile ? 12 : 19
            anchors.bottomMargin: root.compact ? 4 : 12
            spacing: root.compact ? 3 : 12
            RowLayout {
                visible: !root.compact && !inbox.composing
                Layout.fillWidth: true
                spacing: 10
                MapleText { text: root.peeking ? "Peek" : "Hub"; font.pixelSize: root.mobile ? 36 : 30; emphasis: 600; font.letterSpacing: -1 }
                Rectangle {
                    visible: root.unread > 0
                    width: 23; height: 23; radius: 12; color: theme.maple
                    MapleText { anchors.centerIn: parent; text: root.unread; color: theme.canvas; font.pixelSize: 13; emphasis: 700 }
                }
                Item { Layout.fillWidth: true }
                Glyph { visible: root.mobile; symbol: "inbox"; size: 23 }
                Tool {
                    objectName: "pin"; symbol: "pin"
                    visible: root.wide && root.opened
                    selected: root.pinned
                    hint: selected ? "Unpin Hub" : "Pin Hub"
                    onClicked: root.pinned = !root.pinned
                }
                Tool {
                    id: closeButton
                    objectName: "close"
                    visible: !root.mobile
                    symbol: "x"; hint: "Close Hub"
                    onClicked: root.dismiss()
                }
            }
            HubInbox {
                id: inbox
                objectName: "hubInbox"
                theme: root.paletteTokens
                preview: root.peeking
                compact: root.compact
                Layout.fillWidth: true
                Layout.fillHeight: true
                Layout.minimumHeight: 0
            }
            Tool {
                visible: root.peeking && !root.mobile
                text: "Open Hub"
                selected: true
                onClicked: root.openHub()
            }

        }
    }

    Rectangle {
        anchors.fill: parent
        z: 5
        visible: root.controlsOpen
        color: root.mobile ? theme.canvas : "#bd191617"
        MouseArea { anchors.fill: parent; onClicked: root.setControls(false) }
        ControlCenter {
            id: controls
            objectName: "controlCenter"
            theme: root.paletteTokens
            anchors.horizontalCenter: parent.horizontalCenter
            width: Math.min(420, parent.width - 16)
            height: Math.min(implicitHeight, parent.height - 8)
            onDismiss: root.setControls(false)
            onSettingsRequested: section => root.openSettings(section)
            media: root.media
            status: root.status
            live: root.liveSession
            onControl: (key,value) => root.control(key,value)
            hasShortcutKeys: !!root.shortcuts
            onEditKeys: {
                root.setControls(false)
                root.shortcuts.edit()
            }
        }
    }

    BackEdge {
        enabled: root.mobile && !root.configuringKeys
                 && (root.inApp || root.controlsOpen || (root.opened && inbox.composing))
        onBack: root.dismiss()
    }

    footer: Rectangle {
        height: root.inApp ? (root.compact ? 20 : 26)
              : root.mobile ? (root.compact ? 64 : 93) : 20
        color: root.inApp ? notes.color : root.mobile ? theme.panel : "transparent"
        MobileBar {
            width: parent.width
            height: root.compact ? 48 : 62
            y: root.compact ? 0 : 6
            visible: root.mobile && !root.inApp
            theme: root.paletteTokens
            page: root.page
            unread: root.unread
            onNavigate: destination => {
                root.setControls(false)
                if (destination === 0 && root.page === 0) inbox.leaveReply()
                phone.navigate(destination)
            }
        }
        Rectangle {
            id: handle
            objectName: "homeHandle"
            anchors.horizontalCenter: parent.horizontalCenter
            anchors.bottom: parent.bottom
            visible: root.mobile || root.width < 1200
            anchors.bottomMargin: root.inApp ? (parent.height - height) / 2
                                : root.compact ? 5 : root.mobile ? 9 : 7
            width: 95; height: 5; radius: 3; color: root.inApp ? theme.ink : theme.muted
        }
        MouseArea {
            id: gesture
            objectName: "gesture"
            anchors.bottom: parent.bottom
            height: root.inApp ? parent.height : root.compact ? 16 : root.mobile ? 23 : parent.height
            width: parent.width
            enabled: !root.opened && !root.controlsOpen
            Accessible.ignored: !root.inApp || !enabled
            Accessible.role: Accessible.Button
            Accessible.name: "Return to Overview"
            Accessible.onPressAction: if (root.inApp && enabled) phone.navigate(1)
            property real startX
            property real startY
            property real holdY
            property bool lifted
            // A short upward swipe leaves the app. Holding previews the Hub.
            Timer {
                id: holdForPeek
                interval: 320
                onTriggered: if (gesture.pressed && gesture.lifted && root.inApp)
                                 root.peeking = true
            }
            onPressed: mouse => {
                startX = mouse.x
                startY = mouse.y
                lifted = false
            }
            onPositionChanged: mouse => {
                if (!lifted && startY - mouse.y > 40 && Math.abs(mouse.x - startX) < 48) {
                    lifted = true
                    holdY = mouse.y
                    if (root.inApp) holdForPeek.start()
                    else root.peeking = true
                } else if (lifted && startY - mouse.y < 20) {
                    holdForPeek.stop()
                    root.peeking = false
                } else if (holdForPeek.running && Math.abs(mouse.y - holdY) > 10) {
                    // Continuous slow swipes should still land in Overview.
                    holdY = mouse.y
                    holdForPeek.restart()
                }
            }
            onReleased: mouse => {
                holdForPeek.stop()
                const dx = mouse.x - startX
                const up = startY - mouse.y
                const tap = !lifted && Math.abs(startX - width / 2) <= handle.width / 2 + 12
                            && Math.abs(dx) < 10 && Math.abs(up) < 10
                if (lifted && dx > 64 && up > 32)
                    root.openHub()
                else if (root.inApp && !root.peeking && (tap || (up > 40 && Math.abs(dx) < 48)))
                    phone.navigate(1)
                root.peeking = false
            }
            onCanceled: {
                holdForPeek.stop()
                root.peeking = false
            }
        }
    }
}
