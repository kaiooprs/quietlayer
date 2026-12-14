import QtQuick
import QtQuick.Window

Window {
    id: root
    title: "QuietLayer - Media Widget"
    color: "transparent"
    width: stackManager.enabled ? systemWidget.width : mediaUi.width
    height: Math.ceil(card.implicitHeight)
    visible: mediaUi.ready && mediaUi.desktopEnabled && stackManager.allowsMedia && (mediaMonitor.active || systemWidget.editMode)
    flags: Qt.Tool | Qt.FramelessWindowHint | Qt.WindowStaysOnBottomHint | Qt.WindowDoesNotAcceptFocus

    MediaCard {
        id: card
        anchors.fill: parent
        interactive: false
    }
    Window {
        id: overlay
        transientParent: null
        title: "QuietLayer - Media Editor"
        x: root.x
        y: root.y
        width: root.width
        height: root.height
        visible: root.visible && systemWidget.editMode && !stackManager.enabled
        color: "transparent"
        flags: Qt.Tool | Qt.FramelessWindowHint | Qt.X11BypassWindowManagerHint | Qt.WindowDoesNotAcceptFocus
        Rectangle {
            anchors.fill: parent
            radius: themeManager.values.radius
            color: "#10000000"
            border.width: 2
            border.color: themeManager.values.accent
        }
        MouseArea {
            anchors.fill: parent
            acceptedButtons: Qt.LeftButton | Qt.RightButton
            cursorShape: Qt.SizeAllCursor
            onPressed: function(mouse) { if (mouse.button === Qt.LeftButton) mediaUi.beginDrag() }
            onPositionChanged: function(mouse) { if (pressedButtons & Qt.LeftButton) mediaUi.dragToCursor() }
            onReleased: function(mouse) { if (mouse.button === Qt.LeftButton) mediaUi.endDrag() }
            onCanceled: mediaUi.endDrag()
            onClicked: function(mouse) { if (mouse.button === Qt.RightButton) mediaUi.finishEdit() }
        }
    }
    Connections {
        target: systemWidget
        function onEditModeChanged() { if (!systemWidget.editMode) mediaUi.endDrag() }
    }
}
