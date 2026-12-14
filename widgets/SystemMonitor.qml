
import QtQuick
import QtQuick.Window
import QtQuick.Layouts

Window {
    id: root

    width: themeManager.values.width
    readonly property var sections: themeManager.sections
    readonly property bool refined: themeManager.visualStyle === "refined"
    readonly property bool transparentTheme: themeManager.preset !== "dark"
    readonly property bool workspaceVisible: root.sections.workspaces && workspaceMonitor.available
    readonly property bool metricsVisible: root.sections.cpu || root.sections.ram || root.sections.gpu || root.sections.disk
    readonly property bool desktopGpuTemp: root.sections.temperature && !hardwareMonitor.batteryAvailable && gpuMonitor.temperature >= 0
    readonly property bool sensorsVisible: root.sections.temperature || (root.sections.battery && hardwareMonitor.batteryAvailable) || root.desktopGpuTemp
    height: Math.ceil(contentLayout.implicitHeight + 2 * contentPadding)

    readonly property int contentPadding: themeManager.values.padding

    visible: false

    title: "QuietLayer - System Monitor"
    color: "transparent"

    flags: Qt.Tool
         | Qt.FramelessWindowHint
         | Qt.WindowStaysOnBottomHint
         | Qt.WindowDoesNotAcceptFocus

    readonly property color accent: themeManager.values.accent
    readonly property color foreground: themeManager.values.foreground
    readonly property color secondary: themeManager.values.secondary
    readonly property color muted: themeManager.values.muted
    readonly property color separator: themeManager.values.separator

    readonly property color panelColor: themeManager.values.background
    readonly property color surfaceColor: themeManager.values.surface

    readonly property color successColor: themeManager.values.success
    readonly property color dangerColor: themeManager.values.danger

    readonly property int cornerRadius: themeManager.values.radius
    readonly property int contentSpacing: themeManager.values.spacing
    readonly property int panelBorderWidth: themeManager.values.borderWidth

    property bool animationsEnabled: themeManager.values.animations
    property bool editMode: false

    component Metric: ColumnLayout {
        id: metric

        required property string label
        required property string displayValue
        required property real percentage

        spacing: 7

        RowLayout {
            Layout.fillWidth: true

            Text {
                text: metric.label
                color: root.secondary
                font.pixelSize: 12
            }

            Item {
                Layout.fillWidth: true
            }

            Text {
                text: metric.displayValue
                color: root.foreground
                font.pixelSize: 12
            }
        }

        Rectangle {
            id: track
            visible: root.sections.bars

            Layout.fillWidth: true
            Layout.preferredHeight: root.refined ? 3 : 5

            radius: height / 2
            color: root.separator

            Rectangle {
                height: parent.height
                width: parent.width * Math.max(
                    0, Math.min(1, metric.percentage / 100)
                )

                radius: height / 2
                color: root.accent

                Behavior on width {
                    enabled: root.animationsEnabled

                    NumberAnimation {
                        duration: 180
                        easing.type: Easing.OutCubic
                    }                    
                }
            }
        }
    }

    Rectangle {
        anchors.fill: parent

        radius: root.cornerRadius
        color: root.panelColor

        border.width: root.editMode ? 2 : root.panelBorderWidth

        border.color: root.editMode
            ? root.accent
            : (themeManager.preset === "outline" ? root.accent : root.separator)

        ColumnLayout {
            id: contentLayout

            anchors.top: parent.top
            anchors.left: parent.left
            anchors.right: parent.right
            anchors.margins: root.contentPadding

            height: implicitHeight
            spacing: themeManager.profile === "compact" ? Math.min(6, root.contentSpacing) : root.contentSpacing

            RowLayout {
                Layout.fillWidth: true
                visible: root.sections.branding || root.editMode

                Text {
                    visible: root.sections.branding
                    text: "QUIETLAYER"
                    color: root.accent
                    font.pixelSize: 11
                    font.letterSpacing: 2
                    font.bold: true
                }

                Item {
                    Layout.fillWidth: true
                }         

                Text {
                    visible: root.editMode
                    text: "EDIT MODE"
                    color: root.editMode
                        ? root.accent
                        : root.muted
                    font.pixelSize: 10
                }
            }

            ColumnLayout {
                Layout.fillWidth: true
                spacing: 3
                Text {
                    Layout.fillWidth: true
                    visible: root.refined && root.sections.date
                    text: systemMonitor.date.toUpperCase()
                    color: root.secondary
                    font.pixelSize: 10
                    font.letterSpacing: 0.5
                }
                Text {
                    text: systemMonitor.clock
                    color: root.foreground
                    font.pixelSize: themeManager.profile === "compact" ? 36 : 46
                    font.weight: Font.Light
                }
                Text {
                    Layout.fillWidth: true
                    visible: root.sections.greeting
                    textFormat: Text.PlainText
                    text: systemMonitor.greeting.replace(/[.!]$/, "") + ", " + themeManager.displayName + "."
                    elide: Text.ElideRight
                    color: root.foreground
                    font.pixelSize: 14
                }
                Text {
                    visible: !root.refined && root.sections.date
                    text: systemMonitor.date
                    color: root.secondary
                    font.pixelSize: 11
                }
            }

            Rectangle {
                visible: root.metricsVisible || root.sensorsVisible
                Layout.fillWidth: true
                Layout.preferredHeight: 1
                color: root.separator
            }
            Text {
                visible: root.refined && root.metricsVisible
                text: "SYSTEM"
                color: root.muted
                font.pixelSize: 10
                font.letterSpacing: 1
            }

            Metric {
                visible: root.sections.cpu
                Layout.fillWidth: true

                label: "CPU"
                displayValue: systemMonitor.cpu.toFixed(1) + "%"
                percentage: systemMonitor.cpu
            }

            Metric {
                visible: root.sections.ram
                Layout.fillWidth: true

                label: "RAM"

                displayValue:
                    systemMonitor.ramUsed.toFixed(1)
                    + " / "
                    + systemMonitor.ramTotal.toFixed(1)
                    + " GiB"

                percentage: systemMonitor.ram
            }


            Metric {
                visible: root.sections.gpu
                Layout.fillWidth: true
            
                label: !root.refined && gpuMonitor.driver === "i915"
                    ? "GPU Render/3D"
                    : "GPU"
            
                displayValue: gpuMonitor.usage >= 0
                    ? gpuMonitor.usage.toFixed(1) + "%"
                    : "N/A"
            
                percentage: Math.max(0, gpuMonitor.usage)
            }
            
            RowLayout {
                visible: root.sections.gpu && root.sections.gpuDetails
                Layout.fillWidth: true
            
                Text {
                    text: gpuMonitor.name
                    color: root.muted
                    font.pixelSize: 10
                }
            
                Item {
                    Layout.fillWidth: true
                }
            
                Text {
                    text: gpuMonitor.frequency >= 0
                        ? gpuMonitor.frequency.toFixed(0) + " MHz"
                        : "N/A"
            
                    color: root.secondary
                    font.pixelSize: 10
                }
            }
            
            RowLayout {
                visible: root.sections.gpu && root.sections.gpuDetails && gpuMonitor.vramTotal > 0 && gpuMonitor.vramUsed >= 0
                Layout.fillWidth: true
                Text {
                    text: "VRAM"
                    color: root.secondary
                    font.pixelSize: 10
                }
                Item { Layout.fillWidth: true }
                Text {
                    text: (gpuMonitor.vramUsed / 1073741824).toFixed(1) + " / " + (gpuMonitor.vramTotal / 1073741824).toFixed(1) + " GiB"
                    color: root.foreground
                    font.pixelSize: 10
                }
            }


            Metric {
                visible: root.sections.disk
                Layout.fillWidth: true

                label: "SSD"
                displayValue: hardwareMonitor.diskPercent.toFixed(1) + "%"
                percentage: hardwareMonitor.diskPercent
            }

            RowLayout {
                visible: root.sensorsVisible
                Layout.fillWidth: true
                spacing: 8

                Rectangle {
                    visible: root.sections.temperature
                    Layout.fillWidth: true
                    Layout.preferredHeight: 66

                    radius: 12
                    color: root.surfaceColor

                    Column {
                        anchors.fill: parent
                        anchors.margins: 12
                        spacing: 5

                        Row {
                            anchors.horizontalCenter: (root.refined || root.transparentTheme) ? parent.horizontalCenter : undefined
                            spacing: 4
                            Image {
                                visible: root.refined
                                width: visible ? 12 : 0
                                height: 12
                                source: "../assets/icons/thermometer.svg"
                                sourceSize.width: 24
                                sourceSize.height: 24
                            }
                            Text {
                                text: "CPU TEMP"
                                color: root.secondary
                                font.pixelSize: 10
                                font.letterSpacing: 0.5
                            }
                        }

                        Text {
                            width: parent.width
                            horizontalAlignment: (root.refined || root.transparentTheme)
                                ? Text.AlignHCenter : Text.AlignLeft

                            text: hardwareMonitor.cpuTemperature >= 0
                                ? hardwareMonitor.cpuTemperature.toFixed(0) + "°C"
                                : "N/A"

                            color: hardwareMonitor.cpuTemperature >= 85
                                ? root.dangerColor
                                : root.foreground

                            font.pixelSize: 22
                            font.weight: Font.Light
                        }
                    }
                }

                Rectangle {
                    visible: root.sections.battery && hardwareMonitor.batteryAvailable

                    Layout.fillWidth: true
                    Layout.preferredHeight: 66

                    radius: 12
                    color: root.surfaceColor

                    Column {
                        anchors.fill: parent
                        anchors.margins: 12
                        spacing: 5

                        Row {
                            anchors.horizontalCenter: (root.refined || root.transparentTheme) ? parent.horizontalCenter : undefined
                            spacing: 4
                            Image {
                                visible: root.refined
                                width: visible ? 12 : 0
                                height: 12
                                source: "../assets/icons/battery.svg"
                                sourceSize.width: 24
                                sourceSize.height: 24
                            }
                            Text {
                                text: hardwareMonitor.batteryPlugged ? "PLUGGED IN" : "BATTERY"
                                color: root.secondary
                                font.pixelSize: 10
                                font.letterSpacing: 0.5
                            }
                        }

                        Text {
                            width: parent.width
                            horizontalAlignment: (root.refined || root.transparentTheme)
                                ? Text.AlignHCenter : Text.AlignLeft

                            text: hardwareMonitor.batteryPercent.toFixed(0) + "%"

                            color: hardwareMonitor.batteryPercent <= 20
                                ? root.dangerColor
                                : root.successColor

                            font.pixelSize: 22
                            font.weight: Font.Light
                        }
                    }
                }
                Rectangle {
                    visible: root.desktopGpuTemp
                    Layout.fillWidth: true
                    Layout.preferredHeight: 66
                    radius: 12
                    color: root.surfaceColor
                    Column {
                        anchors.fill: parent
                        anchors.margins: 12
                        spacing: 5
                        Row {
                            anchors.horizontalCenter: (root.refined || root.transparentTheme) ? parent.horizontalCenter : undefined
                            spacing: 4
                            Image {
                                visible: root.refined
                                width: visible ? 12 : 0
                                height: 12
                                source: "../assets/icons/thermometer.svg"
                                sourceSize.width: 24
                                sourceSize.height: 24
                            }
                            Text {
                                text: "GPU TEMP"
                                color: root.secondary
                                font.pixelSize: 10
                                font.letterSpacing: 0.5
                            }
                        }
                        Text {
                            width: parent.width
                            horizontalAlignment: (root.refined || root.transparentTheme) ? Text.AlignHCenter : Text.AlignLeft
                            text: gpuMonitor.temperature >= 0 ? gpuMonitor.temperature.toFixed(0) + "°C" : "N/A"
                            color: gpuMonitor.temperature >= 85 ? root.dangerColor : root.foreground
                            font.pixelSize: 22
                            font.weight: Font.Light
                        }
                    }
                }

            }

            Rectangle {
                visible: root.workspaceVisible
                Layout.fillWidth: true
                Layout.preferredHeight: 1

                color: root.separator
            }


            RowLayout {
                visible: root.sections.workspaces && workspaceMonitor.available
            
                Layout.fillWidth: true
            
                Text {
                    visible: !root.refined
                    text: "WORKSPACES"
                    color: root.secondary
                    font.pixelSize: 10
                    font.letterSpacing: 1
                }
            
                Item {
                    Layout.fillWidth: true
                }
            
                Row {
                    spacing: 7
            
                    Repeater {
                        model: root.sections.workspaces && workspaceMonitor.available
                            ? workspaceMonitor.count
                            : 0
            
                        Rectangle {
                            required property int index
            
                            readonly property bool active:
                                index === workspaceMonitor.current
            
                            width: active ? 21 : 7
                            height: 7
                            radius: height / 2
            
                            color: active
                                ? root.accent
                                : root.separator
            
                            Behavior on width {
                                enabled: root.animationsEnabled
            
                                NumberAnimation {
                                    duration: 180
                                    easing.type: Easing.OutCubic
                                }
                            }
                        }
                    }
                }
                Item {
                    visible: root.refined
                    Layout.fillWidth: true
                }
            }
            
            Rectangle {
                visible: root.sections.uptime
                Layout.fillWidth: true
                Layout.preferredHeight: 1
                color: root.separator
            }

            RowLayout {
                visible: root.sections.uptime
                Layout.fillWidth: true
                Item { Layout.fillWidth: true }
                Text {
                    text: "Uptime: " + hardwareMonitor.uptime
                    color: root.muted
                    font.pixelSize: 10
                }
                Item { Layout.fillWidth: true }
            }
        }

        Window {
            id: editOverlay

            transientParent: null

            title: "QuietLayer - Layout Editor"

            x: root.x
            y: root.y

            width: root.width
            height: root.height

            visible: root.editMode
            color: "transparent"

            flags: Qt.Tool
                 | Qt.FramelessWindowHint
                 | Qt.X11BypassWindowManagerHint
                 | Qt.WindowDoesNotAcceptFocus

            Rectangle {
                anchors.fill: parent

                radius: root.cornerRadius
                color: "#10000000"

                border.width: 2
                border.color: root.accent
            }

            MouseArea {
                anchors.fill: parent

                acceptedButtons: Qt.LeftButton
                               | Qt.RightButton

                cursorShape: Qt.SizeAllCursor

                onPressed: function(mouse) {
                    if (mouse.button === Qt.LeftButton) {
                        layoutManager.beginDrag()
                    }
                }

                onPositionChanged: function(mouse) {
                    if (pressedButtons & Qt.LeftButton) {
                        layoutManager.dragToCursor()
                    }
                }

                onReleased: function(mouse) {
                    if (mouse.button === Qt.LeftButton) {
                        layoutManager.endDrag()
                    }
                }

                onCanceled: {
                    layoutManager.endDrag()
                }

                onClicked: function(mouse) {
                    if (mouse.button === Qt.RightButton) {
                        layoutManager.toggleEditMode()
                    }
                }
            }
        }
    }
}
