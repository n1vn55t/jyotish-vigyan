import http.server
import socketserver

PORT = 3000


class RedirectHandler(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        target = f"http://localhost:5173{self.path}"
        self.send_response(302)
        self.send_header("Location", target)
        self.end_headers()

    def do_HEAD(self):
        self.send_response(302)
        self.send_header("Location", f"http://localhost:5173{self.path}")
        self.end_headers()

    def log_message(self, format, *args):
        pass


if __name__ == "__main__":
    try:
        with socketserver.TCPServer(("0.0.0.0", PORT), RedirectHandler) as httpd:
            print(f"Port 3000 redirector active -> http://localhost:5173")
            httpd.serve_forever()
    except Exception as e:
        print(f"Port 3000 redirector could not bind: {e}")
