
import QtQuick
import QtQuick.Window
import QtQuick.Layouts

Window {
    id: root

    width: 320
    height: 420
    visible: false

    title: "QuietLayer - System Monitor"
    color: "transparent"

    flags: Qt.Tool
         | Qt.FramelessWindowHint
         | Qt.WindowStaysOnBottomHint
         | Qt.WindowDoesNotAcceptFocus

    readonly property color accent: "#A8BEDB"
    readonly property color foreground: "#EBEDF3"
    readonly property color secondary: "#A0AAB9"
    readonly property color muted: "#778293"
    readonly property color separator: "#303640"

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

            Layout.fillWidth: true
            Layout.preferredHeight: 5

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
                    NumberAnimation {
                        duration: 250
                        easing.type: Easing.OutCubic
                    }
                }
            }
        }
    }

    Rectangle {
        anchors.fill: parent

        radius: 20
        color: "#F0191C23"

        border.width: 1
        border.color: root.separator

        ColumnLayout {
            anchors.fill: parent
            anchors.margins: 22
            spacing: 12

            RowLayout {
                Layout.fillWidth: true

                Text {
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
                    text: "v0.1.0"
                    color: root.muted
                    font.pixelSize: 10
                }
            }

            ColumnLayout {
                spacing: 3

                Text {
                    text: systemMonitor.clock
                    color: root.foreground
                    font.pixelSize: 46
                    font.weight: Font.Light
                }

                Text {
                    text: systemMonitor.greeting
                    color: root.foreground
                    font.pixelSize: 14
                }

                Text {
                    text: systemMonitor.date
                    color: root.secondary
                    font.pixelSize: 11
                }
            }

            Rectangle {
                Layout.fillWidth: true
                Layout.preferredHeight: 1

                color: root.separator
            }

            Metric {
                Layout.fillWidth: true

                label: "CPU"
                displayValue: systemMonitor.cpu.toFixed(1) + "%"
                percentage: systemMonitor.cpu
            }

            Metric {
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
                Layout.fillWidth: true

                label: "SSD"
                displayValue: hardwareMonitor.diskPercent.toFixed(1) + "%"
                percentage: hardwareMonitor.diskPercent
            }

            RowLayout {
                Layout.fillWidth: true
                spacing: 8

                Rectangle {
                    Layout.fillWidth: true
                    Layout.preferredHeight: 66

                    radius: 12
                    color: "#22262E"

                    Column {
                        anchors.fill: parent
                        anchors.margins: 12
                        spacing: 5

                        Text {
                            text: "CPU TEMP"
                            color: root.secondary
                            font.pixelSize: 10
                            font.letterSpacing: 1
                        }

                        Text {
                            text: hardwareMonitor.cpuTemperature >= 0
                                ? hardwareMonitor.cpuTemperature.toFixed(0) + "°C"
                                : "N/A"

                            color: hardwareMonitor.cpuTemperature >= 85
                                ? "#E59A9A"
                                : root.foreground

                            font.pixelSize: 22
                            font.weight: Font.Light
                        }
                    }
                }

                Rectangle {
                    visible: hardwareMonitor.batteryAvailable

                    Layout.fillWidth: true
                    Layout.preferredHeight: 66

                    radius: 12
                    color: "#22262E"

                    Column {
                        anchors.fill: parent
                        anchors.margins: 12
                        spacing: 5

                        Text {
                            text: hardwareMonitor.batteryPlugged
                                ? "PLUGGED IN"
                                : "BATTERY"

                            color: root.secondary
                            font.pixelSize: 10
                            font.letterSpacing: 1
                        }

                        Text {
                            text: hardwareMonitor.batteryPercent.toFixed(0) + "%"

                            color: hardwareMonitor.batteryPercent <= 20
                                ? "#E59A9A"
                                : "#98C5A8"

                            font.pixelSize: 22
                            font.weight: Font.Light
                        }
                    }
                }
            }


            Item {
                Layout.fillHeight: true
            }

            Rectangle {
                Layout.fillWidth: true
                Layout.preferredHeight: 1

                color: root.separator
            }

            RowLayout {
                Layout.fillWidth: true

                Rectangle {
                    width: 6
                    height: 6
                    radius: 3
                    color: "#98C5A8"
                }

                Text {
                    text: "System online"
                    color: root.muted
                    font.pixelSize: 10
                }

                Item {
                    Layout.fillWidth: true
                }

                Text {
                    text: "Uptime: " + hardwareMonitor.uptime
                    color: root.muted
                    font.pixelSize: 10
                }
            }
        }
    }
}
