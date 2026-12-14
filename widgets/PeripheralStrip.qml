import QtQuick
import QtQuick.Layouts

RowLayout {
    id: strip
    spacing: 6
    Repeater {
        model: ["x11", "dualsense"]
        RowLayout {
            required property string modelData
            readonly property var device: peripheralMonitor.devices[modelData] || ({})
            Layout.fillWidth: true
            spacing: 4
            Image {
                Layout.preferredWidth: 15; Layout.preferredHeight: 15
                source: modelData === "x11" ? "../assets/icons/ql-mouse.svg" : "../assets/icons/ql-gamepad.svg"
                opacity: device.present ? 1 : 0.55
            }
            Text { text: modelData === "x11" ? "X11" : "DualSense"; font.pixelSize: 10; color: themeManager.values.secondary }
            Item { Layout.fillWidth: true }
            Text {
                text: Number(device.percent) >= 0 ? device.percent + "%" : device.receiver ? "RX" : device.present ? "ON" : "—"
                font.pixelSize: 11
                color: Number(device.percent) >= 0 && Number(device.percent) <= 20 ? themeManager.values.danger : themeManager.values.foreground
            }
        }
    }
}
