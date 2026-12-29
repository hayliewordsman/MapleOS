import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts
import "MapleUI"

ColumnLayout {
    id: form
    required property var backend
    required property string device
    readonly property bool busy: !!backend?.ethernetBusy
    visible: !!device
    spacing: 8

    component Hint: MapleText {
        Layout.fillWidth: true
        color: Style.muted
        font.pixelSize: 14
        wrapMode: Text.Wrap
    }
    component Field: TextField {
        required property string label
        Layout.fillWidth: true
        implicitHeight: 42
        leftPadding: 12
        maximumLength: 40
        enabled: !form.busy
        font.family: Style.sans
        font.pixelSize: 15
        Accessible.name: label
        color: Style.ink
        placeholderTextColor: Style.muted
        background: Rectangle {
            color: Style.field
            radius: 10
            border.color: parent.activeFocus ? Style.focus : Style.rule
        }
    }

    ColumnLayout {
        Layout.fillWidth: true
        visible: !!form.device
        spacing: 8
        MapleText {
            text: "Ethernet · " + form.device
            font.pixelSize: 19
            emphasis: 650
        }
        Hint {
            text: "Enter your static IP details. In Contabo, see Network Services → IP Assignment → ⓘ."
        }
        Hint { text: "IPv4 address and netmask" }
        RowLayout {
            Layout.fillWidth: true
            Field {
                id: address
                objectName: "wiredAddress"
                label: "IPv4 address"
                placeholderText: "IPv4 address"
                Layout.preferredWidth: 130
            }
            Field {
                id: mask
                objectName: "wiredMask"
                label: "Netmask or prefix"
                placeholderText: "Netmask or prefix"
                Layout.preferredWidth: 140
            }
        }
        Hint { text: "Gateway" }
        Field {
            id: gateway
            objectName: "wiredGateway"
            label: "Gateway"
            placeholderText: "Gateway from your provider"
        }
        Hint { text: "DNS servers · Cloudflare or your own" }
        Field {
            id: dns
            objectName: "wiredDNS"
            label: "DNS servers"
            text: "1.1.1.1, 1.0.0.1"
            placeholderText: "DNS servers, separated by a comma"
        }
        Hint { text: "Tests routing and DNS for api.github.com before saving." }
        Tool {
            objectName: "testEthernet"
            Layout.fillWidth: true
            implicitHeight: 44
            symbol: "globe"
            selected: true
            text: form.busy ? "Testing Ethernet…" : "Test and save"
            enabled: !!form.backend && !form.busy && !!address.text.trim() && !!mask.text.trim()
                     && !!gateway.text.trim() && !!dns.text.trim()
            onClicked: form.backend.connectEthernet(form.device, address.text.trim(), mask.text.trim(),
                                                    gateway.text.trim(), dns.text.trim())
        }
    }
}
