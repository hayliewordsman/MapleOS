import QtQuick
import QtQuick.Controls.Basic
import QtCore
import Qt.labs.folderlistmodel
import QtQuick.Layouts
import "MapleUI"

Surface {
    id: music
    required property var player
    property bool mobile: false
    readonly property bool narrow: width < 600
    readonly property bool tiny: height < 390
    readonly property bool full: Window.window?.visibility === Window.Maximized
    floating: !mobile && !full
    signal minimize
    signal dismiss
    color: Style.paper
    function time(ms) {
        let seconds = Math.floor(Math.max(0, ms) / 1000);
        return Math.floor(seconds / 60) + ":" + String(seconds % 60).padStart(2, "0");
    }

    Popup {
        id: folder
        anchors.centerIn: parent
        width: Math.min(480, music.width - 20)
        height: Math.min(460, music.height - 20)
        padding: music.tiny ? 10 : 18
        modal: true
        focus: true
        background: Surface {}
        onAboutToShow: directories.folder = music.player.browseFrom()
        onOpened: locations.forceActiveFocus()
        FolderListModel {
            id: directories
            showFiles: false
            showDotAndDotDot: false
            showHidden: hidden.checked
            sortCaseSensitive: false
            onFolderChanged: locations.positionViewAtBeginning()
        }
        contentItem: ColumnLayout {
            spacing: 8
            MapleText { text: "Choose a music folder"; emphasis: 650; font.pixelSize: 19 }
            RowLayout {
                Tool {
                    symbol: "house"; hint: "Home folder"
                    onClicked: directories.folder = StandardPaths.writableLocation(StandardPaths.HomeLocation)
                }
                Tool {
                    symbol: "arrow-left"; hint: "Parent folder"
                    enabled: directories.parentFolder.toString().length > 0
                    onClicked: directories.folder = directories.parentFolder
                }
                MapleText {
                    Layout.fillWidth: true
                    text: directories.folder.toString().replace(/^file:\/\//, "")
                    elide: Text.ElideLeft
                    color: Style.muted
                    font.pixelSize: 14
                }
                Tool { id: hidden; symbol: "eye"; checkable: true; selected: checked; hint: "Show hidden folders" }
            }
            ListView {
                id: locations
                clip: true
                Layout.fillWidth: true
                Layout.fillHeight: true
                Layout.minimumHeight: 0
                model: directories
                ScrollBar.vertical: ScrollBar {}
                Keys.onReturnPressed: if (currentItem) directories.folder = currentItem.fileUrl
                delegate: ItemDelegate {
                    required property string fileName
                    required property url fileUrl
                    width: locations.width
                    height: 42
                    onClicked: directories.folder = fileUrl
                    background: Rectangle {
                        radius: 10
                        color: parent.hovered || parent.ListView.isCurrentItem ? Style.selected : Style.field
                    }
                    contentItem: RowLayout {
                        Glyph { symbol: "folder"; tint: Style.accent }
                        MapleText { text: parent.parent.fileName; Layout.fillWidth: true; elide: Text.ElideRight }
                    }
                }
                MapleText {
                    anchors.centerIn: parent
                    color: Style.muted
                    visible: !locations.count
                    text: directories.status === FolderListModel.Loading ? "Loading…" : "No subfolders"
                }
            }
            RowLayout {
                Item { Layout.fillWidth: true }
                Tool { text: "Cancel"; onClicked: folder.close() }
                Tool {
                    text: "Choose folder"; selected: true
                    objectName: "musicChoose"
                    enabled: directories.status === FolderListModel.Ready
                    onClicked: {
                        music.player.openFolder(directories.folder)
                        folder.close()
                    }
                }
            }
        }
    }
    Shortcut {
        sequence: "Space"
        enabled: music.visible && !folder.visible
        onActivated: music.player.toggle()
    }
    ColumnLayout {
        anchors.fill: parent
        spacing: 0
        MapleBar {
            label: "Music"
            glyph: "headphones"
            Layout.fillWidth: true
            mobile: music.mobile
            compact: music.tiny
            expanded: music.full
            onStartMove: if (!music.full)
                music.Window.window.startSystemMove()
            onMinimize: music.minimize()
            onCloseWindow: music.dismiss()
            onResizeWindow: music.full ? music.Window.window.showNormal() : music.Window.window.showMaximized()
        }
        Rectangle {
            Layout.fillWidth: true
            height: 1
            color: Style.rule
        }
        RowLayout {
            Layout.fillHeight: true
            Layout.fillWidth: true
            Layout.margins: music.tiny ? 10 : 21
            spacing: 22
            ColumnLayout {
                visible: !music.narrow
                Layout.preferredWidth: Math.min(255, music.width * .37)
                Layout.maximumWidth: Layout.preferredWidth
                spacing: 10
                Rectangle {
                    Layout.fillWidth: true
                    Layout.preferredHeight: width
                    visible: !music.tiny && music.height > width + 238
                    radius: 18
                    color: "#563b35"
                    Gradient {
                        id: wash
                        GradientStop {
                            position: 0
                            color: "#8d5947"
                        }
                        GradientStop {
                            position: 1
                            color: "#392731"
                        }
                    }
                    gradient: wash
                    Glyph {
                        anchors.centerIn: parent
                        symbol: "headphones"
                        size: 74
                        tint: Style.accentText
                    }
                    Image {
                        anchors.fill: parent
                        fillMode: Image.PreserveAspectFit
                        source: music.player?.artwork || ""
                        sourceSize.width: 520
                        asynchronous: true
                    }
                }
                MapleText {
                    text: music.player?.title || ""
                    Layout.fillWidth: true
                    elide: Text.ElideRight
                    emphasis: 600
                    font.pixelSize: 22
                }
                MapleText {
                    text: music.player?.subtitle || ""
                    color: Style.muted
                    Layout.fillWidth: true
                    wrapMode: Text.Wrap
                    maximumLineCount: 2
                    elide: Text.ElideRight
                }
            }
            ColumnLayout {
                Layout.fillWidth: true
                Layout.fillHeight: true
                spacing: music.tiny ? 3 : 9
                RowLayout {
                    Layout.fillWidth: true
                    MapleText {
                        text: music.narrow ? music.player?.title || "" : "Play queue"
                        Layout.fillWidth: true
                        Layout.minimumWidth: 0
                        elide: Text.ElideRight
                        font.pixelSize: music.tiny ? 16 : 21
                        emphasis: 600
                    }
                    Tool {
                        objectName: "musicFavourite"; symbol: "flag"
                        hint: selected ? "Remove from Favourites" : "Add to Favourites"
                        selected: !!music.player?.starred
                        enabled: (music.player?.index ?? -1) >= 0
                        onClicked: music.player.favourite()
                    }
                    Tool {
                        objectName: "musicFilter"; symbol: "list-checks"
                        text: music.width < 825 ? "" : "Favourites"
                        hint: selected ? "Show all tracks" : "Play favourites"
                        selected: !!music.player?.filteredQueue
                        enabled: !!music.player?.hasFavourites
                        opacity: enabled ? 1 : .45
                        onClicked: music.player.filterQueue()
                    }
                    Tool {
                        objectName: "musicFolder"
                        symbol: "folder"
                        hint: "Choose a music folder"
                        text: music.narrow ? "" : "Open folder"
                        solid: true
                        onClicked: folder.open()
                    }
                }
                MapleText {
                    visible: music.narrow
                    text: music.player?.subtitle || ""
                    color: Style.muted
                    font.pixelSize: 13
                    Layout.fillWidth: true
                    elide: Text.ElideRight
                }
                ListView {
                    id: queue
                    Layout.fillHeight: true
                    Layout.fillWidth: true
                    Layout.minimumHeight: 0
                    clip: true
                    spacing: 3
                    model: music.player?.tracks || []
                    currentIndex: music.player?.index ?? -1
                    ScrollBar.vertical: ScrollBar {}
                    delegate: Button {
                        id: track
                        required property int index
                        required property string modelData
                        objectName: "track" + index
                        width: queue.width - 6
                        height: music.tiny ? 38 : 48
                        onClicked: music.player.select(index)
                        Accessible.name: modelData
                        background: Rectangle {
                            color: track.ListView.isCurrentItem ? Style.selected : track.hovered ? Style.raised : "transparent"
                            radius: 12
                            border.color: track.visualFocus ? Style.focus : "transparent"
                        }
                        contentItem: RowLayout {
                            MapleText {
                                text: track.index + 1
                                Layout.preferredWidth: 30
                                horizontalAlignment: Text.AlignHCenter
                                color: Style.muted
                                font.pixelSize: 14
                            }
                            MapleText {
                                text: track.modelData
                                Layout.fillWidth: true
                                elide: Text.ElideRight
                                color: track.ListView.isCurrentItem ? Style.accentText : Style.ink
                            }
                            Glyph {
                                visible: track.ListView.isCurrentItem
                                symbol: music.player?.playing ? "volume-2" : "headphones"
                                tint: Style.accent
                                size: 17
                                Layout.rightMargin: 8
                            }
                        }
                    }
                }
            }
        }
        Rectangle {
            Layout.fillWidth: true
            color: Style.rule
            height: 1
        }
        GridLayout {
            columns: music.narrow ? 1 : 2
            rowSpacing: 1
            columnSpacing: 18
            Layout.fillWidth: true
            Layout.margins: music.tiny ? 6 : 14
            enabled: (music.player?.index ?? -1) >= 0
            opacity: enabled ? 1 : .5
            RowLayout {
                Layout.alignment: Qt.AlignHCenter
                spacing: 14
                Tool {
                    symbol: "skip"
                    hint: "Previous"
                    rotation: 180
                    onClicked: music.player.step(-1)
                }
                Tool {
                    objectName: "musicPlay"
                    symbol: music.player?.playing ? "pause" : "play"
                    selected: true
                    hint: music.player?.playing ? "Pause" : "Play"
                    implicitWidth: 55
                    implicitHeight: music.tiny ? 37 : 44
                    onClicked: music.player.toggle()
                }
                Tool {
                    symbol: "skip"
                    hint: "Next"
                    onClicked: music.player.step(1)
                }
            }
            RowLayout {
                Layout.fillWidth: true
                MapleText {
                    text: music.time(slider.value)
                    font.pixelSize: 13
                }
                Slider {
                    id: slider
                    Layout.fillWidth: true
                    to: Math.max(1, music.player?.duration || 0)
                    Accessible.name: "Seek"
                    palette.highlight: Style.accent
                    value: music.player?.position || 0
                    onMoved: music.player.seek(Math.round(value))
                    background: Rectangle {
                        x: slider.leftPadding
                        y: (slider.height - height) / 2
                        width: slider.availableWidth
                        height: 5
                        radius: 3
                        color: Style.raised
                        Rectangle {
                            width: slider.visualPosition * parent.width
                            height: 5
                            radius: 3
                            color: Style.accent
                        }
                    }
                    handle: Rectangle {
                        x: slider.leftPadding + slider.visualPosition * (slider.availableWidth - width)
                        y: (slider.height - height) / 2
                        width: 14
                        height: 14
                        radius: 7
                        color: slider.pressed ? Style.focus : Style.accent
                    }
                }
                MapleText {
                    text: music.time(music.player?.duration || 0)
                    font.pixelSize: 13
                }
            }
        }
    }
}
