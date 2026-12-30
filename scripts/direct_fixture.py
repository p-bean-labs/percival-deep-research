"""Disposable SearX, source and OpenAI fixture for the direct Docker probe."""

import os
import time
from http.server import ThreadingHTTPServer
from pathlib import Path

from pipeline_probe import Upstream


class Fixture(Upstream):
    delay_s = 0

    def do_GET(self):  # noqa: N802
        if self.path.startswith("/search"):
            self.respond(
                {
                    "results": [
                        {
                            "url": "http://fixture:8765/source",
                            "title": "Fixture",
                            "content": "Fixture evidence",
                        }
                    ]
                }
            )
        else:
            self.respond(
                "<html><title>Fixture source</title><body><p>"
                + "Fixture evidence supports bounded research. " * 240
                + "</p></body></html>",
                "text/html",
            )

    def do_POST(self):  # noqa: N802
        if self.headers.get("Authorization") != "Bearer fixture-not-real":
            self.send_error(401)
            return
        state = os.environ.get("FIXTURE_STATE_DIR")
        if state:
            directory = Path(state)
            mode = (directory / "mode").read_text().strip()
            (directory / "started").write_text("1")
            if mode == "slow":
                time.sleep(45)
            elif mode == "reject":
                self.rfile.read(int(self.headers.get("Content-Length", "0")))
                self.send_response(401)
                self.send_header("Content-Type", "application/json")
                self.end_headers()
                self.wfile.write(b'{"error":{"message":"fixture-private-body-marker"}}')
                return
        super().do_POST()


if __name__ == "__main__":
    # The parent class deliberately uses one shared counter across requests.
    Upstream.delay_s = 0
    ThreadingHTTPServer(("0.0.0.0", 8765), Fixture).serve_forever()
