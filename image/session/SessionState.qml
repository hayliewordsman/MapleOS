import QtQuick
import QtCore

// Only the guest session opts into local storage. Ordinary previews are disposable.
Item {
    id: state
    objectName: "sessionState"
    required property var shell
    property bool ready: false
    Settings {
        id: store
        location: StandardPaths.writableLocation(StandardPaths.GenericConfigLocation)
                  + "/MapleOS/notes.ini"
        category: "FieldNotes"
    }
    function restore() {
        const saved = store.value("text", null)
        const editor = shell.note
        if (saved !== null && saved !== undefined) {
            editor.text = String(saved)
            editor.cursorPosition = Math.max(0, Math.min(editor.length,
                                            Number(store.value("cursor", 0))))
            shell.checkedItems = Number(store.value("checkedItems", 1)) & 7
            console.log("MapleOS: draft restored")
        }
        ready = true
        console.log("MapleOS: shell ready")
    }
    function flush() {
        if (!ready) return
        debounce.stop()
        store.setValue("text", shell.note.text)
        store.setValue("cursor", shell.note.cursorPosition)
        store.setValue("checkedItems", shell.checkedItems)
        store.sync()
    }
    Timer { id: debounce; interval: 400; onTriggered: state.flush() }
    Connections {
        target: state.shell.note
        function onTextChanged() { if (state.ready) debounce.restart() }
        function onCursorPositionChanged() { if (state.ready) debounce.restart() }
    }
    Connections {
        target: state.shell
        function onCheckedItemsChanged() { if (state.ready) debounce.restart() }
    }
    Shortcut { sequence: "Ctrl+Shift+Q"; onActivated: { state.flush(); Qt.quit() } }
    Component.onCompleted: Qt.callLater(restore)
}
