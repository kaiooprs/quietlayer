import QtQuick
import QtQuick.Layouts

RowLayout {
    id: buttons
    property bool interactive: true
    property bool inputOnly: false
    readonly property var track: mediaMonitor.data
    property color accent: themeManager.values.accent
    spacing: 8
    Repeater {
        model: ["Previous", "PlayPause", "Next"]
        Rectangle {
            id: key
            required property string modelData
            Layout.fillWidth: true
            Layout.preferredHeight: 28
            radius: 8
            readonly property bool usable: mediaMonitor.active && !!buttons.track.canControl && (modelData === "Previous" ? !!buttons.track.canPrevious : modelData === "Next" ? !!buttons.track.canNext : buttons.track.status === "Playing" ? !!buttons.track.canPause : !!buttons.track.canPlay)
            color: buttons.inputOnly ? "transparent" : modelData === "PlayPause" ? Qt.tint(themeManager.values.surface, "#30888888") : "transparent"
            Image {
                anchors.centerIn: parent
                width: 20; height: 20
                source: "../assets/icons/ql-" + (key.modelData === "Previous" ? "prev" : key.modelData === "Next" ? "next" : buttons.track.status === "Playing" ? "pause" : "play") + ".svg"
                opacity: buttons.inputOnly ? 0 : key.usable ? 1 : 0.35
            }
            MouseArea {
                anchors.fill: parent
                enabled: buttons.interactive && key.usable
                hoverEnabled: enabled
                cursorShape: Qt.PointingHandCursor
                onClicked: mediaMonitor.control(key.modelData)
            }
        }
    }
}
