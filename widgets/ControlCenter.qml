import QtQuick
import QtQuick.Window
import QtQuick.Layouts
import QtQuick.Controls.Basic as C

C.ApplicationWindow {
    id: center
    title: "QuietLayer Control Center"
    visible: false
    width: 410
    height: Math.min(680, Math.max(240, Screen.desktopAvailableHeight - 48))
    color: "#111318"
    palette.window: "#111318"
    palette.windowText: "#EBEDF3"
    palette.text: "#EBEDF3"
    palette.button: "#252A33"
    palette.buttonText: "#EBEDF3"
    palette.highlight: themeManager.values.accent
    palette.highlightedText: "#111318"
    onClosing: function(event) { event.accepted = false; center.hide() }
    onVisibleChanged: {
        if (controlServices) controlServices.setVisible(visible)
        if (peripheralMonitor) peripheralMonitor.setCenterVisible(visible)
    }

    component Caption: Text {
        color: "#A0AAB9"
        font.pixelSize: 10
        font.letterSpacing: 1
    }
    component Rule: Rectangle {
        Layout.fillWidth: true
        Layout.preferredHeight: 1
        color: "#303640"
    }
    component Info: RowLayout {
        id: info
        required property string label
        required property string value
        Layout.fillWidth: true
        Text { text: info.label; color: "#A0AAB9"; font.pixelSize: 12 }
        Item { Layout.fillWidth: true }
        Text { text: info.value; color: "#EBEDF3"; font.pixelSize: 12; textFormat: Text.PlainText }
    }
    C.ScrollView {
        id: scroll
        anchors.fill: parent
        anchors.margins: 18
        contentWidth: availableWidth
        clip: true
        ColumnLayout {
            width: scroll.availableWidth
            spacing: 12
            RowLayout {
                Layout.fillWidth: true
                ColumnLayout {
                    Layout.fillWidth: true
                    spacing: 2
                    Caption { text: "CONTROL CENTER"; color: themeManager.values.accent }
                    Text { text: systemMonitor.clock; color: "#EBEDF3"; font.pixelSize: 36; font.weight: Font.Light }
                    Text { text: systemMonitor.date; color: "#A0AAB9"; font.pixelSize: 11 }
                }
                QuickTile { Layout.preferredWidth: 56; Layout.preferredHeight: 46; glyph: "×"; label: "Close"; onTriggered: center.hide() }
            }
            Rule {}
            Caption { text: "QUICK ACTIONS" }
            RowLayout {
                Layout.fillWidth: true
                QuickTile { Layout.fillWidth: true; Layout.preferredHeight: 52; iconName: "edit"; label: "Edit desktop"; onTriggered: mediaUi.editDesktop() }
                QuickTile { Layout.fillWidth: true; Layout.preferredHeight: 52; iconName: "settings"; label: "Settings"; onTriggered: mediaUi.openSettings() }
            }
            Rectangle {
                Layout.fillWidth: true
                Layout.preferredHeight: warpBody.implicitHeight + 24
                radius: 12
                color: "#1D2027"
                ColumnLayout {
                    id: warpBody
                    anchors.left: parent.left; anchors.right: parent.right; anchors.top: parent.top
                    anchors.margins: 12
                    spacing: 6
                    RowLayout {
                        Layout.fillWidth: true
                        ColumnLayout {
                            Layout.fillWidth: true
                            Text { text: "Cloudflare WARP"; color: "#EBEDF3"; font.pixelSize: 14 }
                            Text {
                                text: !controlServices.available ? "Not installed" : controlServices.busy && controlServices.status === "unknown" ? "Checking…" : controlServices.status === "unknown" ? "Status unavailable" : controlServices.status.charAt(0).toUpperCase() + controlServices.status.slice(1)
                                color: controlServices.status === "connected" ? "#98C5A8" : "#A0AAB9"
                                font.pixelSize: 11
                            }
                        }
                        QuickTile {
                            Layout.preferredWidth: 90; Layout.preferredHeight: 46
                            iconName: "warp"; label: controlServices.status === "connected" ? "Disconnect" : "Connect"
                            selected: controlServices.status === "connected"
                            usable: controlServices.available && !controlServices.busy && (controlServices.status === "connected" || controlServices.status === "disconnected")
                            onTriggered: controlServices.toggleWarp()
                        }
                    }
                    Text {
                        visible: controlServices.message !== ""
                        Layout.fillWidth: true
                        text: controlServices.message
                        textFormat: Text.PlainText
                        wrapMode: Text.Wrap
                        color: "#A0AAB9"
                        font.pixelSize: 11
                    }
                }
            }
            Rule {}
            Caption { text: "MEDIA" }
            MediaCard { Layout.fillWidth: true; Layout.preferredHeight: implicitHeight; interactive: true; framed: false }
            Text {
                Layout.fillWidth: true
                visible: mediaMonitor.diagnostic !== ""
                text: mediaMonitor.diagnostic
                textFormat: Text.PlainText
                wrapMode: Text.WordWrap
                color: "#E59A9A"
                font.pixelSize: 11
            }
            C.CheckBox { text: "Show media on desktop"; checked: mediaUi.desktopEnabled; onToggled: mediaUi.setDesktopEnabled(checked) }
            Rule {}
            Caption { text: "PERIPHERALS" }
            Repeater {
                model: ["x11", "dualsense"]
                Rectangle {
                    required property string modelData
                    readonly property var device: peripheralMonitor.devices[modelData] || ({})
                    Layout.fillWidth: true; Layout.preferredHeight: 56
                    color: "#1D2027"; radius: 12
                    RowLayout {
                        anchors.fill: parent; anchors.margins: 10; spacing: 10
                        Image { Layout.preferredWidth: 24; Layout.preferredHeight: 24; source: modelData === "x11" ? "../assets/icons/ql-mouse.svg" : "../assets/icons/ql-gamepad.svg" }
                        ColumnLayout {
                            Layout.fillWidth: true; spacing: 3
                            Text { text: device.name || ""; color: "#EBEDF3"; font.pixelSize: 13 }
                            Text { text: device.percent >= 0 ? device.source : device.receiver ? "Receiver detected; battery unavailable" : device.present ? "Detected; battery not exposed" : "Not detected"; color: "#A0AAB9"; font.pixelSize: 10 }
                        }
                        Text { text: device.percent >= 0 ? device.percent + "%" : "N/A"; color: device.percent >= 0 && device.percent <= 20 ? "#E59A9A" : "#EBEDF3"; font.pixelSize: 16 }
                    }
                }
            }
            Rule {}
            Caption { text: "SYSTEM DETAILS" }
            Info { label: "CPU"; value: systemMonitor.cpu.toFixed(1) + "%" }
            Info { label: "RAM"; value: systemMonitor.ramUsed.toFixed(1) + " / " + systemMonitor.ramTotal.toFixed(1) + " GiB" }
            Info { label: "GPU"; value: gpuMonitor.usage >= 0 ? gpuMonitor.usage.toFixed(1) + "%" : "N/A" }
            Info { label: "GPU clock"; value: gpuMonitor.frequency >= 0 ? gpuMonitor.frequency.toFixed(0) + " MHz" : "N/A" }
            Info { visible: gpuMonitor.vramTotal > 0 && gpuMonitor.vramUsed >= 0; label: "VRAM"; value: (gpuMonitor.vramUsed / 1073741824).toFixed(1) + " / " + (gpuMonitor.vramTotal / 1073741824).toFixed(1) + " GiB" }
            Info { label: "CPU temperature"; value: hardwareMonitor.cpuTemperature >= 0 ? hardwareMonitor.cpuTemperature.toFixed(0) + "°C" : "N/A" }
            Info { visible: gpuMonitor.temperature >= 0; label: "GPU temperature"; value: gpuMonitor.temperature.toFixed(0) + "°C" }
            Info { visible: hardwareMonitor.batteryAvailable; label: "Battery"; value: hardwareMonitor.batteryPercent.toFixed(0) + "%" }
            Info { label: "Root storage"; value: hardwareMonitor.diskPercent.toFixed(1) + "%" }
            Info { label: "Uptime"; value: hardwareMonitor.uptime }
            Item { Layout.preferredHeight: 4 }
        }
    }
}
