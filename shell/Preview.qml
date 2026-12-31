import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts
import "MapleUI"

ApplicationWindow {
    id: root
    width: 1280
    height: 800
    minimumWidth: 320
    minimumHeight: keyboardOpen ? 150 : 320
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
    property bool externalWorkspace: false
    property bool liveSession: false
    property var services: null
    readonly property string shellVersion: Style.version
    property var tasks: []
    property var deviceState: ({})
    property var simulated: ({wifi:true, battery:78, bluetooth:true, volume:55, brightness:70, muted:false})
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
    property bool notesRunning: false
    signal resizeNotes()
    function showOverview() { if (tablet) tabletPages.navigate(1); else phone.navigate(1) }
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
        Rectangle { anchors.fill: parent; color: root.tablet ? "#60201016" : "#5624181a"; visible: !root.desktopMode }
    }
    MapleTheme { id: theme; objectName: "theme" }
    readonly property MapleTheme paletteTokens: theme

    // A keyboard or mouse does not change a touch-first device's layout.
    signal keyboardRequested()
    property bool keyboardAvailable: false
    property bool symbolsOnly: false
    property bool keyboardOpen: false
    property bool phoneInstall: true
    readonly property bool phoneCalls: mobile && phoneInstall
    property bool touchPrimary: Qt.application.arguments.includes("--tablet")
    readonly property bool mobile: Math.min(width, height) < 600 && !shellOnly
    readonly property bool tablet: touchPrimary && !mobile && (shellOnly || Math.min(width, height) >= 600)
    readonly property bool desktopMode: !mobile && !tablet
    readonly property bool inApp: mobile && !!phone.activeApp
    readonly property bool wide: desktopMode && width >= 800
    readonly property int page: tablet ? tabletPages.currentIndex : phone.currentIndex
    property bool overlayOpen: true
    property bool pinned: true
    readonly property bool opened: !desktopMode ? page === 0 : overlayOpen
    property bool peeking: false
    readonly property bool alongside: wide && pinned && opened
    readonly property bool showing: opened || peeking
    readonly property int unread: inbox.unread
    readonly property int workTop: header.height + 8
    readonly property int workBottom: desktopMode ? footer.height + dock.height + 12 : footer.height
    readonly property int workHeight: height - workTop - workBottom
    function centredY(h) { return workTop + Math.floor((workHeight - h) / 2) }
    property bool controlsOpen: false
    property KeySetup shortcuts: null
    readonly property bool configuringKeys: shortcuts?.visible ?? false

    function togglePeek() {
        if (opened) return
        controlsOpen = false
        peeking = !peeking
    }
    function runShortcut(name) {
        if (configuringKeys) return
        if (name === "controls") {
            setControls(!controlsOpen)
            return
        }
        setControls(false)
        if (tablet && (name === "overview" || name === "apps")) {
            tabletPages.navigate(name === "apps" ? 2 : 1)
            return
        }
        if (personalNames[name]) { openPersonal(personalNames[name]); return }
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
            if (name === "calls" && !phoneCalls) return
            const categories = {texts: "Texts", calls: "Calls"}
            if (categories[name]) inbox.selectCategory(categories[name])
            openHub()
        }
    }

    function setControls(open) {
        peeking = false
        controlsOpen = open
        if (open) {
            if (tablet && tabletWorking) tabletHome()
            controls.forceActiveFocus()
        }
    }

    onMobileChanged: {
        applications.close()
        systemMenu.close()
        previewOverview.close()
        if (mobile) closeSettingsWindow()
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
        if (tablet) { tabletPages.navigate(0); return }
        if (mobile) {
            phone.navigate(0)
            inbox.forceActiveFocus()
        } else {
            overlayOpen = true
            closeButton.forceActiveFocus()
        }
    }
    function dismiss() {
        if (keyboardOpen) { keyboardRequested(); return }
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
        if (tablet) { showOverview(); return }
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
        enabled: !root.configuringKeys && !applications.visible && !previewOverview.visible
        onActivated: root.controlsOpen ? root.openHub() : root.opened ? root.dismiss() : root.openHub()
    }
    Shortcut { sequence: "Escape"; enabled: !root.configuringKeys && !applications.visible && !previewOverview.visible && (root.controlsOpen || root.showing || root.inApp || (notes.visible && notes.browsing && !root.noteHost)); onActivated: root.dismiss() }

    // The Sway session presents TaskList in its own managed window.
    Popup {
        id: previewOverview
        objectName: "previewOverview"
        parent: Overlay.overlay
        x: Math.floor((root.width - width) / 2)
        y: root.centredY(height)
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
                Layout.preferredHeight: Math.min(contentHeight, root.workHeight - 92)
                noteTitle: notes.currentTitle
                includeFiles: root.filesOpen
                includeSettings: root.settingsOpen
                onBuiltIn: name => {
                    previewOverview.close()
                    if (name === "Settings") root.openSettings()
                    else if (name === "Files") root.openFiles()
                    else root.runShortcut("notes")
                }
            }
        }
    }
    Popup {
        id: systemMenu
        objectName: "systemMenu"
        parent: Overlay.overlay
        x: Math.floor((root.width - width) / 2)
        y: root.centredY(height)
        popupType: root.liveSession ? Popup.Window : Popup.Item
        focus: true; modal: true; dim: false
        width: 252; padding: 10
        height: Math.min(root.workHeight, actions.implicitHeight + 2 * padding)
        background: Surface { radius: 16 }
        contentItem: ScrollView {
            id: menuScroll
            clip: true
            contentWidth: availableWidth
            contentHeight: actions.implicitHeight
            Column {
                id: actions
                width: menuScroll.availableWidth
                spacing: 3
                Repeater {
                    model: [["About maplOS","house"], ["Settings","settings"], ["System Update","download"],
                            ["App Market","layout-grid"], ["Lock screen","lock"],
                            ...(root.services?.remoteSession ? [] : [["Restart","restart"], ["Power Off","power"]])]
                    Tool {
                        required property var modelData
                        objectName: "system" + modelData[0]
                        text: modelData[0]; symbol: modelData[1]
                        width: parent.width; height: 43
                        enabled: text !== "Lock screen" || !!root.services
                        onActiveFocusChanged: if (activeFocus) {
                            const view = menuScroll.contentItem
                            if (y < view.contentY) view.contentY = y
                            else if (y + height > view.contentY + view.height)
                                view.contentY = y + height - view.height
                        }
                        onClicked: {
                            systemMenu.close()
                            if (symbol === "power" || symbol === "restart") {
                                powerPrompt.restart = symbol === "restart"
                                Qt.callLater(powerPrompt.open)
                            } else if (text === "Lock screen") root.services.lock()
                            else if (text === "App Market") Qt.callLater(root.openPersonal, text)
                            else Qt.callLater(root.openSettings, text === "Settings" ? "" : text)
                        }
                    }
                }
            }
        }
    }
    Popup {
        id: powerPrompt
        objectName: "powerPrompt"
        property bool restart: false
        property bool requested: false
        parent: Overlay.overlay
        x: Math.floor((root.width - width) / 2)
        y: root.centredY(height)
        popupType: root.liveSession ? Popup.Window : Popup.Item
        modal: true; focus: true; dim: false; padding: 20
        width: Math.min(408, parent.width - 32)
        height: Math.min(root.workHeight, powerBody.implicitHeight + 2 * padding)
        onOpened: { requested = false; cancelPower.forceActiveFocus() }
        background: Surface {}
        contentItem: ScrollView {
            id: powerScroll
            clip: true; contentWidth: availableWidth; contentHeight: powerBody.implicitHeight
            ColumnLayout {
                id: powerBody
                width: powerScroll.availableWidth; spacing: 14
                MapleText {
                    Layout.fillWidth: true; wrapMode: Text.Wrap; emphasis: 650; font.pixelSize: 21
                    text: powerPrompt.restart ? "Restart this computer?" : "Power off this computer?"
                }
                MapleText {
                    Layout.fillWidth: true; wrapMode: Text.Wrap; color: Style.muted
                    text: "Save your work first. All apps will close and other users’ sessions, including remote desktops, will end."
                }
                MapleText {
                    Layout.fillWidth: true; wrapMode: Text.Wrap; color: Style.accentText; font.pixelSize: 14
                    visible: !!text
                    text: !root.services ? "Power controls are disabled in the preview."
                        : powerPrompt.requested ? root.services.updateMessage
                        : root.services.softwareBusy ? "Wait for the current software task to finish." : ""
                }
                RowLayout {
                    Layout.fillWidth: true
                    Tool {
                        id: cancelPower
                        objectName: "cancelPower"
                        text: powerPrompt.requested ? "Close" : "Cancel"
                        implicitHeight: 42
                        onClicked: powerPrompt.close()
                    }
                    Item { Layout.fillWidth: true }
                    Tool {
                        objectName: "confirmPower"
                        text: powerPrompt.restart ? "Restart" : "Power Off"
                        symbol: powerPrompt.restart ? "restart" : "power"
                        implicitHeight: 42; selected: true
                        enabled: !!root.services && !root.services.remoteSession && !root.services.softwareBusy
                                 && !powerPrompt.requested
                        onClicked: {
                            powerPrompt.requested = true
                            root.services.software(powerPrompt.restart ? "restart" : "poweroff", "")
                        }
                    }
                }
            }
        }
    }
    Applications {
        id: applications
        terminalEnabled: !!root.services
        parent: Overlay.overlay
        objectName: "applications"
        x: Math.floor((root.width - width) / 2)
        y: root.centredY(height)
        popupType: root.liveSession ? Popup.Window : Popup.Item
        theme: root.paletteTokens
        officeEnabled: root.officeEnabled
        musicEnabled: root.musicEnabled
        installed: root.installedApps
        onAboutToShow: root.scanApps()
        onLaunch: (key, external) => {
            if (external) root.launchInstalled(key)
            else if (key === "settings") root.openSettings()
            else if (key === "terminal") root.services.terminal()
            else if (key === "files") root.openFiles()
            else if (key === "office") root.requestOffice()
            else if (key === "music") root.requestMusic()
            else root.runShortcut(key)
        }
    }
    Shortcut {
        sequence: "Alt+F3"
        enabled: root.desktopMode && !root.configuringKeys
        onActivated: applications.visible ? applications.close() : applications.open()
    }

    signal snapRequested(string mode)
    property bool filesOpen: false
    property bool filesMinimized: false
    property bool filesOnTop: true
    property bool paired: false
    property bool filesExpanded: false
    property real filesDx: 0
    property real filesDy: 0
    function openFiles() {
        if (mobile) { phone.launch({name:"Files"}); return }
        filesMinimized = false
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
            snapDelay.mode = "pair"
            snapDelay.restart()
        } else {
            openFiles()
            paired = true
        }
    }
    function pairSettings() {
        if (!liveSession) return
        overlayOpen = false
        requestNotes()
        snapDelay.mode = "settings-pair"
        snapDelay.restart()
    }
    Timer { id: snapDelay; property string mode: "pair"; interval: 420; onTriggered: root.snapRequested(mode) }
    Window {
        id: filesWindow
        objectName: "filesWindow"
        title: "mapl files"
        flags: Qt.FramelessWindowHint | Qt.Window
        color: "transparent"
        width: 740; height: 515
        minimumWidth: 330; minimumHeight: 300
        visible: root.liveSession && root.filesOpen && !root.filesMinimized && root.visible && !root.mobile
        onClosing: event => { event.accepted = false; root.filesOpen = false }
    }
    Files {
        id: browser
        objectName: "files"
        touch: root.tablet
        nativeWindow: root.liveSession
        backend: root.services
        mobile: root.mobile
        parent: mobile ? phone.filesPage : nativeWindow ? filesWindow.contentItem : root.contentItem
        visible: mobile ? phone.activeApp === "Files" : root.filesOpen && !root.filesMinimized
        z: root.liveSession || root.filesOnTop ? 1 : 0
        expanded: root.filesExpanded
        width: nativeWindow ? parent.width - 2 * gutter : expanded ? parent.width - 24 : root.paired ? notes.width : Math.min(750, parent.width - 38)
        height: mobile ? parent.height : nativeWindow ? parent.height - 2 * gutter : expanded || root.paired ? parent.height - dock.height - 24 : Math.min(526, parent.height - dock.height - 26)
        x: nativeWindow ? gutter : expanded || root.paired ? parent.width - width - 12 : Math.max(0,Math.min(parent.width - width,(parent.width-width)*.66 + root.filesDx))
        y: nativeWindow ? gutter : expanded || root.paired ? 12 : Math.max(0, Math.min(parent.height-height-dock.height-10, (parent.height-height)*.34 + root.filesDy))
        onZoom: {
            root.filesExpanded = !root.filesExpanded
            if (nativeWindow) root.filesExpanded ? filesWindow.showMaximized() : filesWindow.showNormal()
        }
        onMoveBy: (dx,dy) => {
            if (!root.paired && !expanded) { root.filesDx += dx; root.filesDy += dy }
        }
        onCloseFiles: {
            if (root.mobile) { phone.navigate(2); return }
            root.filesOpen = root.paired = root.filesExpanded = false
            if (nativeWindow && filesWindow.visibility === Window.Maximized) filesWindow.hide()
        }
    }
    MouseArea {
        parent: root.contentItem
        anchors.fill: parent
        z: -1
        acceptedButtons: Qt.RightButton
        enabled: root.desktopMode && !root.controlsOpen
        onClicked: mouse => {
            const pt = mapToItem(Overlay.overlay, mouse.x, mouse.y)
            desktopMenu.x = Math.max(8, Math.min(pt.x, root.width - desktopMenu.width - 10))
            desktopMenu.y = Math.max(root.workTop, Math.min(pt.y, root.height - root.workBottom - desktopMenu.height))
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

    property bool settingsOpen: false
    property bool settingsMinimized: false
    readonly property var personalNames: ({email:"Thunderbird", contacts:"Thunderbird", calendar:"Thunderbird", market:"App Market", browser:"mapl Browser"})
    property string personalTitle: ""
    function openPersonal(name) {
        if (name === "Thunderbird") { services?.thunderbird(); return }
        if (name !== "App Market" && name !== "mapl Browser") return
        if (name === "mapl Browser") { services?.browser(Style.light); return }
        scanApps()
        if (tablet) tabletPages.navigate(1)
        if (mobile) { phone.navigate(1); phone.activeApp = name }
        personalTitle = name
        if (!mobile) {
            personalWindow.requestActivate()
            Qt.callLater(market.focusSearch)
            if (liveSession) focusMarket()
        }
    }
    signal focusMarket()
    function closePersonal() {
        personalTitle = ""
        if (mobile) phone.navigate(2)
    }
    ApplicationWindow {
        id: personalWindow
        objectName: "personalWindow"
        title: "mapl " + root.personalTitle
        flags: Qt.FramelessWindowHint | Qt.Window
        transientParent: null
        color: "transparent"
        visible: root.visible && !root.mobile && !!root.personalTitle
        width: Math.min(690,root.width - 36)
        height: Math.min(570,root.workHeight)
        onClosing: close => { close.accepted = false; root.closePersonal() }
        Shortcut { sequence: "Ctrl+W"; onActivated: root.closePersonal() }
    }
    AppMarket {
        id: market
        parent: root.mobile ? phone.personalHost : personalWindow.contentItem
        anchors.fill: parent; anchors.margins: gutter
        theme: root.paletteTokens; title: root.personalTitle
        mobile: root.mobile; catalog: applications.entries
        backend: root.services
        onCloseRequested: root.closePersonal()
        onRescan: root.scanApps()
        onLaunch: (key,external) => {
            root.closePersonal()
            if (root.tablet) root.tabletLaunch(key,external)
            else applications.launch(key,external)
        }
    }
    property alias settingsWindow: preferencesWindow
    signal focusSettings()
    function closeSettingsWindow() {
        if (settingsOpen) root.requestActivate()
        settingsOpen = false
        settingsMinimized = false
    }
    function openSettings(section = "") {
        setControls(false)
        if (mobile) {
            phone.launch({name: "Settings"})
            settings.resetNavigation(section)
            return
        }
        if (tablet && page !== 1) tabletPages.navigate(1)
        if (!settingsOpen || section) settings.resetNavigation(section)
        settingsOpen = true
        settingsMinimized = false
        preferencesWindow.requestActivate()
        focusSettings()
    }
    ApplicationWindow {
        id: preferencesWindow
        objectName: "settingsWindow"
        title: "mapl Settings"
        transientParent: null
        modality: Qt.NonModal
        flags: Qt.FramelessWindowHint | Qt.Window
        color: "transparent"
        visible: root.visible && !root.mobile && root.settingsOpen && !root.settingsMinimized
        minimumWidth: 350; minimumHeight: 340
        width: Math.min(root.tablet ? 740 : 808, root.width - 44)
        height: Math.min(665, root.tablet && root.liveSession ? root.screen.height - 164 : root.height - 156)
        onClosing: event => {
            event.accepted = false
            root.closeSettingsWindow()
        }
        Shortcut { sequence: "Escape"; onActivated: settings.back() }
        Shortcut { sequence: "Ctrl+W"; onActivated: root.closeSettingsWindow() }
    }
    SettingsApp {
        id: settings
        backend: root.services
        onShowFiles: root.openFiles()
        objectName: "settingsApp"
        parent: root.mobile ? phone.settingsPage : preferencesWindow.contentItem
        anchors.fill: parent; anchors.margins: gutter
        theme: root.paletteTokens
        installed: root.installedApps
        onRefreshApps: root.scanApps()
        layoutName: root.mobile ? "Mobile" : root.tablet ? "Tablet" : "Desktop"
        displaySize: Qt.size(root.width, root.height)
        status: root.status
        live: root.liveSession
        onControl: (key,value) => root.control(key,value)
        hasShortcutKeys: !!root.shortcuts
        onEditKeys: root.shortcuts.edit()
        onPairNotes: root.pairSettings()
        onMinimize: root.settingsMinimized = true
        onDismiss: {
            if (root.mobile) phone.navigate(2)
            else root.closeSettingsWindow()
        }
    }

    header: Rectangle {
        height: root.tablet ? 48 : root.compact ? 28 : root.mobile ? 46 : 40
        color: root.mobile && !root.showing && !root.controlsOpen && !phone.activeApp && !Style.light ? "#30000000" : Style.surface
        RowLayout {
            anchors.fill: parent
            anchors.leftMargin: 18; anchors.rightMargin: 16
            spacing: root.width < 760 ? 6 : 13
            AbstractButton {
                id: brand
                objectName: "openSystemMenu"
                visible: root.desktopMode
                implicitWidth: logo.implicitWidth + 12
                implicitHeight: 34
                Layout.leftMargin: -6
                padding: 6
                hoverEnabled: true
                Accessible.name: "maplOS menu"
                onClicked: systemMenu.open()
                background: Rectangle {
                    radius: 8
                    color: systemMenu.visible ? Style.selected : brand.hovered ? theme.raised : "transparent"
                    border.color: brand.visualFocus ? theme.focus : "transparent"
                }
                contentItem: RowLayout {
                    id: logo
                    spacing: 8
                    Image { source: "maple.svg"; sourceSize: Qt.size(22, 22) }
                    Wordmark { objectName: "headerWordmark"; Accessible.ignored: true }
                }
            }
            MapleText { visible: !root.desktopMode; text: Qt.formatTime(root.now, Preferences.clock24 ? "HH:mm" : "h:mm"); emphasis: 700; font.pixelSize: 15 }
            Rectangle { visible: root.desktopMode; color: Style.rule; width: 1; height: 16 }
            Tool {
                objectName: "desktopOverview"
                visible: root.desktopMode
                symbol: "panels-top-left"
                text: "Overview"
                selected: previewOverview.visible
                onClicked: root.runShortcut("overview")
            }
            Tool {
                objectName: "hub"
                visible: root.desktopMode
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
            Tool {
                objectName: "setupEthernet"
                visible: root.desktopMode && root.liveSession && !!root.status.offlineEthernet
                symbol: "globe"
                hint: "Set up Ethernet"
                text: root.width >= 940 ? hint : ""
                onClicked: root.openSettings("Connections")
            }
            Tool {
                objectName: "toggleKeyboard"
                visible: root.keyboardAvailable && !root.symbolsOnly && !root.desktopMode && !root.externalWorkspace
                symbol: "keyboard"; hint: root.keyboardOpen ? "Hide keyboard" : "Show keyboard"
                selected: root.keyboardOpen
                Layout.preferredWidth: 48; Layout.preferredHeight: parent.height
                onClicked: root.keyboardRequested()
                focusPolicy: Qt.NoFocus
            }
            AbstractButton {
                objectName: "openControls"
                implicitWidth: icons.implicitWidth + 8
                implicitHeight: parent.height
                Accessible.name: "Control Centre"
                focusPolicy: Qt.StrongFocus
                onClicked: root.setControls(!root.controlsOpen)
                background: Rectangle { radius: 8; color: parent.hovered || parent.visualFocus ? theme.raised : "transparent" }
                contentItem: Row {
                    id: icons
                    spacing: root.mobile ? 8 : 14
                    Glyph {
                        anchors.verticalCenter: parent.verticalCenter
                        visible: root.desktopMode && root.liveSession && !root.status.network && root.status.volume === undefined && root.status.battery === undefined
                        symbol: "settings-2"
                    }
                    Glyph {
                        anchors.verticalCenter: parent.verticalCenter
                        visible: !root.liveSession || (root.desktopMode && root.status.volume !== undefined)
                        symbol: root.mobile ? "signal" : "volume-2"; opacity: root.status.muted ? .5 : 1; size: 18
                    }
                    Glyph {
                        objectName: "networkIndicator"
                        anchors.verticalCenter: parent.verticalCenter
                        visible: root.liveSession ? root.status.network === "wifi" || root.status.network === "ethernet" : !!root.status.wifi
                        symbol: root.status.network === "ethernet" ? "globe" : "wifi"
                        size: 18
                    }
                    MapleText {
                        anchors.verticalCenter: parent.verticalCenter
                        objectName: "batteryPercent"
                        visible: battery.visible
                        text: (root.status.battery ?? 0) + "%"
                        font.pixelSize: 13; emphasis: 550
                    }
                    Item {
                        id: battery
                        objectName: "batteryIndicator"
                        anchors.verticalCenter: parent.verticalCenter
                        visible: root.status.battery !== undefined
                        width: 23; height: 12
                        readonly property int level: root.status.battery ?? 0
                        Accessible.role: Accessible.StaticText
                        Accessible.name: "Battery " + level + "%"
                        Rectangle {
                            width: 20; height: 12; radius: 3
                            color: "transparent"; border.width: 1.4; border.color: Style.ink
                            Rectangle {
                                x: 2.5
                                anchors.verticalCenter: parent.verticalCenter
                                width: Math.max(0, Math.min(15, .15 * battery.level))
                                height: 7; radius: 1
                                color: battery.level >= 0 && battery.level <= 15 ? Style.accent : Style.ink
                            }
                        }
                        Rectangle { x: 21; y: 4; width: 2; height: 4; radius: 1; color: Style.ink }
                    }
                }
            }
            Rectangle { visible: root.desktopMode; color: Style.rule; width: 1; height: 16 }
            MapleText { visible: root.desktopMode; text: Qt.formatDateTime(root.now, (root.width >= 760 && Preferences.showDate ? "ddd, MMM d    " : "") + root.timeFormat); font.pixelSize: 14; emphasis: 500 }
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

    signal minimizeTabletApps()
    property bool tabletMediaVisible: false
    readonly property bool tabletWorking: tablet && (!minimized || (filesOpen && !filesMinimized)
        || (settingsOpen && !settingsMinimized) || !!personalTitle || tabletMediaVisible
        || (!externalWorkspace && tasks.some(group => group.windows.some(win => win.visible && !win.hidden))))
    function tabletHome() {
        if (!tablet) return
        minimized = filesMinimized = settingsMinimized = true
        personalTitle = ""
        minimizeTabletApps()
        if (externalWorkspace) return
        for (const group of tasks)
            for (const win of group.windows)
                if (win.visible && !win.hidden) taskAction(win.id, "hide")
    }
    function tabletLaunch(key, external) {
        if (["texts", "calls", "hub"].includes(key)) { runShortcut(key); return }
        if (tabletPages.currentIndex !== 1) tabletPages.setCurrentIndex(1)
        if (external) launchInstalled(key)
        else if (key === "office") requestOffice()
        else if (key === "music") requestMusic()
        else if (key === "settings") openSettings()
        else if (key === "terminal") services.terminal()
        else if (key === "files") openFiles()
        else runShortcut(key)
    }
    onTabletChanged: if (tablet) {
        minimized = true
        overlayOpen = false
        Qt.callLater(scanApps)
    }
    TabletHome {
        id: tabletPages
        objectName: "tabletPages"
        anchors.fill: parent
        visible: root.tablet
        enabled: !root.controlsOpen
        shell: root
        inbox: inbox
        catalog: applications.entries.concat([
            {name:"Messages",key:"texts",icon:"message-circle",tone:0}
        ]).sort((a,b) => a.name.localeCompare(b.name))
        working: root.tabletWorking
        onLaunch: (key, external) => root.tabletLaunch(key, external)
    }
    MobilePages {
        id: phone
        showCalls: root.phoneCalls
        installed: root.installedApps
        onRefreshApps: root.scanApps()
        onPersonalRequested: name => root.openPersonal(name)
        onLaunchExternal: key => root.launchInstalled(key)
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
            touch: root.tablet && !root.externalWorkspace
            nativeWindow: !!root.noteHost
            maximized: nativeWindow ? Window.window?.visibility === Window.Maximized : root.maximized
            width: nativeWindow || !floating ? parent.width - 2 * gutter : root.paired ? Math.floor((parent.width - 36)/2) : Math.min(parent.width - 16, root.width >= 1200 ? 540 : 492)
            height: nativeWindow || !floating ? parent.height - 2 * gutter : root.paired ? parent.height - 2 : Math.min(parent.height - 24, 514)
            x: floating && !nativeWindow && root.paired ? 12 : floating && !nativeWindow ? Math.max(0, Math.min(parent.width - width,
                (parent.width - width) * (root.alongside ? .12 : .5) + root.deltaX)) : gutter
            y: floating && !nativeWindow && root.paired ? 12 : floating && !nativeWindow ? Math.max(0, Math.min(parent.height - height, (parent.height - height) * .52 + root.deltaY)) : gutter
            onMoved: (dx,dy) => {
                root.deltaX = x + dx - (parent.width - width) * (root.alongside ? .12 : .5)
                root.deltaY = y + dy - (parent.height - height) * .52
            }
            onMaximize: { if (nativeWindow) root.resizeNotes(); else root.maximized = !root.maximized }
            onMinimize: { root.notesRunning = true; if (nativeWindow) root.hideNotes(); else root.minimized = true }
            onCloseNote: { root.notesRunning = false; if (nativeWindow) root.hideNotes(); else if (root.mobile) phone.navigate(1); else root.minimized = true }
        }
    }
    Dock {
        id: dock
        objectName: "dock"
        z: 2
        visible: root.desktopMode
        notesVisible: root.notesRunning || !root.minimized
        tasks: root.tasks
        musicEnabled: root.musicEnabled
        officeVisible: root.officeVisible
        musicVisible: root.musicVisible
        filesVisible: root.filesOpen
        personal: root.personalTitle
        settingsVisible: root.settingsOpen
        onTaskAction: (ident,verb) => root.taskAction(ident,verb)
        onStartPinned: key => root.launchPinned(key)
        onOptions: key => root.showTasks(key)
        x: (parent.width - width) / 2 + (root.alongside ? Math.min(root.hubWidth / 2, (parent.width - width) / 2 - 5) : 0)
        y: parent.height - height - 6
        onLaunch: destination => {
            if (destination === "Apps") root.runShortcut("apps")
            else if (["Thunderbird","App Market"].includes(destination)) root.openPersonal(destination)
            else if (destination === "Files") root.openFiles()
            else if (destination === "Office") root.requestOffice()
            else if (destination === "Music") root.requestMusic()
            else if (destination === "Settings") root.openSettings()
            else if (destination === "Notes") root.runShortcut("notes")
            else {
                inbox.selectCategory("All categories")
                root.openHub()
            }
        }
    }
    Rectangle {
        z: 3
        anchors.bottomMargin: root.desktopMode ? dock.height + 12 : 0
        visible: root.peeking || (root.desktopMode && root.opened && !root.alongside)
        anchors.fill: parent
        color: "#88000000"
        MouseArea { anchors.fill: parent; onClicked: root.dismiss() }
    }
    Surface {
        id: panel
        z: 4
        parent: root.tablet ? tabletPages.hubHost : root.mobile && !root.peeking ? phone.hubPage : root.contentItem
        enabled: !root.controlsOpen
        visible: !root.desktopMode || root.showing
        floating: root.desktopMode
        x: root.desktopMode ? root.margin : 0
        y: x
        width: root.desktopMode ? root.hubWidth : parent.width
        height: !root.desktopMode ? parent.height : parent.height - y - (dock.x < x + width + 6 ? dock.height + 16 : 3)
        color: root.mobile ? Style.light ? Style.surface : "#1e1a1b" : Style.light ? Style.surface : "#fb211d1e"
        ColumnLayout {
            anchors.fill: parent
            anchors.leftMargin: root.tablet ? 4 : parent.width < 360 ? 15 : 22
            anchors.rightMargin: anchors.leftMargin
            anchors.topMargin: root.tablet ? 4 : root.compact ? 4 : root.mobile ? 12 : 19
            anchors.bottomMargin: root.compact ? 4 : 12
            spacing: root.compact ? 3 : 12
            RowLayout {
                visible: !root.compact && !inbox.composing
                Layout.fillWidth: true
                spacing: 10
                MapleText { text: root.tablet ? inbox.category : root.peeking ? "Peek" : "Hub"; font.pixelSize: root.mobile ? 36 : 30; emphasis: 600; font.letterSpacing: -1 }
                Rectangle {
                    readonly property int total: root.tablet ? inbox.categoryUnread : root.unread
                    visible: total > 0 && Preferences.badges && !Preferences.quiet
                    width: 23; height: 23; radius: 12; color: theme.maple
                    MapleText { anchors.centerIn: parent; text: parent.total; color: theme.canvas; font.pixelSize: 13; emphasis: 700 }
                }
                Item { Layout.fillWidth: true }
                Glyph { visible: root.mobile; symbol: "inbox"; size: 23 }
                Tool {
                    visible: root.tablet && !root.keyboardOpen
                    objectName: "tabletSort"
                    implicitHeight: 48
                    text: panel.width > 390 ? (inbox.grouped ? "By type" : "Newest") : ""
                    symbol: inbox.grouped ? "arrow-down-a-z" : "arrow-down-wide-narrow"
                    hint: inbox.grouped ? "Sort by newest" : "Sort by category"
                    onClicked: inbox.grouped = !inbox.grouped
                }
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
                    visible: root.desktopMode
                    symbol: "x"; hint: "Close Hub"
                    onClicked: root.dismiss()
                }
            }
            HubInbox {
                id: inbox
                showCalls: root.phoneCalls
                showTexts: !root.desktopMode || events.some(e => e.source === "sms")
                backend: root.services
                live: root.liveSession
                onManage: root.openSettings("Hub")
                objectName: "hubInbox"
                theme: root.paletteTokens
                tablet: root.tablet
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
        anchors.bottomMargin: root.desktopMode ? dock.height + 12 : 0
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
        height: root.tablet ? (root.keyboardOpen ? 26 : 98) : root.inApp ? (root.compact ? 20 : 26)
              : root.mobile ? (root.compact ? 64 : 93) : 20
        color: root.inApp ? notes.color : root.mobile ? theme.panel : "transparent"
        Surface {
            visible: root.tablet && !root.keyboardOpen
            anchors.horizontalCenter: parent.horizontalCenter
            width: Math.min(670, parent.width - 32); height: 72
            radius: 24; color: Style.panel
            RowLayout {
                anchors.fill: parent; anchors.margins: 6; spacing: 6
                MobileBar {
                    Layout.fillWidth: true; Layout.fillHeight: true
                    theme: root.paletteTokens
                    page: root.tabletWorking ? -1 : root.page
                    unread: root.unread
                    objectName: "tabletNavigation"
                    prefix: "tabletTab"
                    onNavigate: destination => { root.setControls(false); tabletPages.navigate(destination) }
                }
                Rectangle { width: 1; height: 38; color: Style.rule }
                Repeater {
                    model: applications.entries.filter(e => !e.external && ["files","notes","music","office","settings"].includes(e.key))
                    AbstractButton {
                        required property var modelData
                        objectName: "tabletPin-" + modelData.key
                        Accessible.name: modelData.name
                        Layout.preferredWidth: 52; Layout.fillHeight: true
                        onClicked: { root.setControls(false); root.tabletLaunch(modelData.key, false) }
                        background: Tile {
                            size: 46; appKey: modelData.key; symbol: modelData.icon; tone: modelData.tone
                            anchors.centerIn: parent
                            width: size; height: size
                            border.color: parent.visualFocus ? Style.focus : Style.rule
                        }
                    }
                }
            }
        }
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
            visible: root.tablet || root.mobile || root.width < 1200
            anchors.bottomMargin: root.inApp ? (parent.height - height) / 2
                                : root.compact ? 5 : root.mobile ? 9 : 7
            width: 95; height: 5; radius: 3; color: root.inApp ? theme.ink : theme.muted
        }
        MouseArea {
            id: gesture
            objectName: "gesture"
            anchors.bottom: parent.bottom
            height: root.tablet ? 26 : root.inApp ? parent.height : root.compact ? 16 : root.mobile ? 23 : parent.height
            width: parent.width
            enabled: (root.tablet || !root.opened) && !root.controlsOpen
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
                    else if (!root.tablet) root.peeking = true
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
                if (root.tablet && (tap || (up > 40 && Math.abs(dx) < 48))) root.showOverview()
                else if (lifted && dx > 64 && up > 32)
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
