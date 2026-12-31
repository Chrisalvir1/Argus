"""Exchange fresh sensor samples and desired outputs with a local device driver."""

from __future__ import annotations

import json
import logging
import os
from pathlib import Path
import socket
import ssl
import struct
import tempfile
import time

_LOGGER = logging.getLogger(__name__)


def request(context, host, port, **body):
    payload = json.dumps(body).encode()
    with socket.create_connection((host, port), timeout=3) as sock:
        with context.wrap_socket(sock, server_hostname=host) as tls:
            tls.sendall(struct.pack(">BH", 2, len(payload)) + payload)
            with tls.makefile("rb") as reader:
                result = json.loads(reader.readline(2048))
    if result.get("v") != 1:
        raise ValueError("Guard rejected the request")
    return result


def sync(directory: Path, send, *, now: float | None = None) -> dict:
    state = send(action="status")
    contact = directory / "contact"
    current_time = time.time() if now is None else now
    try:
        with contact.open() as source:
            age = current_time - os.fstat(source.fileno()).st_mtime
            sample = source.read(16).strip()
    except OSError:
        age, sample = float("inf"), ""
    if 0 <= age <= 10 and sample in ("open", "closed"):
        state = send(
            action=sample,
            revision=state["revision"],
            sequence=state["sensor_sequence"] + 1,
        )

    # The local driver owns the physical outputs. A file replaces the previous
    # desired state atomically and carries enough information for reconciliation.
    desired = {
        "revision": state["revision"],
        "connected": state["connected"],
        "siren": state["triggered"] or state["sos"],
        "intrusion": state["triggered"],
        "sos": state["sos"],
    }
    with tempfile.NamedTemporaryFile(mode="w", dir=directory, delete=False) as target:
        temporary = Path(target.name)
        try:
            json.dump(desired, target)
            target.flush()
            os.replace(temporary, directory / "outputs.json")
        finally:
            temporary.unlink(missing_ok=True)
    return desired


def main():
    directory = Path(os.environ["GUARD_IO_DIRECTORY"])
    context = ssl.create_default_context(cafile=os.environ["GUARD_SERVER_CA"])
    context.load_cert_chain(
        os.environ["GUARD_SENSOR_CERT"], os.environ["GUARD_SENSOR_KEY"]
    )
    host, port = os.environ["GUARD_HOST"], int(os.environ["GUARD_PORT"])

    def send(**body):
        return request(context, host, port, **body)

    while True:
        try:
            sync(directory, send)
        except OSError, ValueError, TypeError, KeyError:
            _LOGGER.warning("Guard I/O could not confirm the current state")
        time.sleep(2)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    main()
