pragma Singleton
import QtCore

Settings {
    location: StandardPaths.writableLocation(StandardPaths.GenericConfigLocation) + "/MapleOS/shell.ini"
    category: "Hub"
    property bool light: false
    property bool previews: true
    property bool badges: true
    property bool quiet: false
    property bool clock24: false
    property bool showDate: true
    property bool reducedMotion: false
}
