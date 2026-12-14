import QtQuick
import QtQuick.Window
import QtQuick.Layouts

Window {
    id: root
    title: "QuietLayer - Quick Actions"
    color: "transparent"
    width: systemWidget.width
    height: 54
    visible: stackManager.railVisible
    flags: Qt.Tool | Qt.FramelessWindowHint | Qt.WindowStaysOnBottomHint | Qt.WindowDoesNotAcceptFocus

    component RailButtons: RowLayout {
        id: buttons
        property bool interactive: false
        spacing: 6
        Repeater {
            model: ["Controls", "Settings"]
            Rectangle {
                required property int index
                required property string modelData
                Layout.fillWidth: true
                Layout.fillHeight: true
                radius: Math.min(10, themeManager.values.radius)
                color: buttons.interactive && hit.containsMouse ? "#25888888" : "transparent"
                Row {
                    anchors.centerIn: parent
                    spacing: 6
                    opacity: buttons.interactive ? 0 : 1
                    Text {
                        anchors.verticalCenter: parent.verticalCenter
                        text: index === 0 ? "☷" : "⚙"
                        color: themeManager.values.accent
                        font.pixelSize: 16
                    }
                    Text {
                        anchors.verticalCenter: parent.verticalCenter
                        text: modelData
                        color: themeManager.values.foreground
                        font.pixelSize: 11
                    }
                }
                MouseArea {
                    id: hit
                    anchors.fill: parent
                    enabled: buttons.interactive
                    hoverEnabled: buttons.interactive
                    cursorShape: Qt.PointingHandCursor
                    onClicked: index === 0 ? stackManager.openCenter() : stackManager.openSettings()
                }
            }
        }
    }

    Rectangle {
        anchors.fill: parent
        radius: themeManager.values.radius
        color: themeManager.values.background
        border.width: themeManager.values.borderWidth
        border.color: themeManager.preset === "outline" ? themeManager.values.accent : themeManager.values.separator
    }
    RailButtons { anchors.fill: parent; anchors.margins: 6 }
    Rectangle {
        anchors.centerIn: parent
        width: 1; height: 22
        color: themeManager.values.separator
    }

    Connections {
        target: systemWidget
        function onEditModeChanged() { stackManager.requestReflow() }
    }

    // Nemo owns the desktop input layer. Only bypass the WM in Show Desktop,
    // never during normal application use or while editing the desktop.
    Window {
        id: inputOverlay
        transientParent: null
        title: "QuietLayer - Quick Actions Input"
        x: root.x; y: root.y
        width: root.width; height: root.height
        visible: root.visible && stackManager.desktopInput && !systemWidget.editMode
        color: "transparent"
        flags: Qt.Tool | Qt.FramelessWindowHint | Qt.X11BypassWindowManagerHint | Qt.WindowDoesNotAcceptFocus
        RailButtons { anchors.fill: parent; anchors.margins: 6; interactive: true }
    }
}
