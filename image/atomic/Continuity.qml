import QtQuick
import QtQuick.Controls.Basic

Preview {
    id: handset
    title: "Maple Handset"
    width: 358
    height: 360
    property bool docked: false
    property bool standalone: false
    readonly property var workspace: docked ? desktop : handset
    shellOnly: standalone
    signal layoutRequested()
    signal notesFocusRequested()
    noteHost: docked || standalone ? app.contentItem : null
    SessionState { id: state; shell: handset }

    function dock() {
        standalone = false
        if (docked) return
        showOverview()
        docked = true
        desktop.minimized = false
        layoutRequested()
    }
    function undock(singleDesktop) {
        standalone = singleDesktop
        if (!docked) return
        const editing = !desktop.minimized
        docked = false
        if (singleDesktop) minimized = !editing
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
        if (app.visibility === Window.FullScreen) app.showNormal()
        else app.showFullScreen()
    }

    property Preview desktopWindow: Preview {
        id: desktop
        title: "Maple Desktop"
        visible: handset.docked
        shellOnly: true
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
            handset.workspace.minimized = true
        }
        Shortcut { sequence: "Ctrl+Shift+H"; onActivated: {
            if (handset.workspace.opened) handset.workspace.dismiss()
            else handset.workspace.openHub()
        } }
        Shortcut { sequence: "Escape"; onActivated: {
            if (app.visibility === Window.FullScreen) app.showNormal()
            else if (handset.workspace.opened) handset.workspace.dismiss()
        } }
        Shortcut { sequence: "Ctrl+Shift+Q"; onActivated: { state.flush(); Qt.quit() } }
    }
}
