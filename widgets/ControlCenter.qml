import QtQuick
import QtQuick.Layouts
import QtQuick.Controls.Basic as C

C.ApplicationWindow {
    id: center
    title: "QuietLayer Control Center"
    visible: false
    width: 390
    height: Math.ceil(content.implicitHeight + 40)
    color: "#111318"
    palette.window: "#111318"
    palette.windowText: "#EBEDF3"
    palette.text: "#EBEDF3"
    palette.button: "#252A33"
    palette.buttonText: "#EBEDF3"
    palette.highlight: themeManager.values.accent
    palette.highlightedText: "#111318"
    onClosing: function(event) { event.accepted = false; center.hide() }
    ColumnLayout {
        id: content
        anchors.top: parent.top
        anchors.left: parent.left
        anchors.right: parent.right
        anchors.margins: 20
        spacing: 14
        RowLayout {
            Layout.fillWidth: true
            ColumnLayout {
                Layout.fillWidth: true
                spacing: 2
                Text { text: "CONTROL CENTER"; color: themeManager.values.accent; font.pixelSize: 10; font.letterSpacing: 1.5 }
                Text { text: systemMonitor.clock; color: "#EBEDF3"; font.pixelSize: 36; font.weight: Font.Light }
                Text { text: systemMonitor.date; color: "#A0AAB9"; font.pixelSize: 11 }
            }
            C.Button { text: "Close"; onClicked: center.hide() }
        }
        Rectangle { Layout.fillWidth: true; Layout.preferredHeight: 1; color: "#303640" }
        MediaCard {
            Layout.fillWidth: true
            Layout.preferredHeight: implicitHeight
            interactive: true
            framed: false
        }
        Text {
            Layout.fillWidth: true
            visible: mediaMonitor.diagnostic !== ""
            text: mediaMonitor.diagnostic
            wrapMode: Text.WordWrap
            color: "#E59A9A"
            font.pixelSize: 11
        }
        Rectangle { Layout.fillWidth: true; Layout.preferredHeight: 1; color: "#303640" }
        RowLayout {
            Layout.fillWidth: true
            Text { text: "CPU  " + systemMonitor.cpu.toFixed(1) + "%"; color: "#CDD4E0"; font.pixelSize: 12 }
            Item { Layout.fillWidth: true }
            Text { text: "RAM  " + systemMonitor.ramUsed.toFixed(1) + " GiB"; color: "#CDD4E0"; font.pixelSize: 12 }
        }
        Text { text: "Uptime: " + hardwareMonitor.uptime; color: "#A0AAB9"; font.pixelSize: 11 }
        C.CheckBox { text: "Show media on desktop"; checked: mediaUi.desktopEnabled; onToggled: mediaUi.setDesktopEnabled(checked) }
        RowLayout {
            Layout.fillWidth: true
            C.Button { Layout.fillWidth: true; text: "Edit desktop"; onClicked: mediaUi.editDesktop() }
            C.Button { Layout.fillWidth: true; text: "Settings"; onClicked: mediaUi.openSettings() }
        }
    }
}
