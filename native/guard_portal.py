"""Independent Guard approval portal. Bind only to loopback behind a dedicated HTTPS origin."""

from http.server import BaseHTTPRequestHandler, HTTPServer
import argparse
import json
import os
from pathlib import Path
import secrets
import socket
import sqlite3
import ssl
import struct
import time
from urllib.parse import urlsplit

import webauthn
from webauthn.helpers.structs import (
    AuthenticatorSelectionCriteria,
    PublicKeyCredentialDescriptor,
    UserVerificationRequirement,
)

ACTIONS = {"status", "home", "away", "night", "disarm", "start_sos", "stop_sos"}
ORIGIN = os.environ["GUARD_ORIGIN"]
RP = urlsplit(ORIGIN).hostname
if not RP or ORIGIN != "https://" + urlsplit(ORIGIN).netloc:
    raise ValueError("A dedicated HTTPS origin is required")
os.umask(0o077)
db = sqlite3.connect(os.environ["GUARD_USERS"])
db.execute(
    "CREATE TABLE IF NOT EXISTS users(name TEXT PRIMARY KEY, cred BLOB UNIQUE, pub BLOB, count INTEGER)"
)
tickets = {}
tls = ssl.create_default_context(cafile=os.environ["GUARD_SERVER_CA"])
tls.load_cert_chain(os.environ["GUARD_OPERATOR_CERT"], os.environ["GUARD_OPERATOR_KEY"])


def command(action, revision=None, actor="portal"):
    data = json.dumps(dict(action=action, revision=revision, actor=actor)).encode()
    host = os.environ["GUARD_HOST"]
    with socket.create_connection(
        (host, int(os.environ["GUARD_PORT"])), timeout=3
    ) as sock:
        with tls.wrap_socket(sock, server_hostname=host) as channel:
            channel.sendall(struct.pack(">BH", 2, len(data)) + data)
            with channel.makefile("rb") as reader:
                result = json.loads(reader.readline(2048))
                if "error" in result:
                    raise ValueError("Command rejected")
                return result


def begin(body):
    name, action = body["name"], body["action"]
    if (
        not isinstance(name, str)
        or not name.isascii()
        or not name.isalnum()
        or len(name) > 48
    ):
        raise ValueError("Invalid user")
    row = db.execute("SELECT cred FROM users WHERE name=?", (name,)).fetchone()
    uv = UserVerificationRequirement.REQUIRED
    if action == "register":
        # Provisioning requires a one-time secret created on the independent host.
        if (
            row
            or not server.invite
            or not secrets.compare_digest(body["invite"], server.invite)
        ):
            raise ValueError("Invalid invitation")
        opts = webauthn.generate_registration_options(
            rp_id=RP,
            rp_name="Argus Guard",
            user_name=name,
            authenticator_selection=AuthenticatorSelectionCriteria(
                user_verification=uv
            ),
        )
        revision = None
    elif action in ACTIONS and row:
        revision = command("status")["revision"]
        if action != "status" and revision != body["revision"]:
            raise ValueError("State changed")
        opts = webauthn.generate_authentication_options(
            rp_id=RP,
            user_verification=uv,
            allow_credentials=[PublicKeyCredentialDescriptor(id=row[0])],
        )
    else:
        raise ValueError("Rejected")
    now = time.monotonic()
    for key in list(tickets):
        if tickets[key][0] <= now:
            tickets.pop(key)
    if len(tickets) >= 128:
        raise ValueError("Busy")
    token = secrets.token_urlsafe(32)
    tickets[token] = (now + 60, name, action, revision, opts.challenge)
    return dict(ticket=token, options=json.loads(webauthn.options_to_json(opts)))


def finish(body):
    expires, name, action, revision, challenge = tickets.pop(body["ticket"])
    if time.monotonic() >= expires:
        raise ValueError("Expired")
    args = dict(
        credential=body["credential"],
        expected_origin=ORIGIN,
        expected_rp_id=RP,
        expected_challenge=challenge,
        require_user_verification=True,
    )
    if action == "register":
        if not server.invite:
            raise ValueError("Closed")
        result = webauthn.verify_registration_response(**args)
        with db:
            db.execute(
                "INSERT INTO users VALUES(?,?,?,?)",
                (
                    name,
                    result.credential_id,
                    result.credential_public_key,
                    result.sign_count,
                ),
            )
        server.invite = None
        return {"registered": True}
    cred, pub, count = db.execute(
        "SELECT cred,pub,count FROM users WHERE name=?", (name,)
    ).fetchone()
    result = webauthn.verify_authentication_response(
        **args, credential_public_key=pub, credential_current_sign_count=count
    )
    if result.credential_id != cred:
        raise ValueError("Wrong credential")
    with db:
        updated = db.execute(
            "UPDATE users SET count=? WHERE name=? AND cred=? AND count=?",
            (result.new_sign_count, name, cred, count),
        ).rowcount
    if updated != 1:
        raise ValueError("Credential changed")
    return command(action, revision, name)


class Portal(BaseHTTPRequestHandler):
    def setup(self):
        super().setup()
        self.connection.settimeout(5)

    def respond(self, content, mime="application/json", status=200):
        self.send_response(status)
        self.send_header("Content-Type", mime)
        self.send_header("Cache-Control", "no-store")
        self.send_header(
            "Content-Security-Policy",
            "default-src 'none'; script-src 'self'; style-src 'self'; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'",
        )
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Length", str(len(content)))
        self.end_headers()
        self.wfile.write(content)

    def do_GET(self):
        files = {
            "/": ("portal.html", "text/html; charset=utf-8"),
            "/portal.js": ("portal.js", "text/javascript"),
            "/portal.css": ("portal.css", "text/css"),
        }
        if self.path not in files:
            return self.respond(b"{}", status=404)
        filename, mime = files[self.path]
        self.respond(Path(__file__).with_name(filename).read_bytes(), mime)

    def do_POST(self):
        try:
            if (
                self.headers.get("Origin") != ORIGIN
                or self.headers.get("Content-Type") != "application/json"
            ):
                raise ValueError("Rejected")
            size = int(self.headers["Content-Length"])
            if not 0 < size <= 32768:
                raise ValueError("Length")
            data = json.loads(self.rfile.read(size))
            result = {"/begin": begin, "/finish": finish}[self.path](data)
        except Exception:
            return self.respond(b'{"error":"rejected"}', status=403)
        self.respond(json.dumps(result).encode())


def revoke_user(name):
    with db:
        removed = db.execute("DELETE FROM users WHERE name=?", (name,)).rowcount
    if not removed:
        raise SystemExit("Guard user not found")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Argus Guard portal")
    parser.add_argument("--revoke-user", metavar="NAME")
    options = parser.parse_args()
    if options.revoke_user:
        revoke_user(options.revoke_user)
        raise SystemExit(0)
    server = HTTPServer(
        ("127.0.0.1", int(os.getenv("GUARD_PORTAL_PORT", "8443"))), Portal
    )
    server.invite = (
        secrets.token_urlsafe(32) if os.getenv("GUARD_ENROLL") == "1" else None
    )
    if server.invite:
        import sys

        if not sys.stdin.isatty():
            raise SystemExit("Enrollment needs a local terminal")
        with open("/dev/tty", "w") as tty:
            print("One-time enrollment code", server.invite, file=tty)
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    context.load_cert_chain(
        os.environ["GUARD_PORTAL_CERT"], os.environ["GUARD_PORTAL_KEY"]
    )
    server.socket = context.wrap_socket(server.socket, server_side=True)
    server.serve_forever()
