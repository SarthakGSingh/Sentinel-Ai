from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QFrame,
    QLabel,
    QProgressBar,
    QVBoxLayout,
)


class StatusCard(QFrame):
    """Dashboard card that displays a system resource percentage."""

    def __init__(
        self,
        title: str,
        value: float = 0,
        color: str = "#4f8cff",
        parent=None,
    ):
        super().__init__(parent)

        self.color = color
        self.setObjectName("statusCard")
        self.setMinimumSize(180, 140)

        self.title_label = QLabel(title)
        self.title_label.setObjectName("cardTitle")

        self.value_label = QLabel("0%")
        self.value_label.setObjectName("cardValue")
        self.value_label.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setTextVisible(False)
        self.progress_bar.setFixedHeight(8)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(18, 16, 18, 16)
        layout.setSpacing(12)
        layout.addWidget(self.title_label)
        layout.addWidget(self.value_label)
        layout.addWidget(self.progress_bar)

        self.setStyleSheet(
            f"""
            QFrame#statusCard {{
                background-color: #171c2b;
                border: 1px solid #293149;
                border-radius: 12px;
            }}

            QLabel#cardTitle {{
                color: #9ca7bd;
                font-size: 14px;
                font-weight: 600;
            }}

            QLabel#cardValue {{
                color: #f3f6ff;
                font-size: 28px;
                font-weight: 700;
            }}

            QProgressBar {{
                background-color: #252c40;
                border: none;
                border-radius: 4px;
            }}

            QProgressBar::chunk {{
                background-color: {self.color};
                border-radius: 4px;
            }}
            """
        )

        self.set_value(value)

    def set_value(self, value: float | int | None) -> None:
        """Update the displayed percentage."""

        if value is None:
            self.value_label.setText("N/A")
            self.progress_bar.setValue(0)
            return

        safe_value = max(0, min(100, float(value)))
        self.value_label.setText(f"{safe_value:.1f}%")
        self.progress_bar.setValue(round(safe_value))

    def set_text(self, text: str) -> None:
        """Display nonnumeric status text."""

        self.value_label.setText(text)
        self.progress_bar.setValue(0)
