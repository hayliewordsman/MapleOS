import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts
import QtCore
import Qt.labs.folderlistmodel
import "MapleUI"

Surface {
    id: files
    property var backend: null
    property bool mobile: false
    floating: !mobile && !expanded
    property url selection
    property url clipboard
    property url opening
    property bool cutting: false
    readonly property bool chosen: !!selection.toString()
    readonly property bool fontChosen: /\.(ttf|otf)$/i.test(selection.toString())
    function previewFont(url) {
        if (backend && !backend.fileBusy) {
            opening = ""
            backend.fileAction("font", url, folderModel.folder, "")
        }
    }
    function perform(action) {
        if (action === "handlers" && fontChosen) {
            previewFont(selection)
            return
        }
        opening = action === "handlers" ? selection : ""
        backend.fileAction(action, selection, folderModel.folder, "")
    }
    property bool expanded: false
    property bool touch: false
    property bool nativeWindow: false
    signal closeFiles()
    signal zoom()
    signal moveBy(real dx, real dy)
    readonly property url home: StandardPaths.writableLocation(StandardPaths.HomeLocation)
    readonly property string folderName: folderModel.folder === home ? "Home" : decodeURIComponent(folderModel.folder.toString().split("/").pop()) || "/"
    function enter(location) {
        if (location.toString()) {
            selection = ""
            folderModel.folder = location
            search.clear()
            listing.currentIndex = -1
        }
    }
    FolderListModel {
        id: folderModel
        objectName: "fileModel"
        folder: files.home
        showDirsFirst: true
        showHidden: hidden.checked
        sortField: FolderListModel.Name
        sortCaseSensitive: false
    }
    ColumnLayout {
        anchors.fill: parent
        spacing: 0
        MapleBar {
            mobile: files.mobile; compact: files.mobile
            touch: files.touch
            label: "Files"; glyph: "folder"; detail: files.folderName
            Layout.fillWidth: true
            expanded: files.expanded
            onCloseWindow: files.closeFiles()
            onMinimize: files.closeFiles()
            onResizeWindow: files.zoom()
            onStartMove: if (files.nativeWindow) files.Window.window.startSystemMove()
            onMoveWindow: (dx,dy) => { if (!files.nativeWindow) files.moveBy(dx,dy) }
        }
        Rectangle { height: 1; Layout.fillWidth: true; color: Style.rule }
        RowLayout {
            Layout.fillHeight: true
            Layout.fillWidth: true
            spacing: 0
            ColumnLayout {
                visible: files.width >= 550
                Layout.preferredWidth: 152
                Layout.fillHeight: true
                Layout.margins: 15
                spacing: 6
                MapleText { text: "Places"; font.pixelSize: 14; color: Style.muted; Layout.leftMargin: 10; Layout.bottomMargin: 8 }
                Repeater {
                    model: [["Home","house",StandardPaths.HomeLocation],["Documents","file",StandardPaths.DocumentsLocation],
                            ["Downloads","download",StandardPaths.DownloadLocation],["Pictures","photo",StandardPaths.PicturesLocation],
                            ["Music","headphones",StandardPaths.MusicLocation]]
                    Tool {
                        required property var modelData
                        text: modelData[0]; symbol: modelData[1]
                        objectName: "place" + text
                        readonly property url destination: StandardPaths.writableLocation(modelData[2])
                        selected: destination === folderModel.folder
                        Layout.fillWidth: true
                        onClicked: files.enter(destination)
                    }
                }
                Item { Layout.fillHeight: true }
                Tool { id: hidden; text: "Hidden files"; checkable: true; selected: checked; symbol: "eye" }
            }
            Rectangle { visible: files.width >= 550; Layout.fillHeight: true; width: 1; color: Style.rule }
            ColumnLayout {
                Layout.fillWidth: true
                Layout.fillHeight: true
                Layout.margins: 14
                spacing: 9
                RowLayout {
                    Tool { symbol: "house"; visible: files.width < 550; hint: "Home"; onClicked: files.enter(files.home) }
                    Tool { symbol: "arrow-left"; objectName: "parentFolder"; hint: "Parent folder"; enabled: !!folderModel.parentFolder.toString(); onClicked: files.enter(folderModel.parentFolder) }
                    TextField {
                        id: search
                        onTextChanged: files.selection = ""
                        objectName: "fileFilter"
                        Accessible.name: "Filter folder"
                        placeholderText: "Filter this folder"
                        Layout.fillWidth: true; implicitHeight: 38
                        font.family: Style.sans
                        font.pixelSize: 15
                        leftPadding: 14
                        color: Style.ink
                        placeholderTextColor: Style.muted
                        background: Rectangle { radius: 11; color: Style.field; border.color: search.activeFocus ? Style.accent : Style.rule }
                    }
                }
                MapleText {
                    Layout.fillWidth: true; color: Style.muted; font.pixelSize: 13
                    text: folderModel.folder === files.home ? "Home" :
                          folderModel.folder.toString().startsWith(files.home.toString() + "/") ?
                          "Home  /  " + decodeURIComponent(folderModel.folder.toString().slice(files.home.toString().length+1)).split("/").join("  /  ") :
                          decodeURIComponent(folderModel.folder.toString().replace(/^file:\/\//, ""))
                    elide: Text.ElideMiddle
                }
                ListView {
                    id: listing
                    objectName: "fileList"
                    Layout.fillWidth: true
                    Layout.fillHeight: true
                    clip: true
                    model: folderModel
                    currentIndex: -1
                    ScrollBar.vertical: ScrollBar {}
                    delegate: AbstractButton {
                        id: entry
                        required property int index
                        required property string fileName
                        required property bool fileIsDir
                        required property url fileUrl
                        required property double fileSize
                        readonly property bool matches: fileName.toLowerCase().includes(search.text.trim().toLowerCase())
                        objectName: "file-" + fileName
                        Accessible.name: fileName
                        visible: matches
                        height: matches ? 49 : 0
                        width: ListView.view.width - 8
                        hoverEnabled: true
                        padding: 6
                        readonly property bool isFont: !fileIsDir && /\.(ttf|otf)$/i.test(fileName)
                        onDoubleClicked: if (isFont) files.previewFont(fileUrl)
                        Keys.onReturnPressed: if (isFont) files.previewFont(fileUrl)
                        onClicked: {
                            if (fileIsDir) files.enter(fileUrl)
                            else { listing.currentIndex = index; files.selection = fileUrl }
                        }
                        background: Rectangle {
                            radius: 11
                            color: files.selection === entry.fileUrl ? Style.selected : entry.hovered ? Style.raised : "transparent"
                            border.color: entry.visualFocus ? Style.focus : "transparent"
                        }
                        contentItem: RowLayout {
                            spacing: 12
                            Tile {
                                size: 33
                                symbol: entry.fileIsDir ? "folder" : /\.(png|jpe?g)$/i.test(entry.fileName) ? "photo" : "file"
                                tone: entry.fileIsDir ? 1 : 3
                            }
                            MapleText { Layout.fillWidth: true; elide: Text.ElideMiddle; text: entry.fileName; emphasis: 550 }
                            MapleText {
                                color: Style.muted; font.pixelSize: 13
                                text: entry.fileIsDir ? "Folder" : entry.isFont ? "Font" : Qt.locale().formattedDataSize(entry.fileSize)
                            }
                        }
                    }
                    MapleText { anchors.centerIn: parent; text: "Empty or unavailable"; color: Style.muted; visible: !listing.count }
                }
                Rectangle { color: Style.rule; Layout.fillWidth: true; height: 1 }
                RowLayout {
                    visible: !!files.backend
                    enabled: !files.backend?.fileBusy
                    Layout.fillWidth: true
                    spacing: 1
                    Repeater {
                        model: ["Open", "Copy", "Move", "Trash", "Restore"]
                        Tool {
                            required property string modelData
                            objectName: "file" + modelData
                            text: modelData === "Open" && files.fontChosen ? "Preview" : modelData
                            hint: modelData === "Restore" ? "Restore last trashed file" : modelData === "Open" ? "Open with…" : text
                            font.pixelSize: 14
                            implicitWidth: implicitContentWidth + 14
                            Layout.fillWidth: true
                            enabled: modelData === "Restore" || files.chosen
                            opacity: enabled ? 1 : .45
                            onClicked: {
                                if (text === "Copy" || text === "Move") {
                                    files.clipboard = files.selection
                                    files.cutting = text === "Move"
                                    files.opening = ""
                                } else files.perform(modelData === "Open" ? "handlers" : text.toLowerCase())
                            }
                        }
                    }
                }
                ComboBox {
                    visible: !!files.opening.toString() && files.opening === files.selection && count > 0
                    Layout.fillWidth: true
                    model: files.backend?.apps || []
                    textRole: "name"
                    displayText: "Open with…"
                    onActivated: index => files.backend.fileAction("open", files.opening, folderModel.folder, model[index].key)
                }
                RowLayout {
                    Layout.fillWidth: true
                    MapleText {
                        Layout.fillWidth: true
                        elide: Text.ElideMiddle; font.pixelSize: 13; color: Style.muted
                        text: files.clipboard.toString() ? decodeURIComponent(files.clipboard.toString().split("/").pop())
                              : files.backend?.fileMessage || listing.count + (listing.count === 1 ? " item" : " items") + (files.backend ? "" : "   ·   Read-only preview")
                    }
                    Tool {
                        visible: !!files.clipboard.toString()
                        text: files.cutting ? "Move here" : "Paste"
                        selected: true; enabled: !files.backend?.fileBusy
                        onClicked: {
                            files.backend.fileAction(files.cutting ? "move" : "copy", files.clipboard, folderModel.folder, "")
                            files.clipboard = ""
                        }
                    }
                    Tool { visible: !!files.clipboard.toString(); symbol: "x"; hint: "Cancel"; onClicked: files.clipboard = "" }
                }
            }
        }
    }
}
