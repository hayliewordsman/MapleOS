pragma Singleton
import QtCore

Settings {
    location: StandardPaths.writableLocation(StandardPaths.GenericConfigLocation) + "/MapleOS/shell.ini"
    category: "Hub"
    property bool light: false
    property bool previews: true
    property bool badges: true
}
