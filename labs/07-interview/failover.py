"""Deux origines et une façade HTTP sur des ports éphémères de loopback, sans DNS."""
import contextlib
import http.client
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import threading
import json


def get(port, path):
    conn = http.client.HTTPConnection('127.0.0.1', port, timeout=2)
    try:
        conn.request('GET', path)
        response = conn.getresponse()
        return response.status, response.read().decode()
    except OSError:
        return 503, 'unreachable'
    finally:
        conn.close()


@contextlib.contextmanager
def serve(resolve):
    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            code, text = resolve(self.path)
            self.send_response(code)
            self.end_headers()
            self.wfile.write(text.encode())

        def log_message(self, *args):
            pass

    with ThreadingHTTPServer(('127.0.0.1', 0), Handler) as server:
        t = threading.Thread(target=server.serve_forever, kwargs={'poll_interval': .02}, daemon=True)
        t.start()
        try:
            yield server.server_port
        finally:
            server.shutdown()
            t.join(timeout=2)


def experiment():
    available = {'A': True, 'B': True}

    def region(name):
        return lambda _: (200, name) if available[name] else (503, 'modèle indisponible')

    with serve(region('A')) as a, serve(region('B')) as b:
        def route(path):
            for origin in (a, b):
                if get(origin, '/ready')[0] == 200:
                    return get(origin, path)
            return 503, 'aucune origine prête'

        with serve(route) as entry:
            observations = []
            for state in [(True, True), (False, True), (False, False), (True, True)]:
                available['A'], available['B'] = state
                observations.append(get(entry, '/chat'))
            return observations


if __name__ == '__main__':
    result = experiment()
    print(json.dumps(result, ensure_ascii=False))
    if result != [(200, 'A'), (200, 'B'), (503, 'aucune origine prête'), (200, 'A')]:
        raise SystemExit('FAILED')
