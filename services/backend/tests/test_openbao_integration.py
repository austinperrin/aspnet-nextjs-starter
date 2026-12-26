"""Optional end-to-end check using an isolated, TLS-enabled OpenBao dev server."""

import base64
import json
import os
from pathlib import Path
import socket
import ssl
import subprocess
import sys
import tempfile
import time
import unittest
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


BACKEND = Path(__file__).resolve().parents[1]
RUNNER = BACKEND / 'openbao' / 'run-with-agent.py'
BAO = os.environ.get('BACKEND_OPENBAO_TEST_BINARY')


@unittest.skipUnless(BAO, 'Set BACKEND_OPENBAO_TEST_BINARY to run the isolated OpenBao integration test.')
class OpenBaoIntegrationTests(unittest.TestCase):
  def test_scoped_delivery_to_api_and_cleanup(self):
    temporary_root = '/private/tmp' if sys.platform == 'darwin' else '/tmp'
    with tempfile.TemporaryDirectory(prefix='openbao-integration-', dir=temporary_root) as location:
      root = Path(location).resolve()
      with socket.socket() as listener:
        listener.bind(('127.0.0.1', 0))
        port = listener.getsockname()[1]
      address = f'https://127.0.0.1:{port}'
      token = 'synthetic-dev-root-token'
      environment = os.environ.copy()
      for key in ('BAO_TOKEN', 'VAULT_TOKEN', 'BAO_ADDR', 'VAULT_ADDR'):
        environment.pop(key, None)
      server = subprocess.Popen(
        [BAO, 'server', '-dev', '-dev-tls', '-dev-no-store-token',
         f'-dev-root-token-id={token}', f'-dev-tls-cert-dir={root}',
         f'-dev-listen-address=127.0.0.1:{port}'],
        env=environment, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
      )
      try:
        ca = root / 'vault-ca.pem'
        deadline = time.monotonic() + 20
        while time.monotonic() < deadline and not ca.exists() and server.poll() is None:
          time.sleep(0.1)
        self.assertTrue(ca.exists(), 'Synthetic OpenBao TLS setup did not start.')
        context = ssl.create_default_context(cafile=str(ca))

        def request(path, data=None, authorization=token, method=None):
          headers = {'X-Vault-Token': authorization} if authorization else {}
          payload = json.dumps(data).encode() if data is not None else None
          if payload is not None:
            headers['Content-Type'] = 'application/json'
          req = Request(address + '/v1/' + path, data=payload, headers=headers, method=method)
          with urlopen(req, context=context, timeout=3) as response:
            body = response.read()
            return json.loads(body) if body else None

        while time.monotonic() < deadline:
          try:
            request('sys/health', authorization=None)
            break
          except (URLError, TimeoutError):
            time.sleep(0.1)
        else:
          self.fail('Synthetic OpenBao did not become ready.')

        subprocess.run(['openssl', 'req', '-x509', '-newkey', 'rsa:2048', '-nodes',
                        '-keyout', str(root / 'key.pem'), '-out', str(root / 'cert.pem'),
                        '-days', '1', '-subj', '/CN=synthetic-integration'], check=True,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=20)
        subprocess.run(['openssl', 'pkcs12', '-export', '-inkey', str(root / 'key.pem'),
                        '-in', str(root / 'cert.pem'), '-out', str(root / 'bundle.pfx'),
                        '-passout', 'pass:'], check=True, stdout=subprocess.DEVNULL,
                       stderr=subprocess.DEVNULL, timeout=20)
        with socket.socket() as database:
          database.bind(('127.0.0.1', 0))
          database_port = database.getsockname()[1]
        values = {
          'databaseConnection': f'Host=127.0.0.1;Port={database_port};Database=backend_test_unavailable;Username=synthetic;Timeout=1',
          'protectionApplication': 'synthetic-integration',
          'protectionCertificatePfx': base64.b64encode((root / 'bundle.pfx').read_bytes()).decode(),
          'protectionCertificatePassword': '',
        }
        request('sys/mounts/app', {'type': 'kv', 'options': {'version': '2'}})
        request('app/data/backend', {'data': values})
        request('app/data/other', {'data': {'value': 'synthetic-unrelated'}})
        request('sys/policies/acl/backend-test',
                {'policy': 'path "app/data/backend" { capabilities = ["read"] }'}, method='PUT')
        request('sys/auth/approle', {'type': 'approle'})
        request('auth/approle/role/backend-test', {'token_policies': ['backend-test'], 'token_ttl': '5m'})
        role_id = request('auth/approle/role/backend-test/role-id')['data']['role_id']
        access_secret = request('auth/approle/role/backend-test/secret-id', {})['data']['secret_id']
        limited = request('auth/approle/login', {'role_id': role_id, 'secret_id': access_secret},
                          authorization=None)['auth']['client_token']
        with self.assertRaises(HTTPError) as denied:
          request('app/data/other', authorization=limited)
        self.assertEqual(denied.exception.code, 403)

        secret_id = request('auth/approle/role/backend-test/secret-id', {})['data']['secret_id']
        role_file, secret_file = root / 'role-id', root / 'secret-id'
        for path, value in ((role_file, role_id), (secret_file, secret_id)):
          fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
          with os.fdopen(fd, 'w', encoding='utf-8') as output:
            output.write(value)
        marker = root / 'rendered-path'
        child = '''
import json, os, pathlib, socket, subprocess, sys, time
from urllib.request import urlopen
p = pathlib.Path(os.environ['BACKEND_RUNTIME_FILE'])
assert json.loads(p.read_text())['protectionApplication'] == 'synthetic-integration'
pathlib.Path(sys.argv[2]).write_text(str(p))
with socket.socket() as listener:
  listener.bind(('127.0.0.1', 0)); port = listener.getsockname()[1]
env = os.environ.copy(); env['ASPNETCORE_URLS'] = f'http://127.0.0.1:{port}'
api = subprocess.Popen(['dotnet', 'run', '--project', 'Backend.Api/Backend.Api.csproj',
  '--no-build', '--no-restore', '--no-launch-profile'], cwd=sys.argv[1], env=env,
  stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
try:
  deadline = time.monotonic() + 20
  while time.monotonic() < deadline:
    if api.poll() is not None: raise RuntimeError('API exited before liveness')
    try:
      with urlopen(f'http://127.0.0.1:{port}/api/health/live/', timeout=1) as response:
        assert json.load(response) == {'status': 'ok'}
      break
    except OSError: time.sleep(.1)
  else: raise RuntimeError('API did not start')
finally:
  api.terminate()
  try: api.wait(timeout=5)
  except subprocess.TimeoutExpired: api.kill(); api.wait()
'''
        environment['PATH'] = str(Path(BAO).resolve().parent) + os.pathsep + environment.get('PATH', '')
        environment['TMPDIR'] = str(root)
        completed = subprocess.run(
          [sys.executable, str(RUNNER), '--address', address, '--ca-cert', str(ca),
           '--role-id-file', str(role_file), '--secret-id-file', str(secret_file),
           '--timeout', '15', '--', sys.executable, '-c', child, str(BACKEND), str(marker)],
          env=environment, capture_output=True, text=True, timeout=45,
        )
        self.assertEqual(completed.returncode, 0, completed.stderr)
        self.assertFalse(secret_file.exists(), 'Agent did not consume the synthetic secret ID file.')
        self.assertTrue(marker.exists(), 'The API command did not receive the rendered file.')
        self.assertFalse(Path(marker.read_text(encoding='utf-8')).exists())
        self.assertEqual(list(root.glob('backend-openbao-*')), [])

        request('auth/approle/role/backend-denied', {'token_policies': ['default'], 'token_ttl': '5m'})
        denied_role = request('auth/approle/role/backend-denied/role-id')['data']['role_id']
        denied_secret = request('auth/approle/role/backend-denied/secret-id', {})['data']['secret_id']
        role_file.write_text(denied_role, encoding='utf-8')
        fd = os.open(secret_file, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(fd, 'w', encoding='utf-8') as output:
          output.write(denied_secret)
        denied_marker = root / 'denied-child'
        denied_run = subprocess.run(
          [sys.executable, str(RUNNER), '--address', address, '--ca-cert', str(ca),
           '--role-id-file', str(role_file), '--secret-id-file', str(secret_file), '--timeout', '3',
           '--', sys.executable, '-c', 'import pathlib,sys; pathlib.Path(sys.argv[1]).touch()', str(denied_marker)],
          env=environment, capture_output=True, text=True, timeout=15,
        )
        self.assertNotEqual(denied_run.returncode, 0)
        self.assertFalse(denied_marker.exists(), 'Denied manager access must not start the child.')
        self.assertEqual(list(root.glob('backend-openbao-*')), [])
      finally:
        server.terminate()
        try:
          server.wait(timeout=5)
        except subprocess.TimeoutExpired:
          server.kill()
          server.wait()


if __name__ == '__main__':
  unittest.main()
