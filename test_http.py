"""HTTP checks for the protected synthetic demo."""
import base64
import http.client
import json
import os
import socket
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path


class HTTPTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        with socket.socket() as listener:
            listener.bind(('127.0.0.1', 0))
            self.port = listener.getsockname()[1]
        env = os.environ.copy()
        env.update({
            'DEMO_DB': str(Path(self.temp.name) / 'test.db'),
            'DEMO_HOST': '127.0.0.1',
            'DEMO_PORT': str(self.port),
            'DEMO_USER': 'demo',
            'DEMO_PASSWORD': 'test-only-password',
            'DEMO_RATE_LIMIT': '3',
            'DEMO_ORIGIN': 'https://crm-demo.knailab.com',
            'DEMO_TRUST_PROXY': 'false',
        })
        self.server = subprocess.Popen(
            [sys.executable, 'app.py'], cwd=Path(__file__).parent, env=env,
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        )
        self.addCleanup(self.stop_server)
        for _ in range(50):
            if self.server.poll() is not None:
                self.fail('demo server exited during startup')
            try:
                with socket.create_connection(('127.0.0.1', self.port), timeout=0.1):
                    break
            except OSError:
                time.sleep(0.02)
        else:
            self.fail('demo server did not start')

    def stop_server(self):
        self.server.terminate()
        try:
            self.server.wait(timeout=3)
        except subprocess.TimeoutExpired:
            self.server.kill()
            self.server.wait(timeout=3)

    def request(self, method, path, body=None, headers=None):
        conn = http.client.HTTPConnection('127.0.0.1', self.port, timeout=3)
        conn.request(method, path, body=body, headers=headers or {})
        response = conn.getresponse()
        status, payload = response.status, response.read()
        conn.close()
        return status, json.loads(payload) if payload.startswith(b'{') else payload

    @staticmethod
    def auth(password='test-only-password'):
        token = base64.b64encode(('demo:' + password).encode()).decode()
        return {'Authorization': 'Basic ' + token}

    def test_password_protects_dashboard_and_api(self):
        self.assertEqual(self.request('GET', '/')[0], 401)
        self.assertEqual(self.request('GET', '/api/state')[0], 401)
        self.assertEqual(self.request('GET', '/api/state', headers=self.auth())[0], 200)

    def test_deployed_https_origin_is_accepted(self):
        data = json.dumps({'id': 'http-origin-test', 'kind': 'lead',
                           'data': {'email': 'synthetic@example.com'}})
        headers = {**self.auth(), 'Content-Type': 'application/json',
                   'Origin': 'https://crm-demo.knailab.com'}
        self.assertEqual(self.request('POST', '/api/event', data, headers)[0], 200)
        headers['Origin'] = 'https://other.example.com'
        self.assertEqual(self.request('POST', '/api/event', data, headers)[0], 403)

    def test_failed_logins_are_rate_limited(self):
        for _ in range(3):
            self.assertEqual(self.request('GET', '/', headers=self.auth('wrong'))[0], 401)
        self.assertEqual(self.request('GET', '/', headers=self.auth())[0], 429)


if __name__ == '__main__':
    unittest.main()
