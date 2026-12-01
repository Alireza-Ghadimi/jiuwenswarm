"""Expose the same Magento origin to each browser, forwarding only to its own replica."""
import http.client
import threading
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit


@contextmanager
def storefront_proxy(origin, target_port):
    canonical = urlsplit(origin)
    excluded = {"connection", "proxy-connection", "keep-alive", "transfer-encoding", "upgrade",
                "te", "trailer", "proxy-authenticate", "proxy-authorization"}
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def forward(self):
            url = urlsplit(self.path)
            if (url.netloc != canonical.netloc or url.scheme != "http"
                    or self.headers.get("Host") != canonical.netloc):
                self.send_error(403)
                return
            connection = http.client.HTTPConnection("127.0.0.1", target_port, timeout=420)
            try:
                body = self.rfile.read(int(self.headers.get("Content-Length", 0)))
                headers = {k:v for k,v in self.headers.items() if k.lower() not in excluded}
                path = url.path or "/"
                if url.query:
                    path += "?" + url.query
                connection.request(self.command, path, body=body or None, headers=headers)
                response = connection.getresponse()
                payload = response.read()
                self.send_response_only(response.status, response.reason)
                for k,v in response.getheaders():
                    if k.lower() not in excluded | {"content-length"}:
                        self.send_header(k, v)
                self.send_header("Content-Length", str(len(payload)))
                self.send_header("X-Experiment-Replica", str(target_port))
                self.end_headers()
                self.wfile.write(payload)
            except (BrokenPipeError, ConnectionResetError):
                pass
            except (OSError, http.client.HTTPException):
                self.send_error(502, "Storefront replica unavailable")
            finally:
                connection.close()

        do_GET = do_HEAD = do_POST = do_PUT = do_DELETE = do_OPTIONS = forward

    class Server(ThreadingHTTPServer):
        request_queue_size = 128

    with Server(("127.0.0.1",0),Handler) as server:
        thread = threading.Thread(target=server.serve_forever,daemon=True)
        thread.start()
        try:
            yield {"server":f"http://127.0.0.1:{server.server_port}","bypass":"<-loopback>"}
        finally:
            server.shutdown()
            thread.join()
