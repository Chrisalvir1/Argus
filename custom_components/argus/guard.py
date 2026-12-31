"""Optional observer for an isolated Guard. This client never sends commands."""

from __future__ import annotations

import json
import socket
import ssl
import struct
from pathlib import Path


def read_guard(directory: Path) -> dict:
    config = json.loads((directory / "observer.json").read_text(encoding="utf-8"))
    context = ssl.create_default_context(cafile=str(directory / "ca.pem"))
    context.load_cert_chain(directory / "observer.pem", directory / "observer.key")
    host = config["host"]
    with socket.create_connection((host, int(config["port"])), timeout=3) as sock:
        with context.wrap_socket(sock, server_hostname=host) as tls:
            data = b'{"action":"status"}'
            tls.sendall(struct.pack(">BH", 2, len(data)) + data)
            with tls.makefile("rb") as reader:
                result = json.loads(reader.readline(2048))
    if (
        not isinstance(result, dict)
        or result.get("v") != 1
        or type(result.get("revision")) is not int
        or result["revision"] < 0
        or any(
            type(result.get(k)) is not bool
            for k in ("triggered", "sos", "open", "connected")
        )
        or any(
            type(result.get(k)) is not int or result[k] not in range(4)
            for k in ("mode", "waiting")
        )
    ):
        raise ValueError("Unexpected Guard status")
    return {
        k: result[k]
        for k in (
            "revision",
            "connected",
            "triggered",
            "sos",
            "open",
            "mode",
            "waiting",
        )
    }
