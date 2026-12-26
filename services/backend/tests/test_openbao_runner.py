"""Exercise agent supervision without real credentials or manager access."""

import os
from pathlib import Path
import signal
import subprocess
import sys
import tempfile
import unittest


RUNNER = Path(__file__).resolve().parents[1] / 'openbao' / 'run-with-agent.py'


class OpenBaoRunnerTests(unittest.TestCase):
  def setUp(self):
    self.temporary = tempfile.TemporaryDirectory(prefix='openbao-runner-test-')
    self.root = Path(self.temporary.name).resolve()
    self.role = self.root / 'role-id'
    self.secret = self.root / 'secret-id'
    self.role.write_text('synthetic-role', encoding='utf-8')
    self.secret.write_text('synthetic-secret', encoding='utf-8')
    self.role.chmod(0o600)
    self.secret.chmod(0o600)
    self.fake = self.root / 'bao'
    self.fake.write_text('''#!/usr/bin/env python3
import json, os, re, sys, time
if any(name in os.environ for name in ('BAO_SKIP_VERIFY', 'VAULT_SKIP_VERIFY', 'BAO_ADDR', 'VAULT_ADDR')):
  sys.exit(2)
if os.environ.get('FAKE_AGENT_FAIL'):
  sys.exit(1)
config = next(item.split('=', 1)[1] for item in sys.argv if item.startswith('-config='))
text = open(config, encoding='utf-8').read()
match = re.search(r'^  destination = (.*)$', text, re.MULTILINE)
destination = json.loads(match.group(1))
fd = os.open(destination, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
os.write(fd, b'{}')
os.close(fd)
if os.environ.get('FAKE_AGENT_DIE'):
  time.sleep(.5)
  sys.exit(1)
while True:
  time.sleep(1)
''', encoding='utf-8')
    self.fake.chmod(0o700)

  def tearDown(self):
    self.temporary.cleanup()

  def invoke(self, command, extra_env=None):
    environment = os.environ.copy()
    environment['PATH'] = str(self.root) + os.pathsep + environment.get('PATH', '')
    environment['TMPDIR'] = str(self.root)
    environment.update(extra_env or {})
    return subprocess.run(
      [sys.executable, str(RUNNER), '--address', 'https://example.invalid',
       '--role-id-file', str(self.role), '--secret-id-file', str(self.secret),
       '--timeout', '3', '--', *command], env=environment,
      capture_output=True, text=True, timeout=15,
    )

  def test_child_receives_private_file_and_directory_is_removed(self):
    marker = self.root / 'observed-path'
    child = ('import os,pathlib,sys; p=pathlib.Path(os.environ["BACKEND_RUNTIME_FILE"]); '
             'assert p.read_text()=="{}"; pathlib.Path(sys.argv[1]).write_text(str(p)); sys.exit(7)')
    result = self.invoke([sys.executable, '-c', child, str(marker)],
                         {'BAO_SKIP_VERIFY': 'true', 'VAULT_SKIP_VERIFY': 'true',
                          'BAO_ADDR': 'http://incorrect.invalid'})
    self.assertEqual(result.returncode, 7, result.stderr)
    self.assertFalse(Path(marker.read_text(encoding='utf-8')).exists())
    self.assertEqual(list(self.root.glob('backend-openbao-*')), [])
    self.assertNotIn('synthetic-secret', result.stderr + result.stdout)

  def test_agent_failure_does_not_start_child(self):
    marker = self.root / 'should-not-exist'
    result = self.invoke([sys.executable, '-c', 'import pathlib,sys; pathlib.Path(sys.argv[1]).touch()', str(marker)],
                         {'FAKE_AGENT_FAIL': '1'})
    self.assertNotEqual(result.returncode, 0)
    self.assertFalse(marker.exists())
    self.assertEqual(list(self.root.glob('backend-openbao-*')), [])

  def test_public_bootstrap_file_is_rejected(self):
    self.secret.chmod(0o644)
    result = self.invoke([sys.executable, '-c', 'pass'])
    self.assertNotEqual(result.returncode, 0)
    self.assertIn('private', result.stderr)
    self.assertNotIn('synthetic-secret', result.stderr + result.stdout)

  def test_agent_exit_stops_the_command_and_removes_configuration(self):
    marker = self.root / 'child-started'
    child = ('import pathlib,sys,time; pathlib.Path(sys.argv[1]).touch(); time.sleep(20)')
    result = self.invoke([sys.executable, '-c', child, str(marker)], {'FAKE_AGENT_DIE': '1'})
    self.assertNotEqual(result.returncode, 0)
    self.assertTrue(marker.exists())
    self.assertIn('Agent exited', result.stderr)
    self.assertEqual(list(self.root.glob('backend-openbao-*')), [])

  def test_termination_cleans_runtime_directory(self):
    marker = self.root / 'child-started'
    environment = os.environ.copy()
    environment['PATH'] = str(self.root) + os.pathsep + environment.get('PATH', '')
    environment['TMPDIR'] = str(self.root)
    child = 'import pathlib,sys,time; pathlib.Path(sys.argv[1]).touch(); time.sleep(20)'
    process = subprocess.Popen(
      [sys.executable, str(RUNNER), '--address', 'https://example.invalid',
       '--role-id-file', str(self.role), '--secret-id-file', str(self.secret), '--timeout', '3',
       '--', sys.executable, '-c', child, str(marker)], env=environment,
      stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )
    try:
      import time
      deadline = time.monotonic() + 5
      while not marker.exists() and process.poll() is None and time.monotonic() < deadline:
        time.sleep(0.05)
      self.assertTrue(marker.exists(), 'The synthetic child did not start.')
      process.send_signal(signal.SIGTERM)
      self.assertNotEqual(process.wait(timeout=10), 0)
      self.assertEqual(list(self.root.glob('backend-openbao-*')), [])
    finally:
      if process.poll() is None:
        process.kill()
        process.wait()


if __name__ == '__main__':
  unittest.main()
