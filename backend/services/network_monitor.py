"""Network summary helpers."""

from __future__ import annotations

import socket
from typing import Any

import psutil


class NetworkMonitor:
    """Collect network interface and connection information."""

    @staticmethod
    def get_interfaces() -> list[dict[str, Any]]:
        stats = psutil.net_if_stats()
        addrs = psutil.net_if_addrs()
        interfaces: list[dict[str, Any]] = []

        for name, address_list in addrs.items():
            ipv4_addresses = [
                address.address
                for address in address_list
                if address.family == socket.AF_INET
            ]
            stat = stats.get(name)

            interfaces.append(
                {
                    "name": name,
                    "addresses": ", ".join(ipv4_addresses) or "N/A",
                    "is_up": bool(stat.isup) if stat else False,
                    "speed": stat.speed if stat else 0,
                    "mtu": stat.mtu if stat else 0,
                }
            )

        return interfaces

    @staticmethod
    def get_io_counters() -> dict[str, int]:
        counters = psutil.net_io_counters()

        return {
            "bytes_sent": counters.bytes_sent,
            "bytes_recv": counters.bytes_recv,
            "packets_sent": counters.packets_sent,
            "packets_recv": counters.packets_recv,
        }

    @classmethod
    def get_snapshot(cls) -> dict[str, Any]:
        return {
            "interfaces": cls.get_interfaces(),
            "io": cls.get_io_counters(),
        }
