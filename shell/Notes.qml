import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts
import "MapleUI"

Surface {
    id: notes
    required property MapleTheme theme
    required property bool mobile
    property bool touch: false
    property bool nativeWindow: false
    required property bool maximized
    readonly property bool compact: mobile && height < 370
    property alias editor: editor
    property int checkedItems: 0
    property var exporter: null
    property bool browsing: false
    property bool importing: false
    property int current: 0
    property var records: []
    readonly property string currentTitle: titleField.text.trim() || "Untitled"
    property alias title: titleField.text
    property string dateLabel: Qt.formatDate(new Date(), "dddd, MMMM d")
    property string storageWarning: ""
    readonly property bool hasNote: current < records.length || title.length > 0 || editor.text.length > 0
    signal deleted()
    function blank() {
        return {title:"", body:"", cursor:0, checks:0, date:Qt.formatDate(new Date(), "dddd, MMMM d")}
    }
    function removeCurrent() {
        if (!hasNote || storageWarning) return
        const remaining = snapshot()
        remaining.splice(current, 1)
        records = remaining
        titleField.clear()
        editor.clear()
        load(Math.max(0, Math.min(current, remaining.length - 1)))
        notice.stop()
        deleted()
        if (!remaining.length) browse()
    }

    function snapshot() {
        const result = records.slice()
        if (!hasNote) return result
        result[current] = {title: title, body: editor.text, cursor: editor.cursorPosition,
                           checks: checkedItems, date: dateLabel}
        return result
    }
    function load(index) {
        const saved = records[index] || blank()
        if (index !== current) { titleField.clear(); editor.clear() }
        current = index
        title = saved.title
        titleField.cursorPosition = 0
        dateLabel = saved.date
        checkedItems = saved.checks
        editor.text = saved.body
        editor.cursorPosition = Math.min(saved.cursor, editor.length)
        scroller.contentItem.contentY = 0
        Qt.callLater(editor.revealCaret)
    }
    function browse() {
        records = snapshot()
        browsing = true
        library.reset()
    }
    function resume() {
        if (importing) { importing = false; return }
        browsing = false
        editor.forceActiveFocus()
    }
    function choose(index) {
        if (index !== current) load(index)
        resume()
    }
    function create(heading = "", text = "") {
        const next = snapshot()
        if (heading || text) next.push(Object.assign(blank(), {title:heading, body:text}))
        records = next
        load(heading || text ? next.length - 1 : next.length)
        browsing = false
        importing = false
        if (heading) editor.forceActiveFocus()
        else titleField.forceActiveFocus()
    }
    function exportCopy() {
        message.text = exporter.writeCopy(currentTitle, editor.text)
        notice.restart()
    }
    onCurrentChanged: notice.stop()
    signal minimize()
    signal maximize()
    signal closeNote()
    signal moved(real dx, real dy)
    floating: !mobile && !maximized
    color: Style.paper

    Popup {
        id: confirmation
        parent: Overlay.overlay
        anchors.centerIn: parent
        modal: true; focus: true
        padding: 18
        width: Math.min(332, parent.width - 32)
        background: Surface { color: Style.panel }
        contentItem: ColumnLayout {
            spacing: 12
            MapleText { text: "Delete note?"; font.pixelSize: 21; emphasis: 600 }
            MapleText {
                text: notes.currentTitle; Layout.fillWidth: true
                elide: Text.ElideRight; emphasis: 600; color: Style.accent
            }
            MapleText {
                text: "This can’t be undone. Exported copies will stay in Documents."
                color: Style.muted; Layout.fillWidth: true; wrapMode: Text.Wrap
            }
            RowLayout {
                Layout.alignment: Qt.AlignRight
                Tool { objectName: "keepNote"; text: "Cancel"; focus: true; onClicked: confirmation.close() }
                Tool {
                    objectName: "confirmDeleteNote"; text: "Delete"; selected: true
                    onClicked: { confirmation.close(); notes.removeCurrent() }
                }
            }
        }
    }
    ColumnLayout {
        anchors.fill: parent
        spacing: 0
        MapleBar {
            touch: notes.touch
            Layout.fillWidth:true
            Layout.preferredHeight: notes.mobile && !notes.compact ? 50 : implicitHeight
            Layout.maximumHeight: implicitHeight
            Layout.minimumHeight: 36
            label: notes.importing ? "Import text" : notes.browsing ? "All notes" : "Notes"
            glyph:"notebook-pen"
            accent:notes.theme.maple
            expanded:notes.maximized
            compact:notes.compact
            mobile:notes.mobile
            onMinimize: notes.minimize()
            onResizeWindow: notes.maximize()
            onCloseWindow: notes.mobile && notes.browsing ? notes.resume() : notes.closeNote()
            onStartMove: if(notes.nativeWindow) notes.Window.window.startSystemMove()
            onMoveWindow:(dx,dy)=>{if(!notes.nativeWindow&&!notes.maximized)notes.moved(dx,dy)}
        }
        Rectangle { Layout.fillWidth: true; height: 1; color: Style.rule }
        MapleText {
            visible: !!notes.storageWarning
            Layout.fillWidth: true
            text: notes.storageWarning
            color: Style.amber
            font.pixelSize: 13; wrapMode: Text.Wrap; padding: 6
        }
        RowLayout {
            Layout.fillWidth: true
            visible: !notes.importing || !notes.mobile
            Layout.leftMargin: 8; Layout.rightMargin: 10
            Layout.preferredHeight: notes.compact ? 40 : 52
            Tool {
                visible: !notes.mobile || !notes.browsing
                objectName: "browseNotes"
                symbol: notes.browsing ? "arrow-left" : "book-open"
                text: notes.browsing ? "Back" : "All notes"
                tint: Style.accent
                onClicked: notes.browsing ? notes.resume() : notes.browse()
            }
            MapleText {
                visible: notes.mobile && notes.browsing && !notes.exporter
                Layout.leftMargin: 12; font.pixelSize: 14; color: Style.muted
                text: library.results.length === 1 ? "1 note" : library.results.length + " notes"
            }
            Item { Layout.fillWidth: true; visible: !notes.browsing || !notes.mobile || !notes.exporter }
            Tool {
                visible: !!notes.exporter && notes.browsing && !notes.importing
                objectName: "importNote"
                symbol: "folder"; text: notes.width < 400 ? "Import" : "Import text"
                tint: Style.accent
                onClicked: { picker.refresh(); notes.importing = true }
            }
            Item { Layout.fillWidth: true; visible: notes.browsing && notes.mobile && !!notes.exporter }
            Tool {
                visible: !notes.browsing && notes.hasNote
                enabled: !notes.storageWarning
                objectName: "deleteNote"
                text: "Delete"; hint: "Delete note"
                tint: Style.accent
                onClicked: confirmation.open()
            }
            Tool {
                objectName: "newNote"
                symbol: "notebook-pen"; text: "New note"
                selected: true
                onClicked: notes.create()
            }
        }
        NoteImport {
            id: picker
            visible: notes.importing
            documents: notes.exporter
            Layout.fillWidth: true; Layout.fillHeight: true; Layout.minimumHeight: 0
            Layout.margins: notes.compact ? 10 : 18
            onImported: (heading, body) => notes.create(heading, body)
        }
        NoteLibrary {
            id: library
            visible: notes.browsing && !notes.importing
            Layout.fillWidth: true; Layout.fillHeight: true; Layout.minimumHeight: 0
            entries: notes.records
            current: notes.current
            compact: notes.compact
            onChosen: index => notes.choose(index)
        }
        ScrollView {
            id: scroller
            visible: !notes.browsing
            Layout.fillWidth: true; Layout.fillHeight: true
            Layout.minimumHeight: 0
            clip: true
            contentWidth: availableWidth
            onHeightChanged: Qt.callLater(editor.revealCaret)
            Column {
                width: parent.width
                spacing: 0
                readonly property int margin: notes.compact ? 18 : Math.max(19, Math.min(42, width * .08))
                Item { width: 1; height: notes.compact ? 10 : 19 }
                MapleText {
                    leftPadding: parent.margin
                    text: notes.dateLabel.toUpperCase()
                    font.pixelSize: 12; emphasis: 600; font.letterSpacing: 1.8
                    color: notes.theme.maple
                }
                Item { width: 1; height: notes.compact ? 4 : 13 }
                TextField {
                    id: titleField
                    x: parent.margin
                    width: parent.width - 2 * x
                    padding: 0
                    font.family: Style.serif; font.pixelSize: notes.compact ? 30 : notes.width < 400 ? 36 : 40
                    font.variableAxes: Style.noteAxes
                    objectName: "noteTitle"
                    Accessible.name: "Note title"
                    font.letterSpacing: -1.1
                    color: Style.ink; selectionColor: Style.selected
                    selectedTextColor: Style.ink
                    placeholderText: "Untitled"
                    placeholderTextColor: Style.muted
                    background: null
                    onAccepted: editor.forceActiveFocus()
                }
                TextArea {
                    id: editor
                    objectName: "note"
                    // A horizontal page swipe ending on text must not move the caret.
                    DragHandler {
                        target: null
                        enabled: notes.mobile && editor.selectionStart === editor.selectionEnd
                        acceptedDevices: PointerDevice.TouchScreen
                        yAxis.enabled: false
                    }
                    function revealCaret() {
                        if (!activeFocus || !visible) return
                        const view = scroller.contentItem
                        const top = y + cursorRectangle.y
                        const bottom = top + cursorRectangle.height + 6
                        if (bottom > view.contentY + view.height)
                            view.contentY = bottom - view.height
                        else if (top < view.contentY)
                            view.contentY = Math.max(0, top - 6)
                    }
                    onCursorRectangleChanged: Qt.callLater(revealCaret)
                    focus: true
                    Accessible.name: "Note body"
                    placeholderText: "Start writing…"
                    placeholderTextColor: Style.muted
                    persistentSelection: true
                    width: parent.width
                    leftPadding: parent.margin; rightPadding: parent.margin
                    wrapMode: TextEdit.Wrap
                    color: Style.light ? Style.ink : "#e4d6cf"
                    selectionColor: notes.theme.maple
                    selectedTextColor: notes.theme.canvas
                    font.family: Style.sans; font.pixelSize: notes.compact ? 15 : 17
                    textFormat: TextEdit.PlainText
                    background: null
                }
                Item { width: 1; height: 18 }
            }
        }
        Timer { id: notice; interval: 5000 }
        MapleText {
            id: message
            objectName: "exportResult"
            Layout.fillWidth: true; padding: 8
            wrapMode: Text.WrapAnywhere; color: Style.accent; font.pixelSize: 13
            visible: notice.running && !notes.browsing
        }
        Rectangle { visible: !notes.browsing; Layout.fillWidth: true; color: Style.rule; height: 1 }
        RowLayout {
            visible: !notes.browsing
            Layout.leftMargin: 10; Layout.rightMargin: 10; Layout.preferredHeight: notes.compact ? 40 : 52
            Tool { symbol: "undo-2"; hint: "Undo"; opacity: editor.canUndo ? 1 : .55; onClicked: editor.undo() }
            Tool { symbol: "redo-2"; hint: "Redo"; opacity: editor.canRedo ? 1 : .55; onClicked: editor.redo() }
            Tool { symbol: "list-checks"; hint: "Add a list item"; onClicked: {
                editor.insert(editor.cursorPosition, "\n• ")
                editor.forceActiveFocus()
            } }
            Item { Layout.fillWidth: true }
            Tool {
                symbol: "clipboard-copy"; hint: "Copy note"
                onClicked: {
                    const pos = editor.cursorPosition
                    editor.selectAll()
                    editor.copy()
                    editor.cursorPosition = pos
                }
            }
            Tool {
                visible: !!notes.exporter
                objectName: "exportNote"
                text: notes.width < 370 ? "ODT" : "Export ODT"
                symbol: "download"; hint: "Save a new OpenDocument copy in Documents"
                tint: Style.accent
                onClicked: notes.exportCopy()
            }
        }
    }
}
