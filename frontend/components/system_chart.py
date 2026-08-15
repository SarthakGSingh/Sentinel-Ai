"""Real-time system performance chart widget using Matplotlib and PySide6."""

import matplotlib

matplotlib.use("QtAgg")

from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.figure import Figure
from PySide6.QtWidgets import QVBoxLayout, QWidget


class SystemChart(QWidget):
    """A widget that displays a scrolling line chart for real-time data."""

    def __init__(
        self,
        title: str,
        ylabel: str = "Usage (%)",
        max_points: int = 60,
        parent=None,
    ):
        super().__init__(parent)
        self.title = title
        self.ylabel = ylabel
        self.max_points = max_points
        self.data = []

        # Setup Matplotlib figure
        self.figure = Figure(figsize=(5, 2.5), dpi=100)
        self.figure.patch.set_facecolor("#1e1e1e")
        self.canvas = FigureCanvas(self.figure)
        self.ax = self.figure.add_subplot(111)
        self._style_axes()

        # Layout
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.canvas)

    def _style_axes(self):
        """Apply dark theme styling to the axes."""
        self.ax.set_facecolor("#2d2d2d")
        self.ax.spines["bottom"].set_color("#555555")
        self.ax.spines["top"].set_color("#555555")
        self.ax.spines["left"].set_color("#555555")
        self.ax.spines["right"].set_color("#555555")
        self.ax.tick_params(colors="#cccccc", labelsize=8)
        self.ax.set_title(self.title, color="#ffffff", fontsize=10, pad=8)
        self.ax.set_ylabel(self.ylabel, color="#cccccc", fontsize=8)
        self.ax.set_xlabel("Time (s)", color="#cccccc", fontsize=8)
        self.ax.set_ylim(0, 100)
        self.ax.grid(True, linestyle="--", alpha=0.3, color="#555555")

    def update_data(self, new_value: float):
        """Append a new data point and refresh the chart."""
        self.data.append(new_value)
        if len(self.data) > self.max_points:
            self.data.pop(0)

        self.ax.clear()
        self._style_axes()
        self.ax.plot(
            self.data,
            color="#00bcd4",
            linewidth=1.5,
            marker="",
            antialiased=True,
        )
        self.ax.fill_between(
            range(len(self.data)),
            self.data,
            alpha=0.15,
            color="#00bcd4",
        )
        self.ax.set_xlim(0, self.max_points)
        self.canvas.draw_idle()
