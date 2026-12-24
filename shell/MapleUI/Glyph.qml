import QtQuick
import QtQuick.Controls.Basic
import "."

// Use the control's icon renderer to tint SVGs on software and GPU backends.
Button {
    required property string symbol
    property int size: 20
    property color tint: Style.ink
    enabled: false
    Accessible.ignored: true
    focusPolicy: Qt.NoFocus
    padding: 0
    implicitWidth: size
    implicitHeight: size
    icon.source: Style.icon(symbol)
    icon.color: tint
    icon.width: size
    icon.height: size
    display: AbstractButton.IconOnly
    background: null
}
