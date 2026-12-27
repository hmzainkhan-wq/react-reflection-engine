from http.server import ThreadingHTTPServer
from pathlib import Path
from api.run import handler


class Local(handler):
    def do_GET(self):
        if self.path == '/':
            data = Path('public/index.html').read_bytes()
            self.send_response(200)
            self.send_header('Content-Type', 'text/html; charset=utf-8')
            self.end_headers()
            self.wfile.write(data)
        elif self.path == '/api/run':
            super().do_GET()
        else:
            self.send_error(404)


if __name__ == '__main__':
    print('Open http://127.0.0.1:8000')
    ThreadingHTTPServer(('127.0.0.1', 8000), Local).serve_forever()
