from pathlib import Path

import psutil


class SystemMonitor:
    """Collect current system resource information."""

    @staticmethod
    def get_cpu_usage() -> float:
        return psutil.cpu_percent(interval=None)

    @staticmethod
    def get_memory_usage() -> float:
        return psutil.virtual_memory().percent

    @staticmethod
    def get_disk_usage() -> float:
        root_path = Path.cwd().anchor or "/"
        return psutil.disk_usage(root_path).percent

    @staticmethod
    def get_battery_status() -> dict:
        battery = psutil.sensors_battery()

        if battery is None:
            return {
                "available": False,
                "percent": None,
                "plugged_in": None,
            }

        return {
            "available": True,
            "percent": battery.percent,
            "plugged_in": battery.power_plugged,
        }

    @classmethod
    def get_snapshot(cls) -> dict:
        return {
            "cpu": cls.get_cpu_usage(),
            "memory": cls.get_memory_usage(),
            "disk": cls.get_disk_usage(),
            "battery": cls.get_battery_status(),
        }
