import QtQuick

// Everything adjustable, in plain words. Scrolls when the window is small.
Flickable {
    id: body
    signal lastFindRequested()
    clip: true
    contentWidth: width
    contentHeight: col.implicitHeight + 12
    boundsBehavior: Flickable.StopAtBounds

    function spoken(row) {
        var id = row ? String(row.itemId || row.id || "") : ""
        var status = row ? String(row.status || "") : ""
        // P4: incompatible ≠ missing. Pause copy must not say “not installed”.
        if (status === "incompatible") {
            if (id === "face_pack")
                return {
                    title: "Recognising faces",
                    body: "Face recognition paused until update. Photos will still be indexed for objects, text, and regions."
                }
            if (id === "region_pack")
                return {
                    title: "Finding a similar look",
                    body: "Finding by look is paused until an update. Colour matching still works."
                }
            if (id === "object_pack")
                return {
                    title: "Things in pictures",
                    body: "Naming things in pictures is paused until an update. It never decides who someone is."
                }
            if (id === "ocr")
                return {
                    title: "Words in pictures",
                    body: "Reading words in pictures is paused until an update."
                }
            return {
                title: row && row.name ? String(row.name) : "Something extra",
                body: row && row.detail ? String(row.detail) : "Paused until an update."
            }
        }
        var known = {
            "region_pack": ["Finding a similar look", "The extra that matches a detail you point at is not on this computer yet. Colour matching still works."],
            "object_pack": ["Things in pictures", "Semblon cannot name things in pictures until this extra is added. It never decides who someone is."],
            "vlm_local": ["Describing a picture", "A local description is not ready. Semblon will not download it on its own."],
            "ocr": ["Words in pictures", "Reading words inside pictures is not ready on this computer."],
            "clip": ["A broader sense of the picture", "This optional extra is not added. Semblon will not fetch it by itself."],
            "face_pack": ["Recognising faces", "The files used to notice faces are not on this computer yet. Semblon does not download them. Naming someone stays your decision."],
            "opencv_load": ["Reading pictures", "Semblon could not open its picture reader on this computer."],
            "architecture": ["This computer", "Semblon is not running the build made for this computer, so some work may be slower."],
            "authenticode": ["A signed installer", "This copy is not signed. That does not change the pictures already here."],
            "model_licence": ["Permission to include extras", "Some extras stay ones you add yourself."],
            "preflight": ["Setup check", "The check could not finish. Your pictures were not changed."]
        }
        if (known[id])
            return { title: known[id][0], body: known[id][1] }
        return { title: row && row.name ? String(row.name) : "Something extra", body: row && row.detail ? String(row.detail) : "" }
    }

    component Label: Text {
        width: col.width
        wrapMode: Text.WordWrap
        font.family: Theme.ui
        font.pixelSize: Theme.small
        color: Theme.muted
    }
    component Heading: Text {
        font.family: Theme.display
        font.pixelSize: Theme.lead
        color: Theme.text
        topPadding: 6
    }

    Column {
        id: col
        width: body.width - 12
        spacing: Theme.gap

        Heading { text: "Look" }
        Flow {
            width: parent.width; spacing: Theme.gap
            Tool { label: "Darkroom"; selected: !shell.lightPalette; onActivated: shell.setAtmosphere("mica_dark") }
            Tool { label: "Daylight"; selected: shell.lightPalette; onActivated: shell.setAtmosphere("light") }
        }

        Heading { text: "Your photos" }
        Label { text: shell.archiveSummary }
        Flow {
            width: parent.width; spacing: Theme.gap
            Tool { label: "Add a folder"; onActivated: shell.addFolder() }
            Tool { label: "Check for new photos"; onActivated: shell.rescanFolder() }
            Tool { label: "Check everything is in place"; onActivated: shell.libraryHealth() }
            Tool { label: "Recent activity"; onActivated: shell.showActivity() }
            Tool { objectName: "reopenLastFind"; label: "Open the last find"; onActivated: body.lastFindRequested() }
            Tool { label: "Things you have named"; onActivated: shell.openNamedItems() }
        }
        Label { visible: shell.resultText !== ""; text: shell.resultText; color: Theme.text }

        Heading { text: "Optional understanding" }
        Label { text: "Native is the usual choice. A photograph leaves this computer only when you choose Connected, and only for the open photo." }
        Flow {
            width: parent.width; spacing: Theme.gap
            Tool { objectName: "aiModeNative"; label: "Native"; selected: shell.intelligenceMode === "native"; onActivated: shell.setIntelligenceMode("native") }
            Tool { objectName: "aiModeLocal"; label: "On this computer"; selected: shell.intelligenceMode === "local"; onActivated: shell.setIntelligenceMode("local") }
            Tool { objectName: "aiModeConnected"; label: "Connected"; selected: shell.intelligenceMode === "connected"; onActivated: shell.setIntelligenceMode("connected") }
        }
        Flow {
            width: parent.width; spacing: Theme.gap
            Tool { objectName: "aiPermPhoto"; label: "Look at the open photo"; selected: shell.aiAnalyseSelected; onActivated: shell.setAiPermission("analyse_selected", !shell.aiAnalyseSelected) }
            Tool { objectName: "aiPermText"; label: "Read words in the photo"; selected: shell.aiReadText; onActivated: shell.setAiPermission("read_extracted_text", !shell.aiReadText) }
            Tool { objectName: "aiPermDate"; label: "Read the date and size"; selected: shell.aiReadMetadata; onActivated: shell.setAiPermission("read_media_metadata", !shell.aiReadMetadata) }
            Tool { objectName: "aiPermBrain"; label: "Use what Semblon already knows"; selected: shell.aiAccessBrain; onActivated: shell.setAiPermission("access_brain_knowledge", !shell.aiAccessBrain) }
        }
        Label { text: "A connected key stays on this computer. It is not kept in the library." }
        Rectangle {
            width: parent.width; height: 36; radius: 3
            color: Theme.surface
            border.width: 1
            border.color: Theme.line
            TextInput {
                id: aiSlot
                objectName: "aiKeySlot"
                anchors.fill: parent
                anchors.margins: 8
                text: shell.aiKeySlot
                clip: true
                font.family: Theme.ui
                font.pixelSize: Theme.small
                color: Theme.text
                selectByMouse: true
            }
        }
        Rectangle {
            width: parent.width; height: 36; radius: 3
            color: Theme.surface
            border.width: 1
            border.color: Theme.line
            TextInput {
                id: aiSecret
                objectName: "aiKeyValue"
                anchors.fill: parent
                anchors.margins: 8
                echoMode: TextInput.Password
                clip: true
                font.family: Theme.ui
                font.pixelSize: Theme.small
                color: Theme.text
                selectByMouse: true
            }
        }
        Tool {
            objectName: "aiSaveKey"
            label: "Save the key"
            onActivated: {
                shell.saveAiCredential(aiSlot.text, aiSecret.text)
                aiSecret.text = ""
            }
        }

        Heading { text: "How much detail to show" }
        Flow {
            width: parent.width; spacing: Theme.gap
            Tool { objectName: "primaryModeButton"; label: "Everyday"; selected: shell.mode === "primary"; onActivated: shell.setMode("primary") }
            Tool { objectName: "advancedModeButton"; label: "More detail"; selected: shell.mode === "advanced"; onActivated: shell.setMode("advanced") }
        }
        Label { objectName: "diagnosticsPanel"; visible: shell.mode === "advanced"; text: shell.diagnosticsText; color: Theme.faint; font.family: "Consolas" }

        Heading { text: "How hard to look" }
        Label { text: "Search quality is " + shell.searchQualityLabel + "." }
        Flow {
            width: parent.width; spacing: Theme.gap
            Tool { objectName: "qualityFast"; label: "Quick"; selected: shell.searchQuality === "fast"; onActivated: shell.setSearchQuality("fast") }
            Tool { label: "Balanced"; selected: shell.searchQuality === "balanced"; onActivated: shell.setSearchQuality("balanced") }
            Tool { objectName: "qualityMax"; label: "Thorough"; selected: shell.searchQuality === "max"; onActivated: shell.setSearchQuality("max") }
        }
        Flow {
            width: parent.width; spacing: Theme.gap
            Tool { label: "Use the graphics chip"; onActivated: shell.setGpuPreference("auto") }
            Tool { label: "Do not use it"; onActivated: shell.setGpuPreference("off") }
        }

        Heading { text: "Extras" }
        Repeater {
            objectName: "preflightRepeater"
            model: shell.preflightRows
            delegate: Column {
                width: col.width
                spacing: 4
                readonly property var words: body.spoken(modelData)
                Text { width: parent.width; wrapMode: Text.WordWrap; text: words.title; font.family: Theme.ui; font.pixelSize: Theme.body; font.weight: Font.Medium; color: Theme.text }
                Label { text: words.body }
                Tool { objectName: "preflightInstall"; label: "Add"; visible: modelData.installable === true; onActivated: shell.installPreflight(modelData.itemId) }
            }
        }
        Flow {
            width: parent.width; spacing: Theme.gap
            Tool { label: "Add face files you downloaded"; onActivated: shell.chooseKnowledgePack() }
            Tool { label: "Add an extra you downloaded"; onActivated: shell.chooseModelInstall() }
        }

        Heading { text: "Starting over" }
        Label { text: "Your photo files are never touched by either button." }
        Flow {
            width: parent.width; spacing: Theme.gap
            Tool { label: "Reset settings"; onActivated: shell.resetDefaults() }
            Tool { label: "Forget what Semblon learned"; onActivated: shell.clearLibrary() }
        }
    }
}
