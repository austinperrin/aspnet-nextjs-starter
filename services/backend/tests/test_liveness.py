"""Exercise the independently running API over loopback HTTP."""

import json
import base64
import os
from pathlib import Path
import socket
import subprocess
import sys
import tempfile
import time
import unittest
from urllib.error import HTTPError, URLError
from urllib.request import urlopen


BACKEND = Path(__file__).resolve().parents[1]


class LivenessTests(unittest.TestCase):
  @classmethod
  def setUpClass(cls):
    temporary_root = '/private/tmp' if sys.platform == 'darwin' else '/tmp'
    cls.temporary = tempfile.TemporaryDirectory(prefix='backend-runtime-test-', dir=temporary_root)
    directory = Path(cls.temporary.name)
    key, certificate, bundle = (directory / 'key.pem', directory / 'cert.pem', directory / 'bundle.pfx')
    try:
      subprocess.run(['openssl', 'req', '-x509', '-newkey', 'rsa:2048', '-nodes',
                      '-keyout', str(key), '-out', str(certificate), '-days', '1',
                      '-subj', '/CN=synthetic-test'], check=True, stdout=subprocess.DEVNULL,
                     stderr=subprocess.DEVNULL, timeout=20)
      subprocess.run(['openssl', 'pkcs12', '-export', '-inkey', str(key), '-in', str(certificate),
                      '-out', str(bundle), '-passout', 'pass:'], check=True,
                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=20)
    except BaseException:
      cls.temporary.cleanup()
      raise
    with socket.socket() as unused_database:
      unused_database.bind(('127.0.0.1', 0))
      database_port = unused_database.getsockname()[1]
    runtime = directory / 'runtime.json'
    runtime.write_text(json.dumps({
      'databaseConnection': f'Host=127.0.0.1;Port={database_port};Database=backend_test_unavailable;Username=disposable;Timeout=1',
      'protectionApplication': 'synthetic-test',
      'protectionCertificatePfx': base64.b64encode(bundle.read_bytes()).decode('ascii'),
      'protectionCertificatePassword': '',
    }), encoding='utf-8')
    runtime.chmod(0o600)
    with socket.socket() as listener:
      listener.bind(('127.0.0.1', 0))
      port = listener.getsockname()[1]
    cls.base_url = f'http://127.0.0.1:{port}'
    environment = os.environ.copy()
    environment['ASPNETCORE_URLS'] = cls.base_url
    environment['BACKEND_RUNTIME_FILE'] = str(runtime)
    cls.process = subprocess.Popen(
      ['dotnet', 'run', '--project', 'Backend.Api/Backend.Api.csproj',
       '--no-build', '--no-restore', '--no-launch-profile'],
      cwd=BACKEND, env=environment, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )
    try:
      deadline = time.monotonic() + 20
      while time.monotonic() < deadline:
        if cls.process.poll() is not None:
          raise RuntimeError('The API process exited before becoming available.')
        try:
          with urlopen(f'{cls.base_url}/api/health/live/', timeout=1):
            return
        except URLError:
          time.sleep(0.1)
      raise TimeoutError('The API did not start within 20 seconds.')
    except BaseException:
      cls.stop_process()
      cls.temporary.cleanup()
      raise

  @classmethod
  def stop_process(cls):
    cls.process.terminate()
    try:
      cls.process.wait(timeout=5)
    except subprocess.TimeoutExpired:
      cls.process.kill()
      cls.process.wait(timeout=5)

  @classmethod
  def tearDownClass(cls):
    cls.stop_process()
    cls.temporary.cleanup()

  def test_liveness_returns_json_status(self):
    with urlopen(f'{self.base_url}/api/health/live/', timeout=2) as response:
      self.assertEqual(response.status, 200)
      self.assertEqual(response.headers.get_content_type(), 'application/json')
      self.assertEqual(json.load(response), {'status': 'ok'})

  def test_api_is_unavailable_when_database_is_down(self):
    with self.assertRaises(HTTPError) as error:
      urlopen(f'{self.base_url}/api/unknown', timeout=2)
    self.assertEqual(error.exception.code, 503)
    self.assertEqual(json.load(error.exception), {'status': 'unavailable'})

  def test_unknown_non_api_route_is_not_found(self):
    with self.assertRaises(HTTPError) as error:
      urlopen(f'{self.base_url}/unknown', timeout=2)
    self.assertEqual(error.exception.code, 404)

  def test_startup_requires_runtime_configuration(self):
    environment = os.environ.copy()
    environment.pop('BACKEND_RUNTIME_FILE', None)
    result = subprocess.run(
      ['dotnet', 'run', '--project', 'Backend.Api/Backend.Api.csproj',
       '--no-build', '--no-restore', '--no-launch-profile'], cwd=BACKEND,
      env=environment, capture_output=True, text=True, timeout=20,
    )
    self.assertNotEqual(result.returncode, 0)
    self.assertIn('Startup failed.', result.stderr)


if __name__ == '__main__':
  unittest.main()
