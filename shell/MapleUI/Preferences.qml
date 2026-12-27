pragma Singleton
import QtCore
import QtQml
import "."

Settings {
    location: StandardPaths.writableLocation(StandardPaths.GenericConfigLocation) + "/MapleOS/shell.ini"
    category: "Hub"
    property int updateChannel: -1
    function channelFor(version) {
        if (version.startsWith("0.") || version.includes("-alpha") || version.includes("-dev")) return 2
        return version.includes("-beta") ? 1 : 0
    }
    Component.onCompleted: if (updateChannel === -1) updateChannel = channelFor(Style.version)
    property bool light: false
    property bool previews: true
    property bool badges: true
    property bool quiet: false
    property bool clock24: false
    property bool showDate: true
    property bool reducedMotion: false
}
