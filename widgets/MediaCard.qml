import QtQuick
import QtQuick.Layouts
import QtQuick.Controls.Basic as C

Item {
    id: card
    property bool interactive: false
    property bool framed: true
    readonly property var track: mediaMonitor.data
    readonly property color accent: mediaUi.adaptiveColors && mediaMonitor.accent !== "" ? mediaMonitor.accent : themeManager.values.accent
    readonly property color foreground: themeManager.values.foreground
    readonly property color secondary: themeManager.values.secondary
    readonly property int inset: framed ? 16 : 2
    implicitWidth: 320
    implicitHeight: body.implicitHeight + 2 * inset
    function duration(t) {
        const s = Math.max(0, Math.floor(Number(t) || 0))
        const h = Math.floor(s / 3600)
        const m = Math.floor(s / 60) % 60
        return (h ? h + ":" + String(m).padStart(2, "0") : String(m)) + ":" + String(s % 60).padStart(2, "0")
    }
    Rectangle {
        anchors.fill: parent
        color: card.framed ? themeManager.values.background : "transparent"
        radius: themeManager.values.radius
        border.width: card.framed ? themeManager.values.borderWidth : 0
        border.color: themeManager.preset === "outline" ? card.accent : themeManager.values.separator
    }
    ColumnLayout {
        id: body
        anchors.top: parent.top
        anchors.left: parent.left
        anchors.right: parent.right
        anchors.margins: card.inset
        spacing: 9
        RowLayout {
            Layout.fillWidth: true
            spacing: 12
            Rectangle {
                Layout.preferredWidth: 60
                Layout.preferredHeight: 60
                radius: 8
                color: "#242830"
                clip: true
                Image {
                    anchors.fill: parent
                    source: mediaMonitor.artwork
                    fillMode: Image.PreserveAspectCrop
                    asynchronous: true
                    cache: false
                }
                Text {
                    anchors.centerIn: parent
                    visible: mediaMonitor.artwork === ""
                    text: "♫"
                    font.pixelSize: 27
                    color: card.accent
                }
            }
            ColumnLayout {
                Layout.fillWidth: true
                spacing: 3
                Text {
                    Layout.fillWidth: true
                    text: mediaMonitor.active ? (card.track.status === "Playing" ? "NOW PLAYING" : "PAUSED") : "MEDIA"
                    font.pixelSize: 10
                    font.letterSpacing: 1
                    color: card.accent
                }
                Text {
                    Layout.fillWidth: true
                    text: card.track.title || "Nothing playing"
                    textFormat: Text.PlainText
                    color: card.foreground
                    font.pixelSize: 15
                    font.weight: Font.DemiBold
                    elide: Text.ElideRight
                }
                Text {
                    Layout.fillWidth: true
                    text: card.track.artist || card.track.player || "Start a media player"
                    textFormat: Text.PlainText
                    font.pixelSize: 11
                    color: card.secondary
                    elide: Text.ElideRight
                }
            }
        }
        Rectangle {
            visible: mediaMonitor.active && Number(card.track.length) > 0
            Layout.fillWidth: true
            Layout.preferredHeight: 3
            radius: 2
            color: themeManager.values.separator
            Rectangle {
                height: parent.height
                width: parent.width * Math.max(0, Math.min(1, Number(card.track.position || 0) / Math.max(1, Number(card.track.length || 0))))
                radius: 2
                color: card.accent
            }
        }
        RowLayout {
            visible: mediaMonitor.active && Number(card.track.length) > 0
            Layout.fillWidth: true
            Text { text: card.duration(card.track.position); font.pixelSize: 10; color: card.secondary }
            Item { Layout.fillWidth: true }
            Text { text: card.duration(card.track.length); font.pixelSize: 10; color: card.secondary }
        }
        RowLayout {
            visible: card.interactive
            Layout.alignment: Qt.AlignHCenter
            spacing: 8
            C.Button {
                text: "Previous"
                enabled: mediaMonitor.active && !!card.track.canControl && !!card.track.canPrevious
                onClicked: mediaMonitor.control("Previous")
            }
            C.Button {
                text: card.track.status === "Playing" ? "Pause" : "Play"
                enabled: mediaMonitor.active && !!card.track.canControl && (card.track.status === "Playing" ? !!card.track.canPause : !!card.track.canPlay)
                onClicked: mediaMonitor.control("PlayPause")
            }
            C.Button {
                text: "Next"
                enabled: mediaMonitor.active && !!card.track.canControl && !!card.track.canNext
                onClicked: mediaMonitor.control("Next")
            }
        }
    }
}
