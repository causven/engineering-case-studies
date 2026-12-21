"""Loopback-only HTTP teaching lab, with intentionally defective fixtures."""
import json
import sqlite3
from contextlib import closing, contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread
from http.client import HTTPConnection, RemoteDisconnected

@contextmanager
def laboratory():
    with TemporaryDirectory() as directory:
        path = Path(directory) / 'stock.db'
        with closing(sqlite3.connect(path)) as db, db:
            db.execute('CREATE TABLE stock (qty INTEGER NOT NULL CHECK(qty >= 0))')
            db.execute('INSERT INTO stock VALUES (100)')
        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *args):
                pass
            def reply(self, status, data):
                body = json.dumps(data).encode()
                self.send_response(status)
                self.send_header('Content-Type', 'application/json')
                self.send_header('Content-Length', str(len(body)))
                self.end_headers()
                self.wfile.write(body)
            def do_POST(self):
                if self.path not in ('/normal', '/false-success', '/disconnect-before', '/disconnect-after'):
                    self.reply(404, {'error': 'unknown fixture'})
                    return
                if self.path in ('/normal', '/disconnect-after'):
                    with closing(sqlite3.connect(path)) as db, db:
                        updated = db.execute('UPDATE stock SET qty=qty-10 WHERE qty>=10').rowcount
                    if not updated:
                        self.reply(409, {'error': 'insufficient stock'})
                        return
                if self.path.startswith('/disconnect'):
                    self.close_connection = True
                    return
                self.reply(200, {'reserved': 10})
        server = ThreadingHTTPServer(('127.0.0.1', 0), Handler)
        worker = Thread(target=server.serve_forever)
        worker.start()
        try:
            yield server.server_port, path
        finally:
            server.shutdown()
            worker.join()
            server.server_close()

def observe(case):
    with laboratory() as (port, path):
        with closing(HTTPConnection('127.0.0.1', port, timeout=5)) as client:
            client.request('POST', '/' + case)
            try:
                response = client.getresponse()
                status, body = response.status, json.loads(response.read())
            except RemoteDisconnected:
                status, body = None, None
        with closing(sqlite3.connect(path)) as db:
            actual = db.execute('SELECT qty FROM stock').fetchone()[0]
        return {'case': case, 'http': status, 'body': body, 'actual': actual, 'expected': 90}

if __name__ == '__main__':
    print(json.dumps([observe(c) for c in ('normal','false-success','disconnect-before','disconnect-after')], indent=2))
