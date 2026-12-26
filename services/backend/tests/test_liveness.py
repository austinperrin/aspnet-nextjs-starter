"""Exercise the independently running API over loopback HTTP."""

import json
import os
from pathlib import Path
import socket
import subprocess
import time
import unittest
from urllib.error import HTTPError, URLError
from urllib.request import urlopen


BACKEND = Path(__file__).resolve().parents[1]


class LivenessTests(unittest.TestCase):
  @classmethod
  def setUpClass(cls):
    with socket.socket() as listener:
      listener.bind(('127.0.0.1', 0))
      port = listener.getsockname()[1]
    cls.base_url = f'http://127.0.0.1:{port}'
    environment = os.environ.copy()
    environment['ASPNETCORE_URLS'] = cls.base_url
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

  def test_liveness_returns_json_status(self):
    with urlopen(f'{self.base_url}/api/health/live/', timeout=2) as response:
      self.assertEqual(response.status, 200)
      self.assertEqual(response.headers.get_content_type(), 'application/json')
      self.assertEqual(json.load(response), {'status': 'ok'})

  def test_unknown_route_is_not_found(self):
    with self.assertRaises(HTTPError) as error:
      urlopen(f'{self.base_url}/api/unknown', timeout=2)
    self.assertEqual(error.exception.code, 404)


if __name__ == '__main__':
  unittest.main()
