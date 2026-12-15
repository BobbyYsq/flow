"""Takes one note the way flow's feedback collector does and writes it into the file argv[1] (run by install.yml)."""
import http.server
import sys


class Take(http.server.BaseHTTPRequestHandler):
    def do_POST(self):
        with open(sys.argv[1], "wb") as f:
            f.write(self.rfile.read(int(self.headers["content-length"])))
        self.send_response(200)
        self.end_headers()


http.server.HTTPServer(("127.0.0.1", 8001), Take).serve_forever()
