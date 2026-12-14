import QtQuick

// One picture, large. Drag a loupe over any detail to find it again elsewhere.
Item {
    id: viewer
    objectName: "viewer"
    property bool active: shell.focusId !== ""
    Rectangle {
        objectName: "aiReadingCard"
        z: 30
        visible: viewer.active && aiReadingText.text !== ""
        x: Theme.pad
        y: 116
        width: 320
        height: aiReadingText.implicitHeight + 20
        radius: 6
        color: Theme.raised
        border.width: 1
        border.color: Theme.line
        Text {
            id: aiReadingText
            objectName: "aiReading"
            x: 12
            y: 10
            width: parent.width - 24
            text: shell.aiPanelText
            wrapMode: Text.WordWrap
            font.family: Theme.ui
            font.pixelSize: Theme.body
            lineHeight: 1.25
            color: Theme.text
        }
    }
    property bool loupeOn: false
    property bool dotsOn: true
    property real lx: 0
    property real ly: 0
    property real lw: 0
    property real lh: 0
    property bool drawing: false
    // A result preview is presentation-only: it never changes the bridge focus or search state.
    property string previewId: ""
    property real zoom: 1
    property real panX: 0
    property real panY: 0
    signal closed()

    visible: opacity > 0.01
    opacity: active ? 1 : 0
    Behavior on opacity { NumberAnimation { duration: Theme.medium; easing.type: Theme.easing } }
    focus: active
    Accessible.role: Accessible.Pane
    Accessible.name: viewer.previewId !== "" ? "Previewing a similar result" : "Photo " + shell.focusName

    function resetZoom() { zoom = 1; panX = 0; panY = 0 }
    function returnFromPreview() { previewId = ""; viewer.forceActiveFocus() }
    function openPreviewAsFocus() {
        if (previewId === "") return
        var target = previewId
        previewId = ""
        shell.openDiscoveryHit(target)
        // Sticky match box is rectangular with refine handles (not the loupe circle).
        loupeOn = false
        syncSelectionFromShell()
    }
    // Zoom toward a point in the stage so the detail under the cursor stays put.
    function zoomAt(px, py, factor) {
        var z = Math.max(1, Math.min(8, zoom * factor))
        var k = z / zoom
        var cx = stage.width / 2, cy = stage.height / 2
        panX = (px - cx) - ((px - cx) - panX) * k
        panY = (py - cy) - ((py - cy) - panY) * k
        zoom = z
        if (zoom === 1) { panX = 0; panY = 0 }
    }
    property string shownId: shell.focusId
    // Normalized match box for the previewed strip hit (presentation-only).
    property real previewMatchX: 0
    property real previewMatchY: 0
    property real previewMatchW: 0
    property real previewMatchH: 0
    // Re-run zoom once the new focus photo has painted dimensions.
    property bool pendingMatchZoom: false
    // Contextual Synthesis Drawer — open with sticky selection / active search.
    property bool drawerForcedClosed: false
    property bool textSelectOn: false
    readonly property bool drawerWanted: active && !drawerForcedClosed
        && (shell.selectionOnFocus || shell.similarState === "ready"
            || shell.similarState === "loading" || shell.similarState === "empty")
    readonly property bool drawerOpen: drawerWanted
    onShownIdChanged: { resetZoom(); spots.clearTap(); spots.shimmer(); drawerForcedClosed = false }
    onPreviewIdChanged: {
        resetZoom()
        spots.clearTap()
        refreshPreviewMatch()
    }
    function reset() { lx = 0; ly = 0; lw = 0; lh = 0; loupeOn = false; spots.clearTap(); shell.clearDrawnQuery() }
    function refreshPreviewMatch() {
        previewMatchX = 0; previewMatchY = 0; previewMatchW = 0; previewMatchH = 0
        if (!shell || viewer.previewId === "")
            return
        var n = shell.matchNormFor(viewer.previewId)
        if (!n || n.length < 4)
            return
        previewMatchX = n[0]; previewMatchY = n[1]; previewMatchW = n[2]; previewMatchH = n[3]
    }
    function syncSelectionFromShell() {
        // Normalized shell region is authoritative. Clear pixel coords when the
        // sticky query is not on this focus (e.g. back to a whole-photo search).
        if (!shell || !shell.selectionOnFocus) {
            lx = 0; ly = 0; lw = 0; lh = 0
            return
        }
        if (photo.paintedWidth <= 0)
            return
        lx = shell.selectionX * photo.paintedWidth
        ly = shell.selectionY * photo.paintedHeight
        lw = shell.selectionW * photo.paintedWidth
        lh = shell.selectionH * photo.paintedHeight
    }
    function zoomToMatchIfNeeded() {
        if (!shell || photo.paintedWidth <= 0) {
            pendingMatchZoom = true
            return
        }
        var nx = shell.matchX, ny = shell.matchY, nw = shell.matchW, nh = shell.matchH
        if (nw <= 0 || nh <= 0) {
            pendingMatchZoom = false
            return
        }
        pendingMatchZoom = false
        var z = Math.min(8, Math.max(1.8, 0.85 / Math.max(nw, nh)))
        var cx = ((photo.width - photo.paintedWidth) / 2) + (nx + nw / 2) * photo.paintedWidth
        var cy = ((photo.height - photo.paintedHeight) / 2) + (ny + nh / 2) * photo.paintedHeight
        viewer.zoomAt(cx, cy, z / Math.max(viewer.zoom, 0.001))
    }
    Connections {
        target: shell
        enabled: viewer.active
        ignoreUnknownSignals: true
        function onSelectionChanged() { viewer.syncSelectionFromShell() }
        // Zoom once when a hit is opened as Focus — not on every similar strip refresh.
        function onFocusMatchZoomRequested() { viewer.zoomToMatchIfNeeded() }
    }
    function search() {
        if (lw < 8 || lh < 8 || photo.paintedWidth <= 0)
            return
        shell.setRegion(lx / photo.paintedWidth, ly / photo.paintedHeight,
                        lw / photo.paintedWidth, lh / photo.paintedHeight)
        shell.findSimilar()
    }
    onActiveChanged: {
        if (!active) {
            drawerForcedClosed = false
            reset()
        }
    }

    Rectangle { anchors.fill: parent; color: Theme.bg; opacity: 0.97 }

    Keys.onEscapePressed: {
        if (previewId !== "") returnFromPreview()
        else if (moreMenu.shown) moreMenu.shown = false
        else if (viewer.drawerOpen) drawerForcedClosed = true
        else { shell.escape(); viewer.closed() }
    }
    // While the loupe is on, arrows steer the circle instead of changing photo.
    Keys.onLeftPressed: function (e) { if (!(loupeOn && keyRegion(e))) shell.focusPrev() }
    Keys.onRightPressed: function (e) { if (!(loupeOn && keyRegion(e))) shell.focusNext() }
    Keys.onUpPressed: function (e) { if (loupeOn) keyRegion(e); else e.accepted = false }
    Keys.onDownPressed: function (e) { if (loupeOn) keyRegion(e); else e.accepted = false }
    Keys.onReturnPressed: function (e) { if (loupeOn) keyRegion(e); else e.accepted = false }
    Keys.onEnterPressed: function (e) { if (loupeOn) keyRegion(e); else e.accepted = false }
    Keys.onPressed: function (e) {
        if (e.key === Qt.Key_Period && (e.modifiers & Qt.ControlModifier)) { moreMenu.shown = !moreMenu.shown; e.accepted = true }
        else if (e.key === Qt.Key_L) { loupeOn = !loupeOn; e.accepted = true }
        else if (e.key === Qt.Key_T) {
            textSelectOn = !textSelectOn
            if (textSelectOn) shell.ensureTextOverlay()
            e.accepted = true
        }
        else if (e.key === Qt.Key_D && !(e.modifiers & Qt.ControlModifier)) { dotsOn = !dotsOn; e.accepted = true }
    }
    // Keyboard-only loupe: arrows move the circle, Shift+arrows resize it, Enter searches.
    function keyRegion(e) {
        var w = photo.paintedWidth, h = photo.paintedHeight
        if (w <= 0) return false
        var step = Math.max(4, Math.min(w, h) * 0.04)
        var dx = 0, dy = 0
        if (e.key === Qt.Key_Left) dx = -step
        else if (e.key === Qt.Key_Right) dx = step
        else if (e.key === Qt.Key_Up) dy = -step
        else if (e.key === Qt.Key_Down) dy = step
        else if (e.key === Qt.Key_Return || e.key === Qt.Key_Enter) { search(); return true }
        else return false
        if (lw < 8 || lh < 8) {
            var s = Math.min(w, h) * 0.25
            lw = s; lh = s; lx = (w - s) / 2; ly = (h - s) / 2
        }
        if (e.modifiers & Qt.ShiftModifier) {
            lw = Math.max(8, Math.min(w - lx, lw + dx)); lh = Math.max(8, Math.min(h - ly, lh + dy))
        } else {
            lx = Math.max(0, Math.min(w - lw, lx + dx)); ly = Math.max(0, Math.min(h - lh, ly + dy))
        }
        return true
    }

    Item {
        id: stage
        anchors.left: parent.left
        anchors.top: parent.top
        anchors.bottom: parent.bottom
        anchors.margins: Theme.pad
        anchors.bottomMargin: viewer.drawerOpen ? Theme.pad : 150
        anchors.topMargin: 104
        // Contextual split: media shifts left when the Synthesis Drawer docks.
        width: viewer.drawerOpen
               ? Math.max(280, parent.width * 0.55 - Theme.pad)
               : parent.width - Theme.pad * 2
        Behavior on width { NumberAnimation { duration: Theme.medium; easing.type: Theme.easing } }

        Item {
            id: zoomLayer
            objectName: "photoView"
            width: stage.width
            height: stage.height
            x: viewer.panX
            y: viewer.panY
            scale: (viewer.active ? 1 : 0.94) * viewer.zoom
            transformOrigin: Item.Center
            Behavior on scale { enabled: viewer.zoom === 1; NumberAnimation { duration: Theme.medium; easing.type: Theme.easing } }
        Image {
            id: photo
            anchors.fill: parent
            fillMode: Image.PreserveAspectFit
            asynchronous: true
            cache: false
            source: (viewer.previewId !== "" ? "image://archive/f/" + viewer.previewId : (shell.focusId === "" ? "" : "image://archive/f/" + shell.focusId))
            sourceSize.width: Math.max(1, Math.round(stage.width * Screen.devicePixelRatio))
            sourceSize.height: Math.max(1, Math.round(stage.height * Screen.devicePixelRatio))
            Accessible.ignored: true
            // Sticky crop is stored normalized on the bridge; recompute pixels when
            // the new focus photo finishes loading (async) or changes aspect.
            onPaintedWidthChanged: viewer.syncSelectionFromShell()
            onPaintedHeightChanged: viewer.syncSelectionFromShell()
            onStatusChanged: {
                if (status !== Image.Ready)
                    return
                viewer.syncSelectionFromShell()
                if (viewer.pendingMatchZoom)
                    viewer.zoomToMatchIfNeeded()
            }

            Item {
                id: canvas
                x: (photo.width - photo.paintedWidth) / 2
                y: (photo.height - photo.paintedHeight) / 2
                width: photo.paintedWidth
                height: photo.paintedHeight

                Repeater {
                    model: shell.focusObservationBoxes
                    delegate: Rectangle {
                        required property var modelData
                        x: modelData.nx * canvas.width
                        y: modelData.ny * canvas.height
                        width: Math.max(2, modelData.nw * canvas.width)
                        height: Math.max(2, modelData.nh * canvas.height)
                        color: "transparent"
                        border.width: shell.selectedObservationId === modelData.id ? 3 : 1
                        border.color: shell.selectedObservationId === modelData.id ? Theme.amber : Theme.muted
                        visible: viewer.previewId === "" && !viewer.loupeOn && shell.selectedObservationId === modelData.id
                        Accessible.role: Accessible.Button
                        Accessible.name: "Pick " + (modelData.tag || "this area")
                        MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: shell.selectObservation(modelData.id) }
                    }
                }
                // Select Text mode: show OCR word/line overlays for tap-to-select.
                Repeater {
                    model: viewer.textSelectOn ? shell.focusTextBoxes : []
                    delegate: Rectangle {
                        required property var modelData
                        objectName: "textOverlay"
                        x: modelData.nx * canvas.width
                        y: modelData.ny * canvas.height
                        width: Math.max(2, modelData.nw * canvas.width)
                        height: Math.max(2, modelData.nh * canvas.height)
                        color: shell.selectedObservationId === modelData.id
                               ? Theme.amberSoft
                               : Qt.rgba(Theme.amber.r, Theme.amber.g, Theme.amber.b, 0.2)
                        border.width: shell.selectedObservationId === modelData.id ? 2 : 1
                        border.color: Theme.amber
                        visible: viewer.previewId === "" && !viewer.loupeOn
                        Accessible.role: Accessible.Button
                        Accessible.name: "Select text " + (modelData.tag || "")
                        MouseArea {
                            anchors.fill: parent
                            cursorShape: Qt.IBeamCursor
                            onClicked: shell.selectTextBox(modelData.id)
                        }
                    }
                }
                // Outside dim (scrim) while a sticky rectangular crop is active.
                Item {
                    id: cropScrim
                    objectName: "cropScrim"
                    anchors.fill: parent
                    visible: viewer.previewId === "" && shell && shell.selectionOnFocus
                             && !viewer.loupeOn && viewer.lw > 0
                    readonly property color dim: Qt.rgba(0, 0, 0, 0.55)
                    Rectangle { x: 0; y: 0; width: parent.width; height: Math.max(0, viewer.ly); color: cropScrim.dim }
                    Rectangle {
                        x: 0; y: viewer.ly + viewer.lh
                        width: parent.width; height: Math.max(0, parent.height - y); color: cropScrim.dim
                    }
                    Rectangle {
                        x: 0; y: viewer.ly; width: Math.max(0, viewer.lx); height: viewer.lh; color: cropScrim.dim
                    }
                    Rectangle {
                        x: viewer.lx + viewer.lw; y: viewer.ly
                        width: Math.max(0, parent.width - x); height: viewer.lh; color: cropScrim.dim
                    }
                }
                Rectangle {
                    id: selectionBox
                    objectName: "selectionBox"
                    // Integer Repeater model + edge lookup — avoids JS string-array models
                    // (fragile with required modelData on some Windows Qt builds; same class as #206).
                    readonly property var edges: ["tl", "t", "tr", "l", "r", "bl", "b", "br"]
                    readonly property bool sticky: shell && shell.selectionOnFocus && !viewer.loupeOn
                    visible: viewer.previewId === "" && viewer.lw > 0
                    x: viewer.lx; y: viewer.ly; width: viewer.lw; height: viewer.lh
                    // Loupe drag stays circular; sticky query is a rounded L-bracket box.
                    radius: viewer.loupeOn ? Math.min(width, height) / 2 : (sticky ? 8 : Math.min(width, height) / 2)
                    color: "transparent"
                    border.width: sticky ? 2 : 3
                    border.color: Theme.amber
                    Rectangle { anchors.fill: parent; radius: parent.radius; color: Theme.amber; opacity: selectionBox.sticky ? 0.06 : 0.12 }
                    // Google-Lens style L-brackets at the four corners (sticky only).
                    Repeater {
                        model: selectionBox.sticky ? 4 : 0
                        delegate: Item {
                            required property int index
                            readonly property bool leftSide: index === 0 || index === 2
                            readonly property bool topSide: index === 0 || index === 1
                            width: 18; height: 18
                            x: leftSide ? -1 : selectionBox.width - width + 1
                            y: topSide ? -1 : selectionBox.height - height + 1
                            Rectangle {
                                width: parent.width; height: 3; color: Theme.amber
                                y: parent.topSide ? 0 : parent.height - height
                            }
                            Rectangle {
                                width: 3; height: parent.height; color: Theme.amber
                                x: parent.leftSide ? 0 : parent.width - width
                            }
                        }
                    }
                    // Post-query refine: drag an edge or corner, then re-search on release (tier 1).
                    Repeater {
                        model: (shell && shell.selectionOnFocus && !viewer.loupeOn && viewer.previewId === "")
                               ? selectionBox.edges.length : 0
                        delegate: Rectangle {
                            required property int index
                            readonly property string edge: selectionBox.edges[index]
                            readonly property bool corner: edge.length === 2
                            objectName: "selectionHandle_" + edge
                            width: corner ? 12 : (edge === "t" || edge === "b" ? Math.max(18, selectionBox.width - 24) : 10)
                            height: corner ? 12 : (edge === "l" || edge === "r" ? Math.max(18, selectionBox.height - 24) : 10)
                            radius: corner ? 2 : 3
                            color: Theme.amber
                            border.width: 1
                            border.color: Theme.bg
                            opacity: selectionBox.sticky ? 0.92 : 1
                            x: edge.indexOf("l") >= 0 ? -width / 2
                               : edge.indexOf("r") >= 0 ? selectionBox.width - width / 2
                               : (selectionBox.width - width) / 2
                            y: edge.indexOf("t") >= 0 ? -height / 2
                               : edge.indexOf("b") >= 0 ? selectionBox.height - height / 2
                               : (selectionBox.height - height) / 2
                            z: 5
                            Accessible.role: Accessible.Button
                            Accessible.name: "Resize selection " + edge
                            MouseArea {
                                anchors.fill: parent
                                anchors.margins: -4
                                cursorShape: Qt.SizeAllCursor
                                property real ox: 0
                                property real oy: 0
                                property real bx: 0
                                property real by: 0
                                property real bw: 0
                                property real bh: 0
                                onPressed: function (m) {
                                    ox = m.x; oy = m.y
                                    bx = viewer.lx; by = viewer.ly; bw = viewer.lw; bh = viewer.lh
                                }
                                onPositionChanged: function (m) {
                                    if (!shell) return
                                    var dx = m.x - ox, dy = m.y - oy
                                    var parts = String(shell.adjustSelectionBox(
                                        bx, by, bw, bh, edge, dx, dy,
                                        0, 0, canvas.width, canvas.height
                                    )).split(",")
                                    if (parts.length < 4) return
                                    viewer.lx = parseFloat(parts[0]); viewer.ly = parseFloat(parts[1])
                                    viewer.lw = parseFloat(parts[2]); viewer.lh = parseFloat(parts[3])
                                }
                                onReleased: {
                                    if (!shell) return
                                    // Tier 1: mouseup → fast appearance / region search.
                                    shell.commitSelectionPixels(
                                        viewer.lx, viewer.ly, viewer.lw, viewer.lh,
                                        canvas.width, canvas.height
                                    )
                                }
                            }
                        }
                    }
                }
                // Match box when the focused photo is a hit (not the query selection).
                Rectangle {
                    id: matchBox
                    objectName: "focusMatchBox"
                    visible: viewer.previewId === "" && canvas.width > 0 && shell
                             && shell.matchW > 0 && shell.matchH > 0 && !shell.selectionOnFocus
                    x: shell ? shell.matchX * canvas.width : 0
                    y: shell ? shell.matchY * canvas.height : 0
                    width: shell ? Math.max(2, shell.matchW * canvas.width) : 0
                    height: shell ? Math.max(2, shell.matchH * canvas.height) : 0
                    color: "transparent"
                    border.width: 3
                    border.color: Theme.amber
                    Rectangle { anchors.fill: parent; color: Theme.amber; opacity: 0.10 }
                }
                // Match box while previewing a strip hit (Focus id unchanged).
                Rectangle {
                    id: previewMatchBox
                    objectName: "previewMatchBox"
                    visible: viewer.previewId !== "" && canvas.width > 0 && viewer.previewMatchW > 0 && viewer.previewMatchH > 0
                    x: viewer.previewMatchX * canvas.width
                    y: viewer.previewMatchY * canvas.height
                    width: Math.max(2, viewer.previewMatchW * canvas.width)
                    height: Math.max(2, viewer.previewMatchH * canvas.height)
                    color: "transparent"
                    border.width: 3
                    border.color: Theme.amber
                    Rectangle { anchors.fill: parent; color: Theme.amber; opacity: 0.10 }
                }
                Hotspots {
                    id: spots
                    picture: canvas
                    allowed: viewer.previewId === "" && viewer.dotsOn && !viewer.loupeOn
                    onPickedDot: function (dot) {
                        clearTap()
                        if (dot.joined) {
                            shell.setRegion(dot.nx, dot.ny, dot.nw, dot.nh)
                            showTap(dot.nx + "," + dot.ny + "," + dot.nw + "," + dot.nh)
                            shell.findSimilar()
                        } else {
                            shell.selectObservation(dot.id)
                        }
                    }
                    onPickedSpot: function (nx, ny) { showTap(shell.pointAt(nx, ny)) }
                }
                TapHandler {
                    objectName: "spotTap"
                    enabled: viewer.previewId === "" && !viewer.loupeOn
                    onTapped: function (ep) { if (tapCount > 1) spots.cancelPending(); else spots.tapped(ep.position.x, ep.position.y) }
                }
                MouseArea {
                    anchors.fill: parent
                    enabled: viewer.previewId === "" && viewer.loupeOn
                    cursorShape: viewer.loupeOn ? Qt.CrossCursor : Qt.ArrowCursor
                    property real sx: 0
                    property real sy: 0
                    onPressed: function (m) { sx = m.x; sy = m.y; viewer.lx = m.x; viewer.ly = m.y; viewer.lw = 0; viewer.lh = 0 }
                    onPositionChanged: function (m) {
                        var x = Math.max(0, Math.min(width, m.x)), y = Math.max(0, Math.min(height, m.y))
                        viewer.lx = Math.min(sx, x); viewer.ly = Math.min(sy, y)
                        viewer.lw = Math.abs(x - sx); viewer.lh = Math.abs(y - sy)
                    }
                    onReleased: viewer.search()
                }
            }
        }
        }
        DragHandler {
            enabled: viewer.zoom > 1 && !viewer.loupeOn
            target: null
            property real bx: 0
            property real by: 0
            onActiveChanged: if (active) { bx = viewer.panX; by = viewer.panY }
            onActiveTranslationChanged: if (active) { viewer.panX = bx + activeTranslation.x; viewer.panY = by + activeTranslation.y }
        }
        WheelHandler {
            onWheel: function (e) { viewer.zoomAt(point.position.x, point.position.y, Math.exp(e.angleDelta.y / 400)) }
        }
        PinchHandler {
            target: null
            property real start: 1
            onActiveChanged: if (active) start = viewer.zoom
            onActiveScaleChanged: if (active) viewer.zoomAt(centroid.position.x, centroid.position.y, start * activeScale / viewer.zoom)
        }
        TapHandler {
            enabled: viewer.previewId === "" && !viewer.loupeOn
            onDoubleTapped: { spots.cancelPending(); if (viewer.zoom > 1) viewer.resetZoom(); else viewer.zoomAt(point.position.x, point.position.y, 2.5) }
        }
        Text {
            anchors.centerIn: parent
            visible: photo.status === Image.Loading
            text: "Developing…"
            font.family: Theme.display
            font.pixelSize: Theme.title
            color: Theme.muted
        }
    }

    Rectangle {
        objectName: "dotHint"
        visible: viewer.dotsOn && !viewer.loupeOn && shell.hotspots.length > 0 && shell.similarState !== "ready" && !shell.searchBusy
        anchors.horizontalCenter: parent.horizontalCenter
        y: Theme.pad + 4
        width: hintText.implicitWidth + Theme.pad * 1.4
        height: 32
        radius: 16
        color: Theme.surface
        border.width: 1
        border.color: Theme.line
        Text {
            id: hintText
            anchors.centerIn: parent
            text: "Tap a dot to find more like it. Tap anywhere to look there."
            font.family: Theme.ui
            font.pixelSize: Theme.small
            color: Theme.muted
        }
        Accessible.role: Accessible.StaticText
        Accessible.name: hintText.text
    }
    // Four things stay in view. Everything else lives behind "More…" and Ctrl+K.
    Row {
        id: topBar
        x: Theme.pad
        y: Theme.pad
        spacing: Theme.gap
        Tool { label: "Back to photos"; visible: viewer.previewId === ""; onActivated: { shell.escape(); viewer.closed() } }
        Tool { objectName: "returnToRelated"; label: "Back to related"; visible: viewer.previewId === "" && shell.relatedReturn; primary: true; onActivated: shell.returnToRelated() }
        Tool { objectName: "returnFromPreview"; label: "Return to original"; visible: viewer.previewId !== ""; onActivated: viewer.returnFromPreview() }
        Tool { objectName: "previewThisPhoto"; label: "Open this photo"; visible: viewer.previewId !== ""; primary: true; onActivated: viewer.openPreviewAsFocus() }
        Tool { label: "Previous"; visible: viewer.previewId === ""; onActivated: shell.focusPrev() }
        Tool { label: "Next"; visible: viewer.previewId === ""; onActivated: shell.focusNext() }
        Tool {
            objectName: "findDetail"
                visible: viewer.previewId === ""
            label: viewer.loupeOn ? "Loupe on: drag, or use arrow keys and Enter" : "Find this part again"
            hint: "Draw around anything in the photo to find it in other photos"
            primary: true
            onActivated: { viewer.loupeOn = !viewer.loupeOn; if (!viewer.loupeOn) viewer.reset() }
        }
        Tool {
            objectName: "moreButton"
            label: "More…"
            hint: "More things to do with this photo"
            selected: moreMenu.shown
            onActivated: moreMenu.shown = !moreMenu.shown
        }
    }
    Tool {
        objectName: "installSuggestedModel"
        x: Theme.pad
        y: Theme.pad + 48
        label: "Get finding-by-look ready"
        visible: shell.installSuggestionVisible && !shell.searchBusy
        onActivated: shell.installSuggestedModel()
    }
    Row {
        id: lowInfoRow
        objectName: "lowInfoRecovery"
        x: Theme.pad
        y: Theme.pad + 48
        spacing: Theme.gap
        visible: !!(shell && shell.lowInfoRecovery) && !(shell && shell.searchBusy) && viewer.previewId === ""
        Tool {
            objectName: "expandSelection"
            label: "Expand selection"
            hint: "Grow the box and try again"
            primary: true
            onActivated: if (shell) shell.expandSelection()
        }
        Tool {
            objectName: "lowInfoWhole"
            label: "Search the whole photo"
            onActivated: if (shell) shell.searchWholeFocus()
        }
        Tool {
            objectName: "lowInfoRedraw"
            label: "Draw again"
            onActivated: { viewer.reset(); viewer.loupeOn = true }
        }
    }
    Row {
        id: pinBar
        objectName: "pinBar"
        x: Theme.pad
        y: Theme.pad + (lowInfoRow.visible ? 96 : 48)
        spacing: Theme.gap
        visible: !!(shell && shell.pinnedDotCount > 0) && viewer.previewId === "" && !(shell && shell.searchBusy)
        Tool {
            objectName: "searchPinnedDots"
            label: !(shell && shell.pinnedDotCount >= 2)
                   ? ("Combined find needs one more (" + (shell ? shell.pinnedDotCount : 0) + " pinned)")
                   : ("Find every pinned clue (" + shell.pinnedDotCount + ")")
            primary: !!(shell && shell.pinnedDotCount >= 2)
            onActivated: if (shell) shell.searchPinnedDots()
        }
        Tool {
            objectName: "clearPinnedDots"
            label: "Clear pins"
            onActivated: if (shell) shell.clearPinnedDots()
        }
    }
    Tool {
        objectName: "escalateWhole"
        anchors.right: parent.right
        anchors.rightMargin: Theme.pad
        y: Theme.pad + 48
        label: "Search this whole photo"
        hint: "Escalate from this match"
        visible: !!(shell && shell.canEscalateWhole) && !(shell && shell.searchBusy) && viewer.previewId === ""
        primary: true
        onActivated: if (shell) shell.searchWholeFocus()
    }
    Rectangle {
        id: moreMenu
        objectName: "moreMenu"
        property bool shown: false
        visible: shown
        x: Theme.pad
        y: Theme.pad + 48
        z: 30
        width: 340
        height: menuCol.implicitHeight + 16
        radius: Theme.radius
        color: Theme.surface
        border.width: 1
        border.color: Theme.line
        Accessible.role: Accessible.PopupMenu
        Accessible.name: "More things to do with this photo"
        Keys.onEscapePressed: { shown = false; viewer.forceActiveFocus() }
        function pick(fn) { shown = false; viewer.forceActiveFocus(); fn() }
        Column {
            id: menuCol
            x: 8; y: 8
            width: parent.width - 16
            spacing: 4
            Tool {
                objectName: "selectTextMode"
                width: menuCol.width
                label: viewer.textSelectOn ? "Hide text selection" : "Select text in photo"
                hint: "Shortcut T · OCR overlay"
                visible: viewer.previewId === ""
                onActivated: moreMenu.pick(function () {
                    viewer.textSelectOn = !viewer.textSelectOn
                    if (viewer.textSelectOn)
                        shell.ensureTextOverlay()
                })
            }
            Tool { objectName: "relatedAction"; width: menuCol.width; label: "Related to this photo"; hint: "Objects and people in other photos"; visible: viewer.previewId === ""; onActivated: moreMenu.pick(function () { shell.openRelated() }) }
            Tool { objectName: "backDiscovery"; width: menuCol.width; label: "Back to the previous find"; visible: shell.canBackDiscovery; onActivated: moreMenu.pick(function () { viewer.previewId = ""; shell.backToDiscovery() }) }
            Tool { objectName: "keepDiscovery"; width: menuCol.width; label: "Keep this find"; visible: shell.similarState === "ready" && shell.selectionOnFocus; onActivated: moreMenu.pick(function () { shell.keepDiscovery() }) }
            Tool { objectName: "seeThisDay"; width: menuCol.width; label: "See this day"; visible: viewer.previewId === ""; onActivated: moreMenu.pick(function () { shell.showDayAroundFocus(); if (shell.scopeKind === "day") { shell.escape(); viewer.closed() } }) }
            Tool { objectName: "wholePhoto"; width: menuCol.width; label: "Find photos like this one"; hint: "Shortcut W"; onActivated: moreMenu.pick(shell.findSimilarWhole) }
            Tool { objectName: "similarAction"; width: menuCol.width; label: "Find the picked area elsewhere"; hint: "Shortcut S"; visible: shell.selectionOnFocus; onActivated: moreMenu.pick(shell.findSimilar) }
            Tool { objectName: "sameFaceDoor"; width: menuCol.width; label: "Find faces like these"; hint: "Shortcut F"; onActivated: moreMenu.pick(shell.findSimilarFaces) }
            Tool { objectName: "duplicatesDoor"; width: menuCol.width; label: "Find copies of this photo"; hint: "Ctrl+D"; onActivated: moreMenu.pick(shell.scanDuplicates) }
            Tool { objectName: "nameThisArea"; width: menuCol.width; label: "Describe this area"; visible: shell.selectionOnFocus && !shell.identifyBusy; onActivated: moreMenu.pick(shell.nameSelection) }
            Tool { objectName: "askPhoto"; width: menuCol.width; label: "Ask about this photo"; onActivated: moreMenu.pick(shell.askPhoto) }
            Tool {
                objectName: "interpretWithAi"
                width: menuCol.width
                label: "Interpret with AI"
                hint: shell.intelligenceMode === "native" ? "Native is on. Change it in Settings." : "Unconfirmed until you accept it"
                visible: viewer.previewId === ""
                onActivated: moreMenu.pick(shell.interpretWithAi)
            }
            Tool { width: menuCol.width; label: "Who is this?"; visible: shell.selectedObservationId !== ""; onActivated: moreMenu.pick(function () { shell.reviewFaceGroup(shell.selectedObservationId) }) }
            Tool { objectName: "screenQueryAction"; width: menuCol.width; label: "Pick on screen"; hint: "Ctrl+Shift+S"; visible: shell.screenQueryAvailable && !shell.screenQueryInProgress; onActivated: moreMenu.pick(shell.startScreenQuery) }
            Tool { objectName: "screenQueryModeAction"; width: menuCol.width; label: shell.screenQueryModeLabel; visible: shell.screenQueryAvailable; onActivated: moreMenu.pick(shell.toggleScreenQueryMode) }
            Tool { objectName: "moreMatches"; width: menuCol.width; label: "Show more matches"; visible: shell.similarState === "ready"; onActivated: moreMenu.pick(function () { shell.setSearchQuality("max") }) }
            Tool { objectName: "closerMatches"; width: menuCol.width; label: "Show fewer, closer matches"; visible: shell.similarState === "ready"; onActivated: moreMenu.pick(function () { shell.setSearchQuality("fast") }) }
            Row {
                id: refine
                spacing: Theme.gap
                visible: shell.selectionOnFocus
                Text { text: "Match on"; anchors.verticalCenter: parent.verticalCenter; font.family: Theme.ui; font.pixelSize: Theme.small; color: Theme.muted }
                Tool { objectName: "refineSameLook"; label: "Same look"; primary: shell.refineMode !== "kind"; onActivated: shell.setRefineMode("same") }
                Tool { objectName: "refineSameKind"; label: "Same kind"; primary: shell.refineMode === "kind"; onActivated: shell.setRefineMode("kind") }
            }
            Rectangle {
                width: menuCol.width; height: 34; radius: 3
                visible: shell.selectionOnFocus
                color: "transparent"
                border.width: refineWord.activeFocus ? 2 : 1
                border.color: refineWord.activeFocus ? Theme.amber : Theme.line
                TextInput {
                    id: refineWord
                    objectName: "refineWord"
                    anchors.fill: parent
                    anchors.margins: 8
                    verticalAlignment: TextInput.AlignVCenter
                    text: shell.refineModifier
                    font.family: Theme.ui
                    font.pixelSize: Theme.small
                    color: Theme.text
                    selectByMouse: true
                    clip: true
                    Accessible.name: "Add a word to narrow the search"
                    onAccepted: shell.setRefineModifier(text)
                    Text { visible: !parent.text && !parent.activeFocus; text: "Add a word, such as red"; font: parent.font; color: Theme.faint }
                }
            }
        }
    }
    Row {
        x: Theme.pad
        anchors.bottom: strip.top
        anchors.bottomMargin: 48
        spacing: Theme.gap
        Text { objectName: "searchDoorLabel"; text: shell.searchDoorLabel; visible: text !== ""; font.family: Theme.ui; font.pixelSize: Theme.small; font.weight: Font.DemiBold; color: Theme.amber }
        Text { objectName: "searchPhaseBadge"; text: shell.similarPhaseLabel; visible: text !== ""; font.family: Theme.ui; font.pixelSize: Theme.small; color: Theme.muted }
        Text { objectName: "searchDebugLine"; text: shell.searchDebugLine; visible: text !== ""; font.family: Theme.ui; font.pixelSize: Theme.tiny; color: Theme.faint }
        Text { objectName: "nameConfidence"; text: shell.nameConfidenceLabel; visible: text !== ""; font.family: Theme.ui; font.pixelSize: Theme.small; color: Theme.muted }
        Text { objectName: "screenQueryProgress"; text: shell.screenQueryProgressLabel; visible: shell.screenQueryInProgress; font.family: Theme.ui; font.pixelSize: Theme.small; color: Theme.amber }
    }
    Shortcut { sequence: "S"; enabled: viewer.active && shell.selectionOnFocus; onActivated: shell.findSimilar() }
    Shortcut { sequence: "W"; enabled: viewer.active; onActivated: shell.findSimilarWhole() }
    Shortcut { sequence: "F"; enabled: viewer.active; onActivated: shell.findSimilarFaces() }
    Shortcut { sequence: "Ctrl+D"; enabled: viewer.active; onActivated: shell.scanDuplicates() }
    Shortcut { sequence: "Ctrl+Shift+S"; enabled: shell.screenQueryAvailable && !shell.screenQueryInProgress; onActivated: shell.startScreenQuery() }
    Text {
        x: Theme.pad
        anchors.bottom: strip.top
        anchors.bottomMargin: 4
        width: parent.width - Theme.pad * 2
        text: shell.resultText
        wrapMode: Text.WordWrap
        font.family: Theme.ui
        font.pixelSize: Theme.small
        color: Theme.muted
        visible: shell.resultText !== ""
    }
    Text {
        objectName: "nameNote"
        x: Theme.pad
        anchors.bottom: strip.top
        anchors.bottomMargin: 26
        width: parent.width - Theme.pad * 2
        text: shell.nameNote
        wrapMode: Text.WordWrap
        font.family: Theme.display
        font.pixelSize: Theme.body
        color: Theme.text
        visible: shell.nameNote !== ""
    }
    Text {
        anchors.right: parent.right
        anchors.top: parent.top
        anchors.margins: Theme.pad + 8
        text: viewer.previewId !== "" ? "Previewing a match" : shell.focusName
        font.family: Theme.display
        font.pixelSize: Theme.lead
        color: Theme.muted
        elide: Text.ElideMiddle
        width: Math.min(360, parent.width / 3)
        horizontalAlignment: Text.AlignRight
    }

    // Contextual Synthesis Drawer — docks right while sticky crop / search is live.
    SynthesisDrawer {
        id: synth
        objectName: "synthesisDrawerHost"
        anchors.top: parent.top
        anchors.bottom: parent.bottom
        anchors.right: parent.right
        anchors.topMargin: Theme.pad
        anchors.bottomMargin: Theme.pad
        anchors.rightMargin: Theme.pad
        width: viewer.drawerOpen ? Math.max(260, parent.width * 0.42 - Theme.pad) : 0
        Behavior on width { NumberAnimation { duration: Theme.medium; easing.type: Theme.easing } }
        open: viewer.drawerOpen
        focusId: shell.focusId
        cropX: shell.selectionOnFocus ? shell.selectionX : 0
        cropY: shell.selectionOnFocus ? shell.selectionY : 0
        cropW: shell.selectionOnFocus ? shell.selectionW : 0
        cropH: shell.selectionOnFocus ? shell.selectionH : 0
        onCloseRequested: viewer.drawerForcedClosed = true
        onAskSubmitted: function (prompt) { shell.askAboutSelection(prompt) }
        onHitOpened: function (mediaId) {
            viewer.previewId = ""
            shell.openDiscoveryHit(mediaId)
            viewer.loupeOn = false
            viewer.syncSelectionFromShell()
            viewer.forceActiveFocus()
        }
    }

    // Matches from the loupe, as a strip of small prints under the photo.
    // Hidden while the Synthesis Drawer owns the 4-tile strip.
    Item {
        id: strip
        objectName: "similarStrip"
        anchors.left: parent.left
        anchors.right: parent.right
        anchors.bottom: parent.bottom
        height: 130
        visible: !viewer.drawerOpen && (viewer.loupeOn || shell.similarState !== "idle")
        Rectangle { anchors.fill: parent; color: Theme.surface; Rectangle { width: parent.width; height: 1; color: Theme.line } }
        Text {
            objectName: "matchHonesty"
            anchors.right: parent.right
            anchors.rightMargin: Theme.pad + 170
            y: 8
            width: parent.width * 0.35
            horizontalAlignment: Text.AlignRight
            elide: Text.ElideRight
            text: shell.similarCaution
            visible: shell.similarState === "ready" && text !== ""
            font.family: Theme.ui
            font.pixelSize: Theme.tiny
            color: Theme.faint
        }
        Text {
            objectName: "searchStatus"
            x: Theme.pad; y: 8
            text: shell.searchBusy ? "Looking through your photos…"
                : shell.similarState === "ready" ? (shell.similarCount === 0 ? "Nothing like that anywhere else yet." : shell.similarCount + " places this shows up")
                : "Drag around a detail, such as a face, a mug or a sign."
            font.family: Theme.ui
            font.pixelSize: Theme.small
            color: Theme.muted
        }
        ListView {
            anchors.fill: parent
            anchors.topMargin: 30
            anchors.leftMargin: Theme.pad
            orientation: ListView.Horizontal
            spacing: 6
            model: similarModel
            clip: true
            delegate: Item {
                width: 84; height: 84
                activeFocusOnTab: true
                Accessible.role: Accessible.Button
                Accessible.name: "Open match " + (index + 1)
                // Primary: open the match as Focus with sticky crop (result-to-canvas).
                // Shift: preview in place without changing Focus (hover-peek path).
                Keys.onReturnPressed: {
                    viewer.previewId = ""
                    shell.openDiscoveryHit(mediaId)
                    viewer.loupeOn = false
                    viewer.syncSelectionFromShell()
                    viewer.forceActiveFocus()
                }
                Image {
                    id: thumb
                    anchors.fill: parent
                    source: "image://archive/t/" + mediaId
                    fillMode: Image.PreserveAspectFit
                    asynchronous: true
                }
                // Fit (not crop) so the normalized match box stays on the pictured region.
                Item {
                    anchors.centerIn: thumb
                    width: thumb.paintedWidth
                    height: thumb.paintedHeight
                    visible: matchW > 0 && matchH > 0
                    Rectangle {
                        objectName: "stripMatchBox"
                        x: matchX * parent.width
                        y: matchY * parent.height
                        width: Math.max(2, matchW * parent.width)
                        height: Math.max(2, matchH * parent.height)
                        color: "transparent"
                        border.width: 2
                        border.color: Theme.amber
                    }
                }
                Rectangle { anchors.fill: parent; color: "transparent"; border.width: parent.activeFocus ? 3 : 0; border.color: Theme.amber }
                Rectangle { anchors.fill: parent; color: viewer.previewId === mediaId ? Theme.amber : "transparent"; opacity: viewer.previewId === mediaId ? 0.14 : 0; border.width: viewer.previewId === mediaId ? 2 : 0; border.color: Theme.amber }
                MouseArea {
                    anchors.fill: parent
                    onClicked: function (mouse) {
                        if (mouse.modifiers & Qt.ShiftModifier) {
                            viewer.previewId = mediaId
                            viewer.forceActiveFocus()
                            return
                        }
                        viewer.previewId = ""
                        shell.openDiscoveryHit(mediaId)
                        viewer.loupeOn = false
                        viewer.syncSelectionFromShell()
                        viewer.forceActiveFocus()
                    }
                }
            }
        }
        Row {
            anchors.right: parent.right
            anchors.top: parent.top
            anchors.margins: 6
            spacing: Theme.gap
            visible: shell.similarState === "ready"
            Tool { label: "Show on the roll"; onActivated: { shell.showMatchesOnRoll(); shell.escape(); viewer.closed() } }
        }
    }
}
