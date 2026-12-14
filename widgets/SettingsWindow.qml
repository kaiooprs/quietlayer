import QtQuick
import QtQuick.Window
import QtQuick.Layouts
import QtQuick.Controls.Basic as C

C.ApplicationWindow {
    id: settings
    title: "QuietLayer Settings"
    visible: false
    width: 710
    height: 620
    minimumWidth: 520
    minimumHeight: 390
    color: "#111318"
    palette.window: "#111318"
    palette.windowText: "#EBEDF3"
    palette.base: "#191C23"
    palette.alternateBase: "#22262E"
    palette.text: "#EBEDF3"
    palette.button: "#252A33"
    palette.buttonText: "#EBEDF3"
    palette.highlight: "#A8BEDB"
    palette.highlightedText: "#111318"

    property int page: 0
    readonly property color accent: themeManager.values.accent
    onClosing: function(event) {
        event.accepted = false
        settings.hide()
        themeManager.flush()
    }

    component QuietButton: C.Button {
        id: qb
        implicitHeight: 40
        padding: 10
        contentItem: Text {
            text: qb.text
            font: qb.font
            color: qb.enabled ? (qb.highlighted ? settings.accent : "#EBEDF3") : "#778293"
            horizontalAlignment: Text.AlignHCenter
            verticalAlignment: Text.AlignVCenter
            elide: Text.ElideRight
        }
        background: Rectangle {
            radius: 9
            color: qb.down ? "#343E4D" : qb.highlighted ? "#29313E" : qb.hovered ? "#252D38" : "#1C2027"
            border.width: qb.highlighted || qb.activeFocus ? 1 : 0
            border.color: settings.accent
        }
    }
    component Heading: Text {
        color: "#EBEDF3"
        font.pixelSize: 22
        font.weight: Font.DemiBold
        Layout.fillWidth: true
    }
    component Caption: Text {
        color: "#A0AAB9"
        font.pixelSize: 12
        wrapMode: Text.WordWrap
        Layout.fillWidth: true
    }
    component Rule: Rectangle {
        Layout.fillWidth: true
        Layout.preferredHeight: 1
        color: "#303640"
    }
    component SettingSlider: RowLayout {
        id: sliderRow
        required property string settingKey
        required property string label
        required property int low
        required property int high
        property string suffix: " px"
        Layout.fillWidth: true
        spacing: 12
        Text {
            Layout.preferredWidth: 140
            text: sliderRow.label
            color: "#CDD4E0"
            font.pixelSize: 13
        }
        C.Slider {
            Layout.fillWidth: true
            from: sliderRow.low
            to: sliderRow.high
            stepSize: 1
            value: Number(themeManager.values[sliderRow.settingKey])
            onMoved: themeManager.setValue(sliderRow.settingKey, Math.round(value))
        }
        Text {
            Layout.preferredWidth: 48
            horizontalAlignment: Text.AlignRight
            text: themeManager.values[sliderRow.settingKey] + sliderRow.suffix
            color: "#EBEDF3"
            font.pixelSize: 12
        }
    }
    component SectionCheck: C.CheckBox {
        id: sectionCheck
        required property string sectionKey
        checked: Boolean(themeManager.sections[sectionCheck.sectionKey])
        onToggled: themeManager.setSection(sectionCheck.sectionKey, checked)
        Layout.fillWidth: true
    }

    RowLayout {
        anchors.fill: parent
        anchors.margins: 20
        spacing: 20
        ColumnLayout {
            Layout.preferredWidth: 145
            Layout.fillHeight: true
            spacing: 8
            Text {
                text: "QUIETLAYER"
                color: settings.accent
                font.bold: true
                font.letterSpacing: 2
                font.pixelSize: 12
                Layout.bottomMargin: 12
            }
            Repeater {
                model: ["Appearance", "System Monitor", "About", "Media"]
                QuietButton {
                    required property int index
                    required property string modelData
                    text: modelData
                    Layout.fillWidth: true
                    highlighted: settings.page === index
                    onClicked: settings.page = index
                }
            }
            Item { Layout.fillHeight: true }
            Caption { text: "Changes apply instantly." }
            QuietButton {
                Layout.fillWidth: true
                text: "Close"
                onClicked: settings.close()
            }
        }
        Rectangle { Layout.fillHeight: true; Layout.preferredWidth: 1; color: "#303640" }
        C.ScrollView {
            id: scroll
            Layout.fillWidth: true
            Layout.fillHeight: true
            contentWidth: availableWidth
            clip: true
            ColumnLayout {
                width: scroll.availableWidth
                spacing: 14
                Heading { text: ["Appearance", "System Monitor", "About", "Media"][settings.page] }
                ColumnLayout {
                    visible: settings.page === 0
                    Layout.fillWidth: true
                    spacing: 14
                    Caption { text: "THEME PRESET" }
                    RowLayout {
                        Layout.fillWidth: true
                        Repeater {
                            model: themeManager.availablePresets
                            QuietButton {
                                required property string modelData
                                Layout.fillWidth: true
                                Layout.preferredHeight: 64
                                text: modelData === "dark" ? "Quiet Dark"
                                    : modelData === "outline" ? "Quiet Outline" : "Quiet Floating"
                                highlighted: themeManager.preset === modelData
                                onClicked: themeManager.setPreset(modelData)
                            }
                        }
                    }
                    Rule {}
                    Caption { text: "ACCENT COLOR" }
                    RowLayout {
                        Layout.fillWidth: true
                        spacing: 8
                        Repeater {
                            model: ["#A8BEDB", "#C8C8C8", "#98C5A8", "#B4A0D9", "#D9A0A8", "#D9C49E"]
                            Rectangle {
                                required property string modelData
                                Layout.preferredWidth: 27
                                Layout.preferredHeight: 27
                                radius: 14
                                color: modelData
                                border.width: settings.accent.toString().toUpperCase() === modelData.toUpperCase() ? 3 : 0
                                border.color: "#FFFFFF"
                                MouseArea { anchors.fill: parent; onClicked: themeManager.setValue("accent", parent.modelData) }
                            }
                        }
                        Item { Layout.fillWidth: true }
                    }
                    RowLayout {
                        Layout.fillWidth: true
                        C.TextField {
                            id: customColor
                            Layout.fillWidth: true
                            placeholderText: "#A8BEDB"
                            maximumLength: 7
                            validator: RegularExpressionValidator { regularExpression: /#[0-9A-Fa-f]{6}/ }
                            onAccepted: if (acceptableInput) themeManager.setValue("accent", text)
                        }
                        QuietButton {
                            text: "Apply color"
                            enabled: customColor.acceptableInput
                            onClicked: themeManager.setValue("accent", customColor.text)
                        }
                    }
                    Rule {}
                    SettingSlider { settingKey: "opacity"; label: "Background opacity"; low: 0; high: 100; suffix: "%"; enabled: themeManager.preset === "dark" }
                    SettingSlider { settingKey: "radius"; label: "Corner radius"; low: 0; high: 32 }
                    SettingSlider { settingKey: "padding"; label: "Padding"; low: 10; high: 30 }
                    SettingSlider { settingKey: "spacing"; label: "Spacing"; low: 4; high: 18 }
                    SettingSlider { settingKey: "width"; label: "Widget width"; low: 260; high: 400 }
                    C.CheckBox {
                        text: "Enable animations"
                        checked: themeManager.values.animations
                        onToggled: themeManager.setValue("animations", checked)
                    }
                    Caption { text: "Floating and Outline have no panel background. Use System Monitor to choose a smaller layout." }
                    QuietButton { text: "Reset current theme"; onClicked: themeManager.resetAppearance() }
                }
                ColumnLayout {
                    visible: settings.page === 1
                    Layout.fillWidth: true
                    spacing: 8
                    Caption { text: "VISUAL STYLE" }
                    C.ComboBox {
                        Layout.fillWidth: true
                        model: ["Refined", "Classic"]
                        currentIndex: themeManager.visualStyle === "classic" ? 1 : 0
                        onActivated: function(index) { themeManager.setVisualStyle(index === 1 ? "classic" : "refined") }
                    }
                    Caption { text: "GREETING NAME" }
                    RowLayout {
                        Layout.fillWidth: true
                        C.TextField {
                            id: greetingNameInput
                            Layout.fillWidth: true
                            placeholderText: themeManager.userName
                            text: themeManager.greetingName
                            maximumLength: 48
                            onEditingFinished: themeManager.setGreetingName(text)
                        }
                        QuietButton {
                            text: "Use login"
                            onClicked: {
                                themeManager.setGreetingName("")
                                greetingNameInput.text = ""
                            }
                        }
                    }
                    Caption { text: "Leave empty to use the current Linux account name." }
                    Rule {}
                    Caption { text: "LAYOUT PROFILE" }
                    C.ComboBox {
                        Layout.fillWidth: true
                        model: ["Detailed", "Standard", "Compact"]
                        currentIndex: ["detailed", "standard", "compact"].indexOf(themeManager.profile)
                        onActivated: function(index) { themeManager.setProfile(["detailed", "standard", "compact"][index]) }
                    }
                    Caption { text: "Choose the information shown on the desktop. Settings are saved independently for each profile." }
                    Rule {}
                    SectionCheck { sectionKey: "branding"; text: "QuietLayer heading" }
                    SectionCheck { sectionKey: "cpu"; text: "CPU usage" }
                    SectionCheck { sectionKey: "ram"; text: "Memory usage" }
                    SectionCheck { sectionKey: "gpu"; text: "GPU usage (Intel: Render/3D)" }
                    SectionCheck { sectionKey: "gpuDetails"; text: "GPU details (frequency, VRAM)"; enabled: themeManager.sections.gpu }
                    SectionCheck { sectionKey: "disk"; text: "Storage" }
                    SectionCheck { sectionKey: "temperature"; text: "Temperatures (CPU / GPU)" }
                    SectionCheck { sectionKey: "battery"; text: "Battery (when available)" }
                    SectionCheck { sectionKey: "workspaces"; text: "Workspaces" }
                    SectionCheck { sectionKey: "greeting"; text: "Greeting" }
                    SectionCheck { sectionKey: "date"; text: "Date" }
                    SectionCheck { sectionKey: "uptime"; text: "Uptime" }
                    SectionCheck { sectionKey: "bars"; text: "Usage bars" }
                    QuietButton { text: "Reset current layout"; onClicked: themeManager.resetSections() }
                    Caption { text: "Visibility affects the interface only in this prototype; collectors are still shared and active." }
                }
                ColumnLayout {
                    visible: settings.page === 3
                    Layout.fillWidth: true
                    spacing: 12
                    Caption { text: "WIDGET STACK" }
                    C.CheckBox {
                        text: "Align desktop widgets in a right-hand stack"
                        checked: stackManager.enabled
                        onToggled: stackManager.setEnabled(checked)
                    }
                    RowLayout {
                        Layout.fillWidth: true
                        Caption { text: "Widget gap"; Layout.preferredWidth: 105 }
                        C.Slider {
                            Layout.fillWidth: true
                            enabled: stackManager.enabled
                            from: 4; to: 24; stepSize: 1
                            value: stackManager.gap
                            onMoved: stackManager.setGap(Math.round(value))
                        }
                        Caption { text: stackManager.gap + " px"; Layout.preferredWidth: 50 }
                    }
                    RowLayout {
                        Layout.fillWidth: true
                        Caption { text: "Screen margin"; Layout.preferredWidth: 105 }
                        C.Slider {
                            Layout.fillWidth: true
                            enabled: stackManager.enabled
                            from: 4; to: 32; stepSize: 1
                            value: stackManager.margin
                            onMoved: stackManager.setMargin(Math.round(value))
                        }
                        Caption { text: stackManager.margin + " px"; Layout.preferredWidth: 50 }
                    }
                    Caption { text: "Stack uses the System Monitor width and the primary screen. Disable it to restore free positions. Use Show Desktop to click the action rail." }
                    Rule {}
                    Caption { text: "DESKTOP MEDIA" }
                    C.CheckBox {
                        text: "Show media widget on desktop"
                        checked: mediaUi.desktopEnabled
                        onToggled: mediaUi.setDesktopEnabled(checked)
                    }
                    C.CheckBox {
                        text: "Use colors from album artwork"
                        checked: mediaUi.adaptiveColors
                        onToggled: mediaUi.setAdaptiveColors(checked)
                    }
                    C.CheckBox {
                        text: "Allow HTTPS artwork downloads from media players"
                        checked: mediaUi.remoteArtwork
                        onToggled: mediaUi.setRemoteArtwork(checked)
                    }
                    RowLayout {
                        Layout.fillWidth: true
                        Caption { text: "Media width"; Layout.preferredWidth: 105 }
                        C.Slider {
                            Layout.fillWidth: true
                            enabled: !stackManager.enabled
                            from: 260; to: 400; stepSize: 1
                            value: stackManager.enabled ? systemWidget.width : mediaUi.width
                            onMoved: mediaUi.setWidth(Math.round(value))
                        }
                        Caption { text: (stackManager.enabled ? systemWidget.width : mediaUi.width) + " px"; Layout.preferredWidth: 50 }
                    }
                    Rule {}
                    Caption { text: "The widget hides when there is no playing or paused track. Use Edit Desktop to position it even without a track." }
                    Caption { text: "Use Show Desktop (your Cinnamon shortcut) to click the playback and quick control buttons. Expanded details remain available via --control." }
                    QuietButton { text: "Open Control Center"; onClicked: { settings.hide(); mediaUi.openCenter() } }
                }
                ColumnLayout {
                    visible: settings.page === 2
                    Layout.fillWidth: true
                    spacing: 10
                    Caption { text: "QuietLayer · v0.1.0-dev · Prototype 007-C" }
                    Caption { text: "Your desktop. Your rules." }
                    Caption { text: "Linux / Cinnamon / X11 · Python · Qt Quick" }
                    Caption { text: "Media and the initial Control Center are included. Other integrations are planned." }
                }
            }
        }
    }
}
