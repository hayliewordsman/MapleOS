import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts
import QtCore
import Qt.labs.folderlistmodel
import "MapleUI"

Surface {
    id: files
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
                    text: decodeURIComponent(folderModel.folder.toString().replace(/^file:\/\//, ""))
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
                        onClicked: {
                            if (fileIsDir) files.enter(fileUrl)
                            else listing.currentIndex = index
                        }
                        background: Rectangle {
                            radius: 11
                            color: entry.ListView.isCurrentItem ? Style.selected : entry.hovered ? Style.raised : "transparent"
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
                                text: entry.fileIsDir ? "Folder" : Qt.locale().formattedDataSize(entry.fileSize)
                            }
                        }
                    }
                    MapleText { anchors.centerIn: parent; text: "Empty or unavailable"; color: Style.muted; visible: !listing.count }
                }
                Rectangle { color: Style.rule; Layout.fillWidth: true; height: 1 }
                MapleText { font.pixelSize: 13; color: Style.muted; text: listing.count + (listing.count === 1 ? " item" : " items") + "   ·   Read-only preview" }
            }
        }
    }
}
