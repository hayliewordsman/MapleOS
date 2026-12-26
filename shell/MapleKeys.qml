import QtQuick
import QtQuick.Controls.Basic

// Hardware profile selected by the device session, never by screen dimensions.
Preview {
    id: device
    symbolsOnly: true
    width: 358
    height: 360
    shortcuts: KeySetup {
        id: setup
        parent: Overlay.overlay
        objectName: "keySetup"
        theme: device.paletteTokens
        onAction: name => device.runShortcut(name)
    }

    // The two private function keys come from the dedicated strip keymap.
    Shortcut { sequence: "F29"; autoRepeat: false; onActivated: setup.trigger("triangle") }
    Shortcut { sequence: "F30"; autoRepeat: false; onActivated: setup.trigger("square") }
    Component.onCompleted: setup.start()
}
