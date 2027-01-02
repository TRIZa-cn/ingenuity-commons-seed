"""Loopback smoke adapter. Deliberately provides no production or remote-access mode."""

import json, sqlite3, secrets, tempfile
from pathlib import Path
from phase1_log import Log, identity
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit, parse_qs
from phase1_log import Denied, need


def adapter(log, port=0, check_legacy=None, authenticated_actor=None):
    lab = secrets.token_hex(16)

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def dispatch(self):
            host = "127.0.0.1:" + str(self.server.server_port)
            need(
                self.headers.get("Origin") in (None, "http://" + host)
                and self.headers.get("Host") == host,
                403,
                "lab_only",
            )
            u = urlsplit(self.path)
            q = parse_qs(u.query)
            need(u.path.startswith("/api/tic/"), 404, "unknown")
            path = u.path[9:]
            if self.command == "GET":
                if path == "commit/config":
                    return dict(log.config(), lab_id=lab)
                if path == "lab-seat":
                    return dict(seat_id=identity.generate_worker_id())
                if path == "ctlog/sth":
                    return log.heads(second=int(q["size"][0]) if "size" in q else None)
                if path == "ctlog/consistency":
                    return log.heads(int(q["first"][0]), int(q["second"][0]))
                raise Denied(404, "unknown")
            n = int(self.headers.get("Content-Length", "0"))
            need(
                0 < n <= 262144
                and self.headers.get_content_type() == "application/json"
            )

            def unique(pairs):
                d = dict(pairs)
                need(len(d) == len(pairs))
                return d

            body = json.loads(self.rfile.read(n), object_pairs_hook=unique)
            if path == "seat/bind-pubkey":
                if authenticated_actor:
                    try:
                        actor = authenticated_actor(
                            self.headers.get("Authorization", "")
                        )
                    except PermissionError:
                        raise Denied(401, "authentication_required")
                    need(
                        isinstance(actor, str) and actor, 401, "authentication_required"
                    )
                    return log.bind(body, actor=actor)
                return log.bind(body, check_legacy=check_legacy)
            if path == "commit":
                return log.commit(body)
            if path == "reveal":
                return log.reveal(body)
            raise Denied(404, "unknown")

        def do_GET(self):
            if (
                self.command == "GET"
                and self.path == "/"
                and self.headers.get("Host")
                == "127.0.0.1:" + str(self.server.server_port)
            ):
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header(
                    "Content-Security-Policy",
                    "default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; connect-src 'self'; frame-ancestors 'none'; form-action 'none'",
                )
                self.end_headers()
                self.wfile.write(
                    Path(__file__).with_name("phase1_lab.html").read_bytes()
                )
                return
            try:
                result = self.dispatch()
                status = 200
            except Denied as e:
                status = e.status
                result = {"error": str(e)}
                if hasattr(e, "head_chain_hash"):
                    result["head_chain_hash"] = e.head_chain_hash
            except sqlite3.IntegrityError:
                status = 409
                result = {"error": "conflict"}
            except (ValueError, KeyError, TypeError, OverflowError, RecursionError):
                status = 400
                result = {"error": "invalid"}
            b = json.dumps(result).encode()
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Length", str(len(b)))
            self.end_headers()
            self.wfile.write(b)

        do_POST = do_GET

    return ThreadingHTTPServer(("127.0.0.1", port), Handler)


if __name__ == "__main__":
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

    with tempfile.TemporaryDirectory() as root:
        log = Log(Path(root) / "demo.sqlite", Ed25519PrivateKey.generate(), "isolated")
        with adapter(log) as http:
            print("http://127.0.0.1:%s/" % http.server_port, flush=True)
            http.serve_forever()
