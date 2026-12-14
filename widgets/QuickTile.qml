import QtQuick
import QtQuick.Layouts

Rectangle {
    id: tile
    property string glyph: ""
    property string iconName: ""
    property string label: ""
    property bool interactive: true
    property bool usable: true
    property bool selected: false
    property bool inputOnly: false
    signal triggered()
    implicitHeight: 46
    radius: 10
    color: inputOnly ? "transparent" : selected ? Qt.tint(themeManager.values.surface, "#4088AACC") : hit.containsMouse ? "#30888888" : Qt.tint(themeManager.values.surface, "#18888888")
    border.width: !inputOnly && selected ? 1 : 0
    border.color: themeManager.values.accent
    Column {
        anchors.centerIn: parent
        spacing: 2
        opacity: tile.inputOnly ? 0 : tile.usable ? 1 : 0.4
        Image { visible: tile.iconName !== ""; anchors.horizontalCenter: parent.horizontalCenter; width: 19; height: 19; source: tile.iconName !== "" ? "../assets/icons/ql-" + tile.iconName + ".svg" : "" }
        Text { visible: tile.iconName === ""; anchors.horizontalCenter: parent.horizontalCenter; text: tile.glyph; font.pixelSize: 17; color: themeManager.values.accent }
        Text { anchors.horizontalCenter: parent.horizontalCenter; text: tile.label; font.pixelSize: 10; color: themeManager.values.foreground }
    }
    MouseArea {
        id: hit
        anchors.fill: parent
        enabled: tile.interactive && tile.usable
        hoverEnabled: enabled
        cursorShape: Qt.PointingHandCursor
        onClicked: tile.triggered()
    }
}
