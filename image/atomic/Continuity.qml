import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts
import "MapleUI"

Preview {
    id: handset
    title: "Maple Handset"
    width: 358
    height: 360
    property bool docked: false
    property bool standalone: false
    readonly property var workspace: docked ? desktop : handset
    shellOnly: standalone
    externalWorkspace: docked
    signal layoutRequested()
    signal notesFocusRequested()
    noteHost: docked || standalone ? app.contentItem : null
    SessionState {
        id: state
        shell: handset
        onReadyChanged: if (ready && !book.hasNote) handset.minimized = true
    }

    liveSession: true
    tabletMediaVisible: !docked && (musicWindow.visible || officeWindow.visible)
    onMinimizeTabletApps: if (!docked) {
        musicMinimized = true
        officeMinimized = true
    }
    readonly property bool officeLight: Style.light
    property var officeBackend: null
    property bool officeMinimized: true
    officeEnabled: !!officeBackend
    officeTitle: office.documentName
    signal focusOffice()
    onOfficeBack: office.back()
    onRequestOffice: {
        if (officeWindow.active && officeWindow.visible) {
            officeMinimized = true
            return
        }
        officeVisible = true
        officeMinimized = false
        if (!standalone && !docked) showOffice()
        else focusOffice()
    }
    property ApplicationWindow writerWindow: ApplicationWindow {
        id: officeWindow
        objectName: "officeWindow"
        title: "mapl office"
        flags: Qt.FramelessWindowHint | Qt.Window
        color: "transparent"
        width: 710; height: 560
        minimumWidth: 320; minimumHeight: 300
        visible: handset.officeVisible && !handset.officeMinimized && (handset.standalone || handset.docked)
        onVisibleChanged: if (visible) handset.focusOffice()
        onClosing: event => {
            event.accepted = false
            handset.officeBackend.flush()
            handset.officeVisible = false
        }
        Shortcut { sequence: "Escape"; onActivated: office.back() }
    }
    property Office officePane: Office {
        id: office
        objectName: "officePane"
        parent: mobile ? handset.officePage : officeWindow.contentItem
        anchors.fill: parent; anchors.margins: gutter
        mobile: !handset.docked && !handset.standalone
        backend: handset.officeBackend
        onMinimize: handset.officeMinimized = true
        onDismiss: {
            if (mobile) handset.showOverview()
            else officeWindow.close()
        }
    }
    property var player: null
    property bool musicOpen: false
    property bool musicMinimized: true
    media: player
    musicEnabled: !!player
    musicVisible: musicOpen
    onRequestMusic: {
        if (musicOpen && !musicMinimized && musicWindow.active) {
            musicMinimized = true
            return
        }
        musicOpen = true
        musicMinimized = false
        if (mobile && !docked) showMusic()
        else focusPlayer()
    }
    property Window playerWindow: Window {
        id: musicWindow
        objectName: "musicWindow"
        title: "Maple Music"
        flags: Qt.FramelessWindowHint | Qt.Window
        width: 690; height: 535
        minimumWidth: 320; minimumHeight: 300
        color: "transparent"
        visible: handset.musicOpen && !handset.musicMinimized && (handset.standalone || handset.docked)
        onVisibleChanged: if (visible) handset.focusPlayer()
        onClosing: event => {
            event.accepted = false
            handset.player.stop()
            handset.musicOpen = false
        }
    }
    property Music musicPane: Music {
        id: music
        parent: mobile ? handset.musicPage : musicWindow.contentItem
        anchors.fill: parent; anchors.margins: gutter
        player: handset.player
        mobile: !handset.docked && !handset.standalone
        onMinimize: handset.musicMinimized = true
        onDismiss: {
            if (mobile) handset.showOverview()
            else musicWindow.close()
        }
    }

    signal focusPlayer()
    signal pinAction(string key)
    function toggleTasks() {
        if ((mobile || tablet) && !docked) showOverview()
        else if (overview.visible) overview.hide()
        else showTasks("")
    }
    onShowTasks: key => {
        overview.filterKey = key
        overview.show()
        overview.requestActivate()
    }
    property Window overviewWindow: Window {
        id: overview
        title: "Maple Overview"
        objectName: "taskOverview"
        flags: Qt.FramelessWindowHint | Qt.Window
        color: "transparent"
        width: Math.min(470, handset.workspace.width - 32)
        height: Math.min(540, handset.workspace.workHeight)
        property string filterKey: ""
        readonly property var filtered: filterKey ? handset.tasks.filter(g => g.key === filterKey) : handset.tasks
        readonly property var choice: filterKey && filtered.length ? filtered[0] : null
        onFilteredChanged: if (visible && filterKey && !filtered.length) hide()
        Shortcut { sequence: "Escape"; onActivated: overview.hide() }
        Surface {
            anchors.fill: parent
            ColumnLayout {
                anchors.fill: parent
                anchors.margins: 18
                spacing: 12
                RowLayout {
                    Layout.fillWidth: true
                    MapleText { Layout.fillWidth:true; elide: Text.ElideRight; text: overview.choice?.label || "Overview"; font.pixelSize: 24; emphasis: 600 }
                    Tool {
                        symbol: "pin"
                        visible: !!overview.choice?.pinnable
                        selected: !!overview.choice?.pinned
                        hint: selected ? "Unpin from Dock" : "Pin to Dock"
                        onClicked: handset.pinAction(overview.filterKey)
                    }
                    Tool { symbol: "x"; hint: "Close Overview"; onClicked: overview.hide() }
                }
                TaskList {
                    Layout.fillWidth: true
                    Layout.fillHeight: true
                    noteTitle: handset.notebook.currentTitle
                    groups: overview.filtered
                    includeNotes: !overview.filterKey
                    includeSettings: !overview.filterKey && handset.workspace.settingsOpen
                    includeFiles: !overview.filterKey && handset.workspace.filesOpen
                    includeOffice: !overview.filterKey && handset.officeVisible
                    officeTitle: handset.officeTitle
                    includeMusic: !overview.filterKey && handset.musicOpen
                    onBuiltIn: name => {
                        overview.hide()
                        if (name === "Notes") handset.requestNotes()
                        else if (name === "Settings") handset.workspace.openSettings()
                        else if (name === "Files") handset.workspace.openFiles()
                        else if (name === "Office") handset.requestOffice()
                        else handset.requestMusic()
                    }
                    onChoose: (ident,verb) => {
                        if (verb === "focus") overview.hide()
                        handset.taskAction(ident,verb)
                    }
                }
                Tool {
                    visible: !!overview.choice && !overview.choice.windows.length
                    text: "Open application"
                    onClicked: { overview.hide(); handset.launchPinned(overview.filterKey) }
                }
            }
        }
    }

    function dock() {
        standalone = false
        if (docked) return
        officeMinimized = !officeActive
        musicMinimized = !musicActive
        showOverview()
        docked = true
        desktop.minimized = !musicMinimized || !officeMinimized
        layoutRequested()
    }
    function undock(singleDesktop) {
        standalone = singleDesktop
        if (!docked) return
        const writing = officeWindow.active || (officeVisible && !officeMinimized && desktop.minimized)
        const editing = !desktop.minimized
        docked = false
        if (singleDesktop) minimized = !editing
        else if (writing) showOffice()
        else if (musicOpen && !musicMinimized) showMusic()
        else if (editing) editNote()
        else showOverview()
    }
    function activateEditor() {
        workspace.minimized = false
        note.forceActiveFocus()
        notesFocusRequested()
    }
    onRequestNotes: activateEditor()
    onHideNotes: workspace.minimized = true
    onResizeNotes: {
        if (app.visibility === Window.Maximized) app.showNormal()
        else app.showMaximized()
    }

    property Preview desktopWindow: Preview {
        id: desktop
        touchPrimary: false
        liveSession: true
        services: handset.services
        deviceState: handset.deviceState
        onFocusSettings: handset.focusSettings()
        onFocusMarket: handset.focusMarket()
        onSnapRequested: mode => handset.snapRequested(mode)
        onDeviceRequest: (key, value) => handset.deviceRequest(key, value)
        tasks: handset.tasks
        installedApps: handset.installedApps
        onScanApps: handset.scanApps()
        onLaunchInstalled: key => handset.launchInstalled(key)
        officeEnabled: handset.officeEnabled
        officeVisible: handset.officeVisible
        officeTitle: handset.officeTitle
        onRequestOffice: handset.requestOffice()
        musicEnabled: handset.musicEnabled
        musicVisible: handset.musicVisible
        media: handset.player
        onRequestMusic: handset.requestMusic()
        onTaskAction: (ident,verb) => handset.taskAction(ident,verb)
        onLaunchPinned: key => handset.launchPinned(key)
        onShowTasks: key => handset.showTasks(key)
        title: "Maple Desktop"
        visible: handset.docked
        shellOnly: true
        notesRunning: handset.notesRunning
        onRequestNotes: handset.activateEditor()
        onHideNotes: minimized = true
        onClosing: event => { event.accepted = false }
    }

    property ApplicationWindow notesWindow: ApplicationWindow {
        id: app
        title: "Maple Notes"
        objectName: "notesWindow"
        flags: Qt.Window | Qt.FramelessWindowHint
        color: "transparent"
        visible: (handset.docked || handset.standalone) && !handset.workspace.minimized
        width: 552
        height: 546
        minimumWidth: 330
        minimumHeight: 310
        onVisibleChanged: if (visible) handset.layoutRequested()
        onClosing: event => {
            event.accepted = false
            handset.notesRunning = false
            handset.workspace.minimized = true
        }
        Shortcut { sequence: "Ctrl+Shift+H"; onActivated: {
            if (handset.workspace.opened) handset.workspace.dismiss()
            else handset.workspace.openHub()
        } }
        Shortcut { sequence: "Escape"; onActivated: {
            if (handset.notebook.browsing) handset.notebook.resume()
            else if (app.visibility === Window.Maximized) app.showNormal()
            else if (handset.workspace.opened) handset.workspace.dismiss()
        } }
        Shortcut { sequence: "Ctrl+Shift+Q"; onActivated: { state.flush(); Qt.quit() } }
    }
}
