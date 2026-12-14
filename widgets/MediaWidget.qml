import QtQuick
import QtQuick.Window

Window {
    id: root
    title: "QuietLayer - Media Widget"
    color: "transparent"
    width: stackManager && stackManager.enabled && systemWidget ? systemWidget.width : (mediaUi ? mediaUi.width : 320)
    height: Math.ceil(card.implicitHeight)
    visible: !!mediaUi && !!systemWidget && !!stackManager && mediaUi.ready && mediaUi.desktopEnabled && stackManager.allowsMedia && (mediaMonitor.active || systemWidget.editMode)
    flags: Qt.Tool | Qt.FramelessWindowHint | Qt.WindowStaysOnBottomHint | Qt.WindowDoesNotAcceptFocus

    MediaCard {
        id: card
        anchors.fill: parent
        interactive: false
        showPlayback: true
    }
    Window {
        id: overlay
        transientParent: null
        title: "QuietLayer - Media Editor"
        x: root.x
        y: root.y
        width: root.width
        height: root.height
        visible: root.visible && !!systemWidget && !!stackManager && systemWidget.editMode && !stackManager.enabled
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
    Window {
        transientParent: null
        title: "QuietLayer - Media Playback Input"
        x: root.x + card.inset + card.playbackRow.x
        y: root.y + card.inset + card.playbackRow.y
        width: card.playbackRow.width
        height: card.playbackRow.height
        visible: root.visible && !!stackManager && !!systemWidget && stackManager.desktopInput && !systemWidget.editMode && mediaMonitor.active
        color: "transparent"
        flags: Qt.Tool | Qt.FramelessWindowHint | Qt.X11BypassWindowManagerHint | Qt.WindowDoesNotAcceptFocus
        PlaybackButtons { anchors.fill: parent; inputOnly: true; accent: card.accent }
    }
    Connections {
        target: systemWidget
        function onEditModeChanged() { if (systemWidget && mediaUi && !systemWidget.editMode) mediaUi.endDrag() }
    }
}
