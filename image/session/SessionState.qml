import QtQuick
import QtCore

// Only the guest session opts into local storage. Ordinary previews are disposable.
Item {
    id: state
    objectName: "sessionState"
    required property var shell
    readonly property var book: shell.notebook
    property bool ready: false
    Settings {
        id: store
        location: StandardPaths.writableLocation(StandardPaths.GenericConfigLocation)
                  + "/MapleOS/notes.ini"
        category: "FieldNotes"
    }
    function valid(row) {
        return row && typeof row.title === "string" && typeof row.body === "string"
                && typeof row.date === "string" && Number.isInteger(row.cursor)
                && row.cursor >= 0 && Number.isInteger(row.checks) && row.checks >= 0 && row.checks <= 7
    }
    function restore() {
        // Record zero keeps the original keys, including empty text, across a rollback.
        const first = book.blank()
        const saved = store.value("text", null)
        const existing = saved !== null && saved !== undefined && Number(store.value("empty", 0)) !== 1
        if (existing) {
            first.body = String(saved)
            first.cursor = Math.max(0, Number(store.value("cursor", 0)) || 0)
            first.checks = Number(store.value("checkedItems", 1)) & 7
            console.log("MapleOS: draft restored")
        }
        first.title = String(store.value("title", first.title))
        first.date = String(store.value("date", first.date))
        let rows = []
        try {
            rows = JSON.parse(store.value("libraryV1", "[]"))
            if (!Array.isArray(rows) || !rows.every(valid)) throw Error("Invalid notebook")
        } catch (error) {
            // Never save a partial library over an unreadable file.
            book.storageWarning = "Could not read notes.ini. Autosave is off. Back up the file before recovery."
            rows = []
        }
        book.records = existing ? [first].concat(rows) : rows
        const active = Number(store.value("active", 0))
        book.load(Number.isInteger(active) && active >= 0 && active < book.records.length ? active : 0)
        ready = true
        console.log("MapleOS: shell ready")
    }
    function flush() {
        if (!ready || book.storageWarning) return
        debounce.stop()
        const rows = book.snapshot()
        // A cleared library must stay empty even on versions where Qt Settings
        // has no remove(). Scrub the legacy first record as well as the array.
        const first = rows[0] || book.blank()
        store.setValue("empty", rows.length ? 0 : 1)
        store.setValue("date", first.date)
        store.setValue("text", first.body)
        store.setValue("title", first.title)
        store.setValue("cursor", first.cursor)
        store.setValue("checkedItems", first.checks)
        store.setValue("libraryV1", JSON.stringify(rows.slice(1)))
        store.setValue("active", book.current)
        store.sync()
    }
    Timer { id: debounce; interval: 400; onTriggered: state.flush() }
    Connections {
        target: state.shell.note
        function onTextChanged() { if (state.ready) debounce.restart() }
        function onCursorPositionChanged() { if (state.ready) debounce.restart() }
    }
    Connections {
        target: state.book
        function onDeleted() { state.flush() }
        function onCheckedItemsChanged() { if (state.ready) debounce.restart() }
        function onCurrentChanged() { if (state.ready) debounce.restart() }
        function onTitleChanged() { if (state.ready) debounce.restart() }
    }
    Connections {
        target: Qt.application
        function onAboutToQuit() { state.flush() }
    }
    Shortcut { sequence: "Ctrl+Shift+Q"; onActivated: { state.flush(); Qt.quit() } }
    Component.onCompleted: Qt.callLater(restore)
}
