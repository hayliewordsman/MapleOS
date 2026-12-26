import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts
import "MapleUI"

Surface {
    id: office
    required property var backend
    required property bool mobile
    readonly property bool compact: height < 390
    readonly property bool narrow: width < 540
    readonly property bool full: Window.window?.visibility === Window.FullScreen
    property bool home: true
    readonly property string documentName: home ? "mapl office" : title.text.trim() || "Quick draft"
    property bool browsing: false
    property bool finding: false
    function findNext(previous = false) {
        const found = backend.findText(needle.text, previous)
        status = found ? "" : "No match"
        if (found) Qt.callLater(body.reveal)
        else feedback.restart()
    }
    function toggleSearch() {
        finding = !finding
        if (finding) needle.forceActiveFocus()
        else { status = ""; body.forceActiveFocus() }
    }
    Shortcut { sequence: "Ctrl+F"; enabled: office.editing; onActivated: office.toggleSearch() }
    property int pending: -2
    property string status: ""
    onVisibleChanged: if (visible && editing) Qt.callLater(body.forceActiveFocus)
    signal minimize()
    signal dismiss()
    floating: !mobile && !full
    color: Style.panel
    function back() {
        if (finding) toggleSearch()
        else if (pending !== -2) pending = -2
        else if (browsing) { browsing = false; body.forceActiveFocus() }
        else if (!home) { home = true; status = "" }
        else dismiss()
    }
    function showFiles() {
        finding = false
        pending = -2
        status = ""
        files.model = backend.listCopies()
        browsing = true
        files.positionViewAtBeginning()
    }
    function request(index) {
        finding = false
        if (backend.modified) pending = index
        else load(index)
    }
    function load(index) {
        pending = -2
        status = backend.openCopy(index)
        if (status) return
        browsing = false
        title.cursorPosition = 0
        if (index === -1) title.forceActiveFocus()
        else body.forceActiveFocus()
    }
    function save() {
        const file = backend.saveCopy()
        status = file ? "Saved to mapl office / " + file : "Save failed. Check Documents and free space."
        if (file && pending !== -2) load(pending)
        else if (file) feedback.restart()
    }
    function format(kind) {
        body.forceActiveFocus()
        const font = body.cursorSelection.font
        if (kind === "bold") body.cursorSelection.font.bold = !font.bold
        else if (kind === "italic") body.cursorSelection.font.italic = !font.italic
        else body.cursorSelection.font.underline = !font.underline
    }
    function bullet() {
        body.forceActiveFocus()
        const start = body.selectionStart
        const end = body.selectionEnd
        const from = start ? body.text.lastIndexOf("\n", start - 1) + 1 : 0
        const content = body.text.slice(from, end).split("\n")
        if (end > start && end > from && !content[content.length-1]) content.pop()
        const remove = content.every(line => line.startsWith("• "))
        let offset = from
        for (let i = 0; i < content.length; ++i) {
            if (remove) body.remove(offset, offset + 2)
            else body.insert(offset, "• ")
            offset += content[i].length + (remove ? -2 : 2) + 1
        }
    }
    readonly property bool editing: visible && !home && !!backend && !browsing && pending === -2
    Shortcut { sequence: "Ctrl+B"; enabled: office.editing && body.activeFocus; onActivated: office.format("bold") }
    Shortcut { sequence: "Ctrl+I"; enabled: office.editing && body.activeFocus; onActivated: office.format("italic") }
    Shortcut { sequence: "Ctrl+U"; enabled: office.editing && body.activeFocus; onActivated: office.format("underline") }
    Shortcut { sequence: "Ctrl+S"; enabled: office.editing; onActivated: office.save() }
    Shortcut { sequence: "Ctrl+O"; enabled: office.editing; onActivated: office.showFiles() }
    Shortcut { sequence: "Ctrl+N"; enabled: office.editing; onActivated: office.request(-1) }
    Timer { id: feedback; interval: 3400; onTriggered: office.status = "" }
    component Action: Tool {
        focusPolicy: Qt.NoFocus
        implicitHeight: office.compact ? 36 : 40
        opacity: enabled ? 1 : .38
        font.pixelSize: 16
    }
    ColumnLayout {
        anchors.fill: parent
        anchors.bottomMargin: office.mobile && Qt.inputMethod.visible && Qt.inputMethod.keyboardRectangle.height > 0
            ? Math.max(0, Math.min(office.height - 155,
                                   office.mapToItem(null, 0, office.height).y - Qt.inputMethod.keyboardRectangle.y)) : 0
        spacing: 0
        RowLayout {
            Layout.fillWidth: true
            Layout.leftMargin: office.narrow ? 12 : 18; Layout.rightMargin: 6
            Layout.preferredHeight: office.compact ? 42 : 56
            Layout.maximumHeight: Layout.preferredHeight
            spacing: office.narrow ? 1 : 5
            Wordmark { product: "office"; pixelSize: office.narrow ? 18 : 22 }
            Item {
                Layout.fillHeight: true; Layout.fillWidth: true
                MouseArea {
                    anchors.fill: parent
                    enabled: !office.mobile && !office.full
                    onPressed: office.Window.window.startSystemMove()
                }
            }
            Action {
                objectName: "officeNew"; symbol: "notebook-pen"; hint: "New document (Ctrl+N)"
                visible: !office.home && office.pending === -2
                onClicked: office.request(-1)
            }
            Action {
                objectName: "officeFind"; symbol: "search"; hint: "Find and replace (Ctrl+F)"
                visible: office.editing; selected: office.finding
                onClicked: office.toggleSearch()
            }
            Action {
                objectName: "officeOpen"; symbol: "folder"; hint: "Open a copy (Ctrl+O)"
                visible: office.editing
                onClicked: office.showFiles()
            }
            Action {
                objectName: "officeSave"; symbol: "download"
                text: office.width >= 570 ? "Save copy" : ""
                selected: true; hint: "Save ODT copy (Ctrl+S)"
                visible: office.editing
                onClicked: office.save()
            }
            Rectangle { visible: !office.mobile && !office.narrow; Layout.leftMargin: 6; Layout.rightMargin: 5; color: Style.rule; width: 1; height: 20 }
            Action { visible: !office.mobile; symbol: "minus"; hint: "Minimize"; onClicked: office.minimize() }
            Action {
                visible: !office.mobile && !office.narrow
                symbol: office.full ? "copy" : "square"; size: 14; hint: "Toggle size"
                onClicked: office.full ? office.Window.window.showNormal() : office.Window.window.showFullScreen()
            }
            Action {
                objectName: "officeBack"
                symbol: !office.home || office.mobile ? "arrow-left" : "x"
                hint: symbol === "x" ? "Close" : "Back"
                onClicked: office.back()
            }
        }
        Rectangle { Layout.fillWidth: true; height: 1; color: Style.rule }
        component SearchBox: TextField {
            Layout.fillWidth: true; Layout.minimumWidth: 0
            implicitHeight: 38; leftPadding: 12
            font.family: Style.sans; font.pixelSize: 15
            color: Style.ink; placeholderTextColor: Style.muted
            Accessible.name: placeholderText
            background: Rectangle { color: Style.field; radius: 9; border.color: parent.activeFocus ? Style.accent : Style.rule }
        }
        RowLayout {
            visible: office.editing && office.finding
            Layout.fillWidth: true; Layout.margins: 5
            SearchBox {
                id: needle; objectName: "officeNeedle"; placeholderText: "Find"
                onAccepted: office.findNext()
            }
            Action { symbol: "arrow-left"; hint: "Previous match"; enabled: !!needle.text; onClicked: office.findNext(true) }
            Action { objectName: "officeNext"; symbol: "chevron-right"; hint: "Next match"; enabled: !!needle.text; onClicked: office.findNext() }
            Action { symbol: "x"; hint: "Close search"; onClicked: office.toggleSearch() }
        }
        RowLayout {
            visible: office.editing && office.finding
            Layout.fillWidth: true; Layout.leftMargin: 5; Layout.rightMargin: 5
            SearchBox { id: replacement; objectName: "officeReplacement"; placeholderText: "Replace with" }
            Action {
                objectName: "officeReplace"; text: "Replace"; enabled: !!needle.text && !!body.selectedText
                onClicked: {
                    office.backend.replaceSelection(needle.text, replacement.text)
                    office.findNext()
                }
            }
        }
        SuiteHome {
            visible: office.home
            Layout.fillWidth: true; Layout.fillHeight: true; Layout.minimumHeight: 0
            compact: office.compact
            mobile: office.mobile
            draftTitle: title.text
            onLaunch: module => {
                office.status = office.backend.launch(module, office.mobile, Style.light)
                if (office.status) feedback.restart()
            }
            onDraft: {
                office.status = ""
                office.home = false
                body.forceActiveFocus()
            }
        }
        MapleText {
            visible: text.length > 0; Layout.fillWidth: true; wrapMode: Text.WrapAnywhere
            text: office.status || (!office.home && office.backend?.warning) || ""
            font.pixelSize: 13; color: Style.amber; padding: 6
        }
        ColumnLayout {
            visible: office.pending !== -2
            Layout.fillWidth: true; Layout.fillHeight: true; Layout.margins: 16
            Item { Layout.fillHeight: true }
            MapleText { text: "Keep your changes?"; font.family: Style.serif; font.pixelSize: 24 }
            MapleText {
                text: "Save an ODT copy before replacing this draft."
                color: Style.muted; wrapMode: Text.Wrap; Layout.fillWidth: true
            }
            RowLayout {
                spacing: 2
                Action { objectName: "officeCancel"; text: "Cancel"; onClicked: office.back() }
                Action { objectName: "officeDiscard"; text: "Discard"; onClicked: office.load(office.pending) }
                Action { objectName: "officeKeep"; text: "Save"; selected: true; onClicked: office.save() }
            }
            Item { Layout.fillHeight: true }
        }
        ColumnLayout {
            visible: office.browsing && office.pending === -2
            Layout.fillWidth: true; Layout.fillHeight: true; Layout.margins: office.compact ? 10 : 20
            spacing: 8
            MapleText { text: "Open a copy"; font.family: Style.serif; font.pixelSize: office.compact ? 22 : 30 }
            MapleText {
                text: "Simple ODT and TXT files in Documents. Only text, bold, italics and underline are retained."
                color: Style.muted; Layout.fillWidth: true; font.pixelSize: 14; wrapMode: Text.Wrap
            }
            ListView {
                id: files
                Layout.fillWidth: true; Layout.fillHeight: true; Layout.minimumHeight: 0
                clip: true; spacing: 6
                ScrollBar.vertical: ScrollBar {}
                MapleText { anchors.centerIn: parent; visible: !files.count; color: Style.muted; text: "No documents found" }
                delegate: AbstractButton {
                    id: file
                    required property int index
                    required property string modelData
                    objectName: "officeFile-" + index
                    Accessible.name: modelData
                    height: 48; width: files.width - 8; padding: 10; hoverEnabled: true
                    onClicked: office.request(index)
                    background: Rectangle {
                        radius: 12; color: file.hovered ? Style.hover : Style.field
                        border.color: file.visualFocus ? Style.focus : "transparent"
                    }
                    contentItem: RowLayout {
                        Glyph { symbol: "file"; size: 18; tint: Style.accent }
                        MapleText { text: file.modelData; elide: Text.ElideMiddle; Layout.fillWidth: true; font.pixelSize: 15 }
                        Glyph { symbol: "chevron-right"; tint: Style.muted; size: 17 }
                    }
                }
            }
        }
        Rectangle {
            visible: !office.home && !office.browsing && office.pending === -2
            Layout.fillWidth: true; Layout.fillHeight: true; Layout.minimumHeight: 0
            color: Style.paper
            readonly property int inset: office.narrow ? 17 : Math.min(96, width * .09)
            ScrollView {
                id: sheet
                anchors.fill: parent; clip: true; contentWidth: availableWidth
                onHeightChanged: Qt.callLater(body.reveal)
                Column {
                    width: sheet.availableWidth
                    Item { width: 1; height: office.compact ? 8 : office.narrow ? 18 : 30 }
                    TextField {
                        id: title
                        objectName: "officeTitle"
                        x: sheet.parent.inset; width: parent.width - x * 2
                        padding: 0; maximumLength: 160
                        placeholderText: "Untitled"; placeholderTextColor: Style.muted
                        Accessible.name: "Document name"
                        color: Style.ink; selectionColor: Style.selected; selectedTextColor: Style.ink
                        font.family: Style.serif; font.variableAxes: Style.noteAxes
                        font.pixelSize: office.compact ? 26 : office.narrow ? 32 : 39
                        background: null
                        onAccepted: body.forceActiveFocus()
                    }
                    Rectangle {
                        x: sheet.parent.inset; width: parent.width - x * 2; height: 1
                        color: Style.rule
                    }
                    TextArea {
                        id: body
                        objectName: "officeBody"
                        width: parent.width
                        leftPadding: sheet.parent.inset; rightPadding: leftPadding
                        topPadding: office.compact ? 10 : 20; bottomPadding: 20
                        placeholderText: "Start writing…"; placeholderTextColor: Style.muted
                        Accessible.name: "Document text"
                        font.family: Style.sans; font.pixelSize: office.compact ? 16 : 18
                        wrapMode: TextEdit.Wrap
                        // Qt's native selection API adds emphasis. Pasted text stays literal.
                        textFormat: TextEdit.PlainText
                        persistentSelection: true; selectByMouse: true
                        selectionColor: Style.selected; selectedTextColor: Style.accentText
                        color: Style.ink; background: null
                        TapHandler {
                            acceptedDevices: PointerDevice.TouchScreen
                            onLongPressed: {
                                body.forceActiveFocus()
                                body.cursorPosition = body.positionAt(point.position.x, point.position.y)
                                body.selectWord()
                            }
                        }
                        // The selection stays attached to the same editor across output changes.
                        Repeater {
                            model: office.mobile && body.selectionStart !== body.selectionEnd ? 2 : 0
                            Item {
                                id: handle
                                required property int index
                                objectName: "officeHandle" + index
                                readonly property rect caret: body.positionToRectangle(index ? body.selectionEnd : body.selectionStart)
                                x: caret.x - width / 2
                                y: caret.y + (index ? caret.height : 0) - height / 2
                                width: 32; height: 32; z: 2
                                Rectangle {
                                    width: 12; height: 12; radius: 6; color: Style.accent
                                    anchors.centerIn: parent; anchors.verticalCenterOffset: handle.index ? 6 : -6
                                }
                                MouseArea {
                                    anchors.fill: parent
                                    preventStealing: true
                                    onPositionChanged: mouse => {
                                        if (!pressed) return
                                        const at = mapToItem(body, mouse.x, mouse.y)
                                        const pos = body.positionAt(at.x, at.y + (handle.index ? -1 : 1) * handle.caret.height / 2)
                                        if (handle.index && pos > body.selectionStart) body.select(body.selectionStart, pos)
                                        if (!handle.index && pos < body.selectionEnd) body.select(pos, body.selectionEnd)
                                    }
                                }
                            }
                        }
                        function reveal() {
                            if ((!activeFocus && !office.finding) || !visible) return
                            const view = sheet.contentItem
                            const top = y + cursorRectangle.y
                            const bottom = top + cursorRectangle.height + 10
                            if (bottom > view.contentY + view.height)
                                view.contentY = bottom - view.height
                            else if (top < view.contentY)
                                view.contentY = Math.max(0, top - 10)
                        }
                        onCursorRectangleChanged: Qt.callLater(reveal)
                        onActiveFocusChanged: if (activeFocus) Qt.callLater(reveal)
                    }
                }
            }
        }
        Rectangle { visible: office.editing; Layout.fillWidth: true; color: Style.rule; height: 1 }
        RowLayout {
            visible: office.editing && !office.finding
            Layout.fillWidth: true; Layout.preferredHeight: office.compact ? 42 : 52
            Layout.maximumHeight: Layout.preferredHeight
            Layout.leftMargin: 6; Layout.rightMargin: 6
            spacing: office.narrow ? 0 : 4
            Action { objectName: "officeUndo"; symbol: "undo-2"; hint: "Undo"; enabled: body.canUndo; onClicked: body.undo() }
            Action { objectName: "officeRedo"; symbol: "redo-2"; hint: "Redo"; enabled: body.canRedo; onClicked: body.redo() }
            Rectangle { width: 1; height: 20; color: Style.rule; Layout.leftMargin: 4; Layout.rightMargin: 4 }
            Action {
                objectName: "officeBold"; text: "B"; font.bold: true; hint: "Bold (Ctrl+B)"
                selected: body.cursorSelection.font.bold
                onClicked: office.format("bold")
            }
            Action {
                objectName: "officeItalic"; text: "I"; font.italic: true; hint: "Italic (Ctrl+I)"
                selected: body.cursorSelection.font.italic
                onClicked: office.format("italic")
            }
            Action {
                objectName: "officeUnderline"; text: "U"; font.underline: true; hint: "Underline (Ctrl+U)"
                selected: body.cursorSelection.font.underline
                onClicked: office.format("underline")
            }
            Action { objectName: "officeList"; symbol: "list-checks"; hint: "Toggle bullet text"; onClicked: office.bullet() }
            Item { Layout.fillWidth: true }
            MapleText {
                visible: !office.narrow; color: Style.muted; font.pixelSize: 13
                readonly property int count: body.text.trim() ? body.text.trim().split(/\s+/).length : 0
                text: (office.backend?.modified ? "Draft  ·  " : "") + count + (count === 1 ? " word" : " words")
            }
            Action { symbol: "clipboard-copy"; hint: "Copy selection"; visible: !office.narrow || body.selectionStart !== body.selectionEnd; enabled: body.selectionStart !== body.selectionEnd; onClicked: body.copy() }
            Action { symbol: "clipboard-copy"; hint: "Paste"; visible: !office.narrow || body.selectionStart === body.selectionEnd; enabled: body.canPaste; text: office.narrow ? "" : "Paste"; onClicked: body.paste() }
        }
    }
}
