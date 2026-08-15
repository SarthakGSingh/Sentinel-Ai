from PySide6.QtWidgets import (
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from frontend.components.status_card import StatusCard


class HomePage(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)

        self._build_ui()

    def _build_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(26, 24, 26, 24)
        main_layout.setSpacing(22)

        welcome_label = QLabel("Good morning")
        welcome_label.setObjectName("pageTitle")

        description_label = QLabel(
            "Sentinel is ready. System values are demonstration data for now."
        )
        description_label.setObjectName("pageSubtitle")

        main_layout.addWidget(welcome_label)
        main_layout.addWidget(description_label)

        cards_layout = QGridLayout()
        cards_layout.setHorizontalSpacing(16)
        cards_layout.setVerticalSpacing(16)

        cards = [
            StatusCard("CPU Usage", "24%", "Normal"),
            StatusCard("Memory", "4.8 GB", "60% of 8 GB"),
            StatusCard("Disk", "128 GB", "372 GB available"),
            StatusCard("Network", "Connected", "Private network"),
        ]

        cards_layout.addWidget(cards[0], 0, 0)
        cards_layout.addWidget(cards[1], 0, 1)
        cards_layout.addWidget(cards[2], 0, 2)
        cards_layout.addWidget(cards[3], 0, 3)

        for column in range(4):
            cards_layout.setColumnStretch(column, 1)

        main_layout.addLayout(cards_layout)

        command_title = QLabel("Quick Command")
        command_title.setObjectName("pageTitle")
        main_layout.addWidget(command_title)

        command_description = QLabel(
            "Command execution is disabled during the UI prototype phase."
        )
        command_description.setObjectName("pageSubtitle")
        main_layout.addWidget(command_description)

        command_layout = QHBoxLayout()
        command_layout.setSpacing(12)

        self.command_input = QLineEdit()
        self.command_input.setPlaceholderText(
            "Ask Sentinel to open an application or manage a file..."
        )

        execute_button = QPushButton("Run")
        execute_button.setObjectName("primaryButton")
        execute_button.clicked.connect(self._handle_demo_command)

        self.command_input.returnPressed.connect(self._handle_demo_command)

        command_layout.addWidget(self.command_input, 1)
        command_layout.addWidget(execute_button)

        main_layout.addLayout(command_layout)

        self.response_label = QLabel("Waiting for a command.")
        self.response_label.setObjectName("mutedLabel")
        self.response_label.setWordWrap(True)

        main_layout.addWidget(self.response_label)
        main_layout.addStretch()

    def _handle_demo_command(self):
        command = self.command_input.text().strip()

        if not command:
            self.response_label.setText("Enter a command first.")
            return

        self.response_label.setText(
            f'Prototype received: "{command}". No system action was executed.'
        )
        self.command_input.clear()
