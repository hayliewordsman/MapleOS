import QtQuick

// Reserve only the leading edge of detail views. The shell pages keep
// their horizontal paging gestures and the bottom handle keeps Peek.
Item {
    signal back()
    id: edge
    width: 16
    anchors.left: parent.left
    anchors.top: parent.top
    anchors.bottom: parent.bottom
    DragHandler {
        target: null
        acceptedDevices: PointerDevice.TouchScreen | PointerDevice.TouchPad
        yAxis.enabled: false
        xAxis.minimum: 0
        property bool done: false
        onActiveChanged: if (!active) done = false
        onActiveTranslationChanged: {
            if (active && !done && activeTranslation.x > 54) {
                done = true
                edge.back()
            }
        }
    }
}
