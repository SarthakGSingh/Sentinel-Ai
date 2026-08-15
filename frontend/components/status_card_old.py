from PySide6.QtWidgets import QFrame, QLabel, QVBoxLayout


class StatusCard(QFrame):
    def __init__(
        self,
        title: str,
        value: str,
        detail: str,
        parent=None,
    ):
        super().__init__(parent)

        self.setObjectName("statusCard")
        self.setMinimumHeight(130)

        title_label = QLabel(title)
        title_label.setObjectName("cardTitle")

        self.value_label = QLabel(value)
        self.value_label.setObjectName("cardValue")

        self.detail_label = QLabel(detail)
        self.detail_label.setObjectName("cardDetail")

        layout = QVBoxLayout(self)
        layout.setContentsMargins(18, 16, 18, 16)
        layout.setSpacing(7)
        layout.addWidget(title_label)
        layout.addWidget(self.value_label)
        layout.addWidget(self.detail_label)
        layout.addStretch()

    def set_value(self, value: str, detail: str | None = None):
        self.value_label.setText(value)

        if detail is not None:
            self.detail_label.setText(detail)
