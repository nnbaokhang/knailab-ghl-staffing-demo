"""HTTP interface for the synthetic CRM demonstration."""
from collections import defaultdict, deque
from hmac import compare_digest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Lock
from time import monotonic
import base64
import ipaddress
import json
import os

from crm import CRM

crm = CRM(os.environ.get('DEMO_DB', 'demo.db'))
_rate = defaultdict(deque)
_rate_lock = Lock()


def allowed_request(key):
    limit = int(os.environ.get('DEMO_RATE_LIMIT', '60'))
    now = monotonic()
    with _rate_lock:
        hits = _rate[key]
        while hits and now - hits[0] >= 60:
            hits.popleft()
        if len(hits) >= limit:
            return False
        hits.append(now)
        return True


class Handler(BaseHTTPRequestHandler):
    def rate_key(self):
        if os.environ.get('DEMO_TRUST_PROXY') == 'true':
            forwarded = self.headers.get('X-Forwarded-For', '').split(',')[0].strip()
            try:
                return str(ipaddress.ip_address(forwarded))
            except ValueError:
                pass
        return self.client_address[0]

    def reply(self, status, obj, headers=None):
        data = json.dumps(obj).encode()
        self.send_response(status)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Content-Length', str(len(data)))
        for key, value in (headers or {}).items():
            self.send_header(key, value)
        self.end_headers()
        self.wfile.write(data)

    def authorize(self):
        if not allowed_request(self.rate_key()):
            self.reply(429, {'error': 'Rate limit exceeded'}, {'Retry-After': '60'})
            return False
        password = os.environ.get('DEMO_PASSWORD', '')
        if password:
            expected = 'Basic ' + base64.b64encode(
                (os.environ.get('DEMO_USER', 'demo') + ':' + password).encode()
            ).decode()
            if not compare_digest(self.headers.get('Authorization', ''), expected):
                self.reply(401, {'error': 'Authentication required'},
                           {'WWW-Authenticate': 'Basic realm="Staffing demo"'})
                return False
        return True

    def do_GET(self):
        if not self.authorize():
            return
        if self.path == '/':
            data = Path(__file__).with_name('index.html').read_bytes()
            self.send_response(200)
            self.send_header('Content-Type', 'text/html; charset=utf-8')
            self.send_header('Content-Length', str(len(data)))
            self.end_headers()
            self.wfile.write(data)
        elif self.path == '/api/state':
            self.reply(200, crm.snapshot())
        else:
            self.reply(404, {'error': 'Not found'})

    def do_POST(self):
        if not self.authorize():
            return
        origin = self.headers.get('Origin')
        allowed = {'http://127.0.0.1:8080', 'http://localhost:8080'}
        if os.environ.get('DEMO_ORIGIN'):
            allowed.add(os.environ['DEMO_ORIGIN'].rstrip('/'))
        if origin not in (None, *allowed):
            return self.reply(403, {'error': 'Origin rejected'})
        try:
            n = int(self.headers.get('Content-Length', '0'))
            if n < 0 or n > 1000000:
                return self.reply(413, {'error': 'Invalid body size'})
            p = json.loads(self.rfile.read(n))
            if self.path == '/api/event':
                result = crm.event(p)
            elif self.path == '/api/import':
                result = crm.import_csv(p['csv'], p.get('commit') is True)
            elif self.path == '/api/mode':
                crm.mode(p['mode'])
                result = {'ok': True}
            else:
                return self.reply(404, {'error': 'Not found'})
            self.reply(200, result)
        except (ValueError, KeyError, TypeError) as error:
            self.reply(400, {'error': str(error)})


if __name__ == '__main__':
    host = os.environ.get('DEMO_HOST', '127.0.0.1')
    if host not in ('127.0.0.1', 'localhost', '::1') and not os.environ.get('DEMO_PASSWORD'):
        raise SystemExit('DEMO_PASSWORD is required for network listening')
    port = int(os.environ.get('DEMO_PORT', '8080'))
    ThreadingHTTPServer((host, port), Handler).serve_forever()
