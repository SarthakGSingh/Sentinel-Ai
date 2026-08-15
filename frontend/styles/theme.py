"""Single dark visual language used throughout Sentinel."""

APP_STYLESHEET = """
QWidget {
    color: #d9e4f5;
    font-family: "Segoe UI";
    font-size: 12px;
}

QMainWindow,
QWidget#applicationRoot,
QWidget#sentinelPage,
QWidget#homePage,
QWidget#settingsPage,
QScrollArea#dashboardScroll,
QScrollArea#dashboardScroll > QWidget > QWidget {
    background-color: #060b15;
}

QWidget#sidebar {
    background-color: #0a1120;
    border-right: 1px solid #17243a;
}

QWidget#topbar {
    background-color: #080e1a;
    border-bottom: 1px solid #17243a;
}

QLabel#sidebarBrandName {
    color: #f6f9ff;
    font-size: 15px;
    font-weight: 800;
}

QLabel#sidebarBrandSubtitle {
    color: #91a0b6;
    font-size: 9px;
}

QLabel#brandMark,
QLabel#glyphBadge {
    color: #ddebff;
    background-color: #133d78;
    border: 1px solid #2872d6;
    border-radius: 7px;
    font-size: 10px;
    font-weight: 800;
}

QLabel#brandMark {
    color: #ddebff;
    background-color: #12438f;
    border-color: #2e82fa;
    font-size: 13px;
}

QLabel#glyphBadge[accent="green"] {
    color: #b9ffe6;
    background-color: #0d503e;
    border-color: #1daa7f;
}

QLabel#glyphBadge[accent="violet"] {
    color: #e4d8ff;
    background-color: #382669;
    border-color: #8f68ec;
}

QLabel#glyphBadge[accent="orange"] {
    color: #ffe1b5;
    background-color: #603b17;
    border-color: #d98728;
}

QPushButton#sidebarCollapseButton,
QPushButton#topIconButton {
    color: #9fb0c8;
    background: transparent;
    border: none;
    border-radius: 5px;
    min-width: 25px;
    min-height: 25px;
    font-weight: 700;
}

QPushButton#sidebarCollapseButton:hover,
QPushButton#topIconButton:hover {
    color: #eef5ff;
    background-color: #14223a;
}

QPushButton#navButton {
    color: #a7b7cf;
    background: transparent;
    border: 1px solid transparent;
    border-radius: 5px;
    min-height: 32px;
    padding: 0 10px;
    text-align: left;
    font-size: 11px;
}

QPushButton#navButton:hover {
    color: #edf4ff;
    background-color: #101d32;
}

QPushButton#navButton:checked {
    color: #eef5ff;
    background-color: #1b56c8;
    border-color: #3675e5;
}

QPushButton#profileButton {
    color: #cbd8ea;
    background-color: #0e1829;
    border: 1px solid #1b2d48;
    border-radius: 6px;
    min-height: 34px;
    padding: 0 10px;
    text-align: left;
    font-size: 11px;
}

QPushButton#profileButton:hover {
    color: #f4f8ff;
    border-color: #3466ae;
}

QLabel#topbarTitle {
    color: #c4d0e3;
    font-size: 11px;
    font-weight: 700;
    min-width: 110px;
}

QLineEdit#topSearch {
    color: #dce8fa;
    background-color: #101a2b;
    border: 1px solid #1c2c47;
    border-radius: 8px;
    min-height: 28px;
    padding: 0 12px;
}

QLineEdit#topSearch:focus {
    border-color: #397cec;
}

QPushButton#topAvatarButton {
    color: #e8f1ff;
    background-color: #6a4541;
    border: 1px solid #a7746f;
    border-radius: 13px;
    min-width: 26px;
    min-height: 26px;
    max-width: 26px;
    max-height: 26px;
    font-size: 10px;
    font-weight: 800;
}

QLabel#pageTitle,
QLabel#assistantHeroTitle {
    color: #f4f7fc;
    font-size: 19px;
    font-weight: 700;
}

QLabel#pageSubtitle,
QLabel#heroSubtitle,
QLabel#cardSubtitle,
QLabel#mutedLabel,
QLabel#settingsStatus {
    color: #8b9bb3;
    font-size: 11px;
}

QLabel#statCaption {
    color: #8e9fb7;
    font-size: 10px;
    font-weight: 700;
}

QLabel#bigStat {
    color: #eff5ff;
    font-size: 17px;
    font-weight: 700;
}

QFrame#surfaceCard,
QFrame#dashboardCard,
QFrame#commandDock,
QFrame#commandCenter,
QFrame#settingsPanel,
QFrame#statusCard {
    background-color: #0d1727;
    border: 1px solid #1a2b47;
    border-radius: 8px;
}

QFrame#surfaceCard:hover,
QFrame#dashboardCard:hover {
    border-color: #2c4872;
}

QLabel#sectionTitle {
    color: #eaf1fb;
    font-size: 12px;
    font-weight: 700;
}

QLabel#actionTileTitle {
    color: #eaf1fb;
    font-size: 11px;
    font-weight: 700;
}

QLabel#actionTileSubtitle {
    color: #8090a7;
    font-size: 9px;
}

QFrame#actionTile {
    background-color: #111c2e;
    border: 1px solid #1b2c48;
    border-radius: 7px;
}

QFrame#actionTile:hover {
    background-color: #15243b;
    border-color: #3675e5;
}

QFrame#appTile {
    background-color: #101b2d;
    border: 1px solid #1b2c48;
    border-radius: 7px;
}

QFrame#appTile:hover {
    background-color: #15243b;
    border-color: #397cec;
}

QLabel#appTileTitle {
    color: #e6eef9;
    font-size: 11px;
    font-weight: 700;
}

QLabel#appTileSubtitle {
    color: #8090a7;
    font-size: 9px;
}

QLabel#activityText,
QLabel#metricName,
QLabel#processName,
QLabel#storageName {
    color: #d6e0ef;
    font-size: 11px;
}

QLabel#activityTime,
QLabel#metricValue,
QLabel#processUsage,
QLabel#storageAmount {
    color: #8091aa;
    font-size: 10px;
}

QProgressBar#metricBar,
QProgressBar#storageBar {
    background-color: #172640;
    border: none;
    border-radius: 3px;
}

QProgressBar#metricBar::chunk {
    background-color: #2c73e5;
    border-radius: 3px;
}

QProgressBar#storageBar::chunk {
    background-color: #2db890;
    border-radius: 3px;
}

QLineEdit,
QTextEdit,
QPlainTextEdit {
    color: #dce8fa;
    background-color: #0b1423;
    border: 1px solid #1c2c47;
    border-radius: 6px;
    padding: 8px 10px;
    selection-background-color: #275bc0;
}

QLineEdit:focus,
QTextEdit:focus,
QPlainTextEdit:focus {
    border-color: #397cec;
}

QLineEdit#assistantCommandInput {
    background-color: #0b1423;
    min-height: 34px;
    font-size: 12px;
}

QPushButton#primaryButton,
QPushButton#assistantSendButton,
QPushButton#paletteSubmit {
    color: #eff5ff;
    background-color: #1f5bd3;
    border: 1px solid #3678ee;
    border-radius: 6px;
    min-height: 30px;
    padding: 0 14px;
    font-weight: 700;
}

QPushButton#primaryButton:hover,
QPushButton#assistantSendButton:hover,
QPushButton#paletteSubmit:hover {
    background-color: #2b6ce9;
}

QPushButton#commandToolButton,
QPushButton#executePlanButton,
QPushButton#secondaryButton,
QPushButton#subtleButton {
    color: #aebed4;
    background-color: #111d31;
    border: 1px solid #223654;
    border-radius: 6px;
    min-height: 30px;
    padding: 0 11px;
    font-weight: 600;
}

QPushButton#subtleButton {
    color: #6fa8ff;
    background: transparent;
    border: none;
    padding: 0;
    text-align: left;
}

QPushButton#secondaryButton:hover {
    color: #edf4ff;
    background-color: #162742;
    border-color: #397cec;
}

QPushButton#commandToolButton:hover,
QPushButton#executePlanButton:hover:enabled {
    color: #ecf3ff;
    background-color: #182a46;
    border-color: #397cec;
}

QPushButton#executePlanButton:disabled {
    color: #65748c;
    background-color: #101827;
    border-color: #1a2940;
}

QTextEdit#assistantOutput {
    color: #b9c9df;
    background-color: #09111f;
    border-color: #1a2b47;
    font-family: "Cascadia Mono";
    font-size: 10px;
}

QTextEdit#terminalConsole {
    color: #a9f6c9;
    background-color: #05080e;
    border: 1px solid #172a43;
    border-radius: 6px;
    padding: 12px;
    font-family: "Cascadia Mono";
    font-size: 11px;
}

QLabel#planSummary,
QLabel#shortcutHint {
    color: #8d9cb2;
    font-size: 10px;
}

QLabel#modelPill,
QLabel#activeModelPill,
QLabel#sentinelPill,
QLabel#onlinePill {
    color: #9aacc5;
    background-color: #111d31;
    border: 1px solid #213450;
    border-radius: 5px;
    padding: 4px 7px;
    font-size: 9px;
}

QLabel#activeModelPill,
QLabel#onlinePill {
    color: #9eeed2;
    background-color: #103a35;
    border-color: #237f6d;
}

QTableWidget {
    color: #c8d6e8;
    background-color: #0b1423;
    alternate-background-color: #0e192a;
    border: 1px solid #1a2b47;
    border-radius: 7px;
    gridline-color: #162640;
    selection-background-color: #1e4f9f;
    selection-color: #ffffff;
}

QTableWidget::item {
    padding: 5px 8px;
    border: none;
}

QHeaderView::section {
    color: #93a5be;
    background-color: #101c2e;
    border: none;
    border-bottom: 1px solid #1b2d49;
    padding: 7px 8px;
    font-size: 10px;
    font-weight: 700;
}

QComboBox,
QSpinBox {
    color: #dce8fa;
    background-color: #0b1423;
    border: 1px solid #1c2c47;
    border-radius: 6px;
    min-height: 30px;
    padding: 0 9px;
}

QComboBox:focus,
QSpinBox:focus {
    border-color: #397cec;
}

QComboBox::drop-down {
    border: none;
    width: 24px;
}

QComboBox QAbstractItemView {
    color: #dce8fa;
    background-color: #101c2e;
    border: 1px solid #2b4670;
    selection-background-color: #1f5bd3;
}

QDialog#commandPalette {
    background-color: #0b1423;
    border: 1px solid #346ed1;
    border-radius: 8px;
}

QLabel#paletteTitle {
    color: #eef4ff;
    font-size: 14px;
    font-weight: 700;
}

QLabel#paletteHint,
QLabel#paletteStatus {
    color: #91a0b6;
    font-size: 10px;
}

QScrollBar:vertical {
    background: transparent;
    width: 7px;
    margin: 6px 2px 6px 0;
}

QScrollBar::handle:vertical {
    background-color: #29405f;
    border-radius: 3px;
    min-height: 36px;
}

QScrollBar::handle:vertical:hover {
    background-color: #42658f;
}

QScrollBar::add-line:vertical,
QScrollBar::sub-line:vertical,
QScrollBar::add-page:vertical,
QScrollBar::sub-page:vertical {
    background: transparent;
    border: none;
}

QScrollBar:horizontal {
    background: transparent;
    height: 7px;
    margin: 0 6px 2px 6px;
}

QScrollBar::handle:horizontal {
    background-color: #29405f;
    border-radius: 3px;
    min-width: 36px;
}

QScrollBar::handle:horizontal:hover {
    background-color: #42658f;
}

QScrollBar::add-line:horizontal,
QScrollBar::sub-line:horizontal,
QScrollBar::add-page:horizontal,
QScrollBar::sub-page:horizontal {
    background: transparent;
    border: none;
}

QTableCornerButton::section {
    background-color: #101c2e;
    border: none;
    border-right: 1px solid #1b2d49;
    border-bottom: 1px solid #1b2d49;
}

QMessageBox {
    background-color: #0d1727;
}
"""
