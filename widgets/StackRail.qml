import QtQuick
import QtQuick.Window
import QtQuick.Layouts

Window {
    id: root
    title: "QuietLayer - Quick Controls"
    color: "transparent"
    width: systemWidget ? systemWidget.width : 320
    height: Math.ceil(content.implicitHeight + 20)
    visible: !!stackManager && stackManager.railVisible
    flags: Qt.Tool | Qt.FramelessWindowHint | Qt.WindowStaysOnBottomHint | Qt.WindowDoesNotAcceptFocus
    onVisibleChanged: if (peripheralMonitor) peripheralMonitor.setRailVisible(visible)
    readonly property bool acceptsInput: visible && !!stackManager && !!systemWidget && stackManager.desktopInput && !systemWidget.editMode
    onAcceptsInputChanged: if (controlServices) controlServices.setRailVisible(acceptsInput)

    component Buttons: RowLayout {
        id: buttons
        property bool input: false
        spacing: 5
        QuickTile {
            Layout.fillWidth: true; Layout.preferredHeight: 46
            iconName: "warp"; label: "WARP"; interactive: buttons.input; inputOnly: buttons.input
            selected: controlServices.status === "connected"
            usable: controlServices.available && !controlServices.busy && (controlServices.status === "connected" || controlServices.status === "disconnected")
            onTriggered: controlServices.toggleWarp()
        }
        QuickTile {
            Layout.fillWidth: true; Layout.preferredHeight: 46
            iconName: "details"; label: "Details"; interactive: buttons.input; inputOnly: buttons.input
            onTriggered: stackManager.openCenter()
        }
        QuickTile {
            Layout.fillWidth: true; Layout.preferredHeight: 46
            iconName: "edit"; label: "Edit"; interactive: buttons.input; inputOnly: buttons.input
            onTriggered: mediaUi.editDesktop()
        }
        QuickTile {
            Layout.fillWidth: true; Layout.preferredHeight: 46
            iconName: "settings"; label: "Settings"; interactive: buttons.input; inputOnly: buttons.input
            onTriggered: stackManager.openSettings()
        }
    }
    Rectangle {
        anchors.fill: parent
        radius: themeManager.values.radius
        color: themeManager.values.background
        border.width: themeManager.values.borderWidth
        border.color: themeManager.preset === "outline" ? themeManager.values.accent : themeManager.values.separator
    }
    ColumnLayout {
        id: content
        anchors.top: parent.top; anchors.left: parent.left; anchors.right: parent.right
        anchors.margins: 10; spacing: 7
        Text { text: root.acceptsInput ? "QUICK CONTROLS" : "QUICK CONTROLS · SHOW DESKTOP"; color: themeManager.values.secondary; font.pixelSize: 10; font.letterSpacing: 1 }
        Buttons { id: visibleButtons; Layout.fillWidth: true; Layout.preferredHeight: 46 }
        Rectangle { Layout.fillWidth: true; Layout.preferredHeight: 1; color: themeManager.values.separator }
        PeripheralStrip { Layout.fillWidth: true }
    }
    Connections { target: systemWidget; function onEditModeChanged() { if (stackManager) stackManager.requestReflow() } }
    Window {
        transientParent: null
        title: "QuietLayer - Quick Controls Input"
        x: root.x + content.x + visibleButtons.x; y: root.y + content.y + visibleButtons.y
        width: visibleButtons.width; height: visibleButtons.height
        visible: root.acceptsInput
        color: "transparent"
        flags: Qt.Tool | Qt.FramelessWindowHint | Qt.X11BypassWindowManagerHint | Qt.WindowDoesNotAcceptFocus
        Buttons { anchors.fill: parent; input: true }
    }
}
