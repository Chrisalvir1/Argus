"""Loopback mTLS smoke test with ephemeral certificates and no HA connection."""

import os
import sys
import threading
import json
import sqlite3
from pathlib import Path
import socket
import ssl
import struct
import subprocess
import tempfile


def check():
    binary = Path(__file__).resolve().parent / "target/debug/argusd"
    with tempfile.TemporaryDirectory() as tmp:

        def openssl(*args):
            subprocess.run(
                ["openssl", *args], check=True, cwd=tmp, stderr=subprocess.DEVNULL
            )

        openssl(
            "req",
            "-x509",
            "-newkey",
            "ec",
            "-pkeyopt",
            "ec_paramgen_curve:P-256",
            "-nodes",
            "-keyout",
            "ca.key",
            "-out",
            "ca.pem",
            "-addext",
            "basicConstraints=critical,CA:TRUE",
            "-addext",
            "keyUsage=critical,keyCertSign,cRLSign",
            "-addext",
            "subjectKeyIdentifier=hash",
            "-subj",
            "/CN=Lab",
            "-days",
            "1",
        )
        for role in ("server", "client", "operator", "sensor"):
            Path(tmp, "ext").write_text(
                f"authorityKeyIdentifier=keyid:always\nsubjectKeyIdentifier=hash\nsubjectAltName=DNS:localhost\nextendedKeyUsage={'server' if role == 'server' else 'client'}Auth\n"
            )
            openssl(
                "req",
                "-newkey",
                "ec",
                "-pkeyopt",
                "ec_paramgen_curve:P-256",
                "-nodes",
                "-keyout",
                role + ".key",
                "-out",
                role + ".csr",
                "-subj",
                "/CN=" + role,
            )
            openssl(
                "x509",
                "-req",
                "-in",
                role + ".csr",
                "-CA",
                "ca.pem",
                "-CAkey",
                "ca.key",
                "-CAcreateserial",
                "-days",
                "1",
                "-out",
                role + ".pem",
                "-extfile",
                "ext",
            )
        env = dict(
            os.environ,
            GUARD_CLIENT_CA="ca.pem",
            GUARD_CERT="server.pem",
            GUARD_KEY="server.key",
            GUARD_BIND="127.0.0.1:0",
        )
        env.update(
            GUARD_OBSERVER_CERT="client.pem",
            GUARD_DB="guard.db",
            GUARD_OPERATOR_CERT="operator.pem",
            GUARD_SENSOR_CERT="sensor.pem",
        )
        subprocess.run([binary, "init"], cwd=tmp, env=env, check=True)
        server = subprocess.Popen(
            [binary], cwd=tmp, env=env, stderr=subprocess.PIPE, text=True
        )
        try:
            port = int(server.stderr.readline().strip().split(":")[-1])
            ctx = ssl.create_default_context(cafile=str(Path(tmp, "ca.pem")))

            def query(frame):
                with socket.create_connection(("127.0.0.1", port), 3) as sock:
                    with ctx.wrap_socket(sock, server_hostname="localhost") as tls:
                        tls.sendall(frame)
                        return tls.recv(128)

            try:
                assert not query(bytes(18))
            except ssl.SSLError, ConnectionResetError:
                pass
            ctx.load_cert_chain(Path(tmp, "client.pem"), Path(tmp, "client.key"))
            assert query(bytes(18)) == b"guard-v1 shadow-only\n"
            for age, seen, result in [
                (60, 0, b"Append"),
                (60, 1, b"Duplicate"),
                (61, 1, b"New"),
            ]:
                assert query(struct.pack(">BqqB", 1, age, 60, seen)).strip() == result
            sequence = 0

            def command(role, action, revision, *, sensor_sequence=None):
                nonlocal ctx, sequence
                if role == "sensor" and sensor_sequence is None:
                    sequence += 1
                    sensor_sequence = sequence
                ctx = ssl.create_default_context(cafile=str(Path(tmp, "ca.pem")))
                ctx.load_cert_chain(Path(tmp, role + ".pem"), Path(tmp, role + ".key"))
                data = json.dumps(
                    dict(action=action, revision=revision, sequence=sensor_sequence)
                ).encode()
                return json.loads(query(struct.pack(">BH", 2, len(data)) + data))

            import runpy

            root = Path(__file__).resolve().parents[1]
            read_guard = runpy.run_path(str(root / "custom_components/argus/guard.py"))[
                "read_guard"
            ]
            Path(tmp, "observer.json").write_text(
                json.dumps(dict(host="localhost", port=port))
            )
            for suffix in ("pem", "key"):
                Path(tmp, "observer." + suffix).symlink_to("client." + suffix)
            assert read_guard(Path(tmp))["revision"] == 0
            assert command("client", "status", 0)["revision"] == 0
            for role, action in (
                ("client", "away"),
                ("client", "closed"),
                ("operator", "closed"),
                ("sensor", "disarm"),
            ):
                assert command(role, action, 0) == {"error": "rejected"}
            assert command("operator", "away", 0) == {"error": "rejected"}
            assert command("sensor", "open", 0)["connected"]
            assert command("sensor", "closed", 0, sensor_sequence=sequence) == {
                "error": "rejected"
            }
            assert command("operator", "away", 0)["waiting"] == 2
            assert command("sensor", "closed", 1)["mode"] == 2
            assert command("sensor", "open", 2)["triggered"]
            assert command("sensor", "closed", 3)["triggered"]
            assert command("operator", "start_sos", 4)["sos"]
            server.terminate()
            server.wait(timeout=5)
            server = subprocess.Popen(
                [binary], cwd=tmp, env=env, stderr=subprocess.PIPE, text=True
            )
            port = int(server.stderr.readline().strip().split(":")[-1])
            state = command("client", "status", 0)
            assert not state["connected"]
            assert state["triggered"] and state["sos"] and state["revision"] == 5
            assert command("operator", "disarm", 4) == {"error": "rejected"}
            assert command("client", "disarm", 5) == {"error": "rejected"}
            assert command("operator", "stop_sos", 5)["triggered"]
            assert command("operator", "disarm", 6)["mode"] == 0
            with sqlite3.connect(Path(tmp, "guard.db")) as db:
                assert db.execute("SELECT count(*) FROM events").fetchone() == (7,)
            assert command("sensor", "closed", 7, sensor_sequence=sequence) == {
                "error": "rejected"
            }
            assert command("sensor", "closed", 7)["connected"]
            if "--portal" in sys.argv:
                import secrets
                from http.server import HTTPServer

                os.environ.update(
                    GUARD_ORIGIN="https://localhost",
                    GUARD_USERS=tmp + "/users.db",
                    GUARD_SERVER_CA=tmp + "/ca.pem",
                    GUARD_OPERATOR_CERT=tmp + "/operator.pem",
                    GUARD_OPERATOR_KEY=tmp + "/operator.key",
                    GUARD_HOST="localhost",
                    GUARD_PORT=str(port),
                )
                import guard_portal as portal

                http = HTTPServer(("127.0.0.1", 0), portal.Portal)
                portal.server = http
                http.invite = secrets.token_urlsafe(32)
                portal.ORIGIN = f"https://localhost:{http.server_port}"
                context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
                context.load_cert_chain(tmp + "/server.pem", tmp + "/server.key")
                http.socket = context.wrap_socket(http.socket, server_side=True)
                client = subprocess.Popen(
                    ["node", str(Path(__file__).with_name("check_portal.cjs"))],
                    env=dict(
                        os.environ, GUARD_ORIGIN=portal.ORIGIN, TEST_INVITE=http.invite
                    ),
                )
                threading.Thread(
                    target=lambda: (client.wait(), http.shutdown()), daemon=True
                ).start()
                http.serve_forever()
                http.server_close()
                assert client.returncode == 0
            from guard_io import request, sync

            context = ssl.create_default_context(cafile=str(Path(tmp, "ca.pem")))
            context.load_cert_chain(Path(tmp, "sensor.pem"), Path(tmp, "sensor.key"))

            def send(**data):
                return request(context, "localhost", port, **data)

            io_dir = Path(tmp, "io")
            io_dir.mkdir()
            contact = io_dir / "contact"
            contact.write_text("closed")
            confirmed = sync(io_dir, send)
            assert confirmed["connected"] and not confirmed["siren"]
            assert command("operator", "away", confirmed["revision"])["mode"] == 2
            contact.write_text("open")
            triggered = sync(io_dir, send)
            assert (
                triggered["siren"] and triggered["intrusion"] and not triggered["sos"]
            )
            assert json.loads((io_dir / "outputs.json").read_text()) == triggered
            contact.write_text("closed")
            assert sync(io_dir, send)["siren"]
            print("Independent I/O adapter passed with a simulated contact and output")
            print("mTLS, role isolation, replay, latch, restart, audit and SOS passed")
        finally:
            server.terminate()
            server.wait(timeout=5)


if __name__ == "__main__":
    check()
