"""Loopback mTLS smoke test with ephemeral certificates and no HA connection."""
import os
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
            subprocess.run(["openssl", *args], check=True, cwd=tmp, stderr=subprocess.DEVNULL)

        openssl("req", "-x509", "-newkey", "ec", "-pkeyopt", "ec_paramgen_curve:P-256",
                "-nodes", "-keyout", "ca.key", "-out", "ca.pem", "-addext","basicConstraints=critical,CA:TRUE","-addext","keyUsage=critical,keyCertSign,cRLSign","-addext","subjectKeyIdentifier=hash","-subj", "/CN=Lab", "-days", "1")
        for role in ("server", "client"):
            Path(tmp, "ext").write_text(f"authorityKeyIdentifier=keyid:always\nsubjectKeyIdentifier=hash\nsubjectAltName=DNS:localhost\nextendedKeyUsage={role}Auth\n")
            openssl("req", "-newkey", "ec", "-pkeyopt", "ec_paramgen_curve:P-256", "-nodes",
                    "-keyout", role+".key", "-out", role+".csr", "-subj", "/CN="+role)
            openssl("x509", "-req", "-in", role+".csr", "-CA", "ca.pem", "-CAkey", "ca.key",
                    "-CAcreateserial", "-days", "1", "-out", role+".pem", "-extfile", "ext")
        env = dict(os.environ, GUARD_CLIENT_CA="ca.pem", GUARD_CERT="server.pem",
                   GUARD_KEY="server.key", GUARD_BIND="127.0.0.1:0")
        server = subprocess.Popen([binary], cwd=tmp, env=env, stderr=subprocess.PIPE, text=True)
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
            except (ssl.SSLError, ConnectionResetError):
                pass
            ctx.load_cert_chain(Path(tmp, "client.pem"), Path(tmp, "client.key"))
            assert query(bytes(18)) == b"guard-v1 shadow-only\n"
            for age, seen, result in [(60, 0, b"Append"), (60, 1, b"Duplicate"), (61, 1, b"New")]:
                assert query(struct.pack(">BqqB", 1, age, 60, seen)).strip() == result
            print("mTLS rejection, authenticated health and correlation passed")
        finally:
            server.terminate()
            server.wait(timeout=5)


if __name__ == "__main__":
    check()
