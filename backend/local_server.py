# FogRoute AI
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from .api import handler


class LocalHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        n = int(self.headers.get("Content-Length",0))
        if not 0 <= n <= 4096:
            return self.send_error(413)
        response = handler(dict(rawPath=self.path.split("?")[0],
                                 requestContext={"http":{"method":self.command}},
                                 body=self.rfile.read(n).decode(errors="replace")))
        body = response["body"].encode()
        self.send_response(response["statusCode"])
        for k,v in response["headers"].items():
            self.send_header(k,v)
        self.send_header("Content-Length",str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    do_POST = do_GET


if __name__ == "__main__":
    ThreadingHTTPServer(("127.0.0.1",8765), LocalHandler).serve_forever()
