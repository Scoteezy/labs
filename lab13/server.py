"""Run the packaging alpha on localhost, optionally simulating detector unavailability."""

import argparse
from http.server import ThreadingHTTPServer
from pathlib import Path
import sqlite3

from lab11.inspect import ApiError
from lab11.server import error_body
from lab12.server import handler_for as review_handler
from lab13.service import AlphaService

ROOT = Path(__file__).resolve().parent


def handler_for(service: AlphaService):
    class AlphaHandler(review_handler(service)):
        def do_GET(self):
            route = self.path.partition("?")[0]
            if route == "/health":
                self.respond(service.health)
                return
            if route.startswith("/pairs/"):
                parts = route.strip("/").split("/")
                if len(parts) == 2:
                    self.respond(lambda: service.card(parts[1]))
                    return
                if len(parts) == 3:
                    try:
                        content = service.image(parts[1], parts[2])
                    except ApiError as error:
                        self.send_json(error.status, error_body(error.code, error.status))
                        return
                    except OSError:
                        self.send_json(503, error_body("resource_unavailable", 503))
                        return
                    self.send_response(200)
                    self.send_header("Content-Type", "image/png")
                    self.send_header("Content-Length", str(len(content)))
                    self.send_header("Cache-Control", "no-store")
                    self.end_headers()
                    self.wfile.write(content)
                    return
            super().do_GET()

    return AlphaHandler


def create_server(service: AlphaService, port: int = 8767):
    return ThreadingHTTPServer(("127.0.0.1", port), handler_for(service))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8767)
    parser.add_argument("--db", type=Path, default=ROOT / "runtime/alpha.sqlite")
    parser.add_argument("--simulate-failure", action="store_true")
    args = parser.parse_args()
    if not 0 <= args.port <= 65535:
        parser.error("--port must be between 0 and 65535")
    try:
        service = AlphaService(args.db, args.simulate_failure)
        server = create_server(service, args.port)
    except (OSError, ValueError, KeyError, sqlite3.Error) as error:
        parser.exit(1, f"{error}\n")
    try:
        print(f"Listening on http://127.0.0.1:{server.server_port}", flush=True)
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
