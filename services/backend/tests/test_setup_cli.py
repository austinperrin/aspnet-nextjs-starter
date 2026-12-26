"""Check setup command failures without provisioning external resources."""

import os
from pathlib import Path
import subprocess
import unittest


BACKEND = Path(__file__).resolve().parents[1]


class SetupCommandTests(unittest.TestCase):
  def run_setup(self, *arguments):
    environment = os.environ.copy()
    environment.pop('BACKEND_RUNTIME_FILE', None)
    return subprocess.run(
      ['dotnet', 'run', '--project', 'Backend.Api/Backend.Api.csproj',
       '--no-build', '--no-restore', '--no-launch-profile', '--', 'setup', *arguments],
      cwd=BACKEND, env=environment, capture_output=True, text=True, timeout=20,
    )

  def test_missing_runtime_file_fails_safely(self):
    result = self.run_setup('migrate')
    self.assertNotEqual(result.returncode, 0)
    self.assertIn('Setup failed.', result.stderr)
    self.assertEqual(result.stdout, '')

  def test_unknown_action_rejects_arguments_without_echoing_them(self):
    result = self.run_setup('unknown', 'synthetic-sensitive-value')
    self.assertNotEqual(result.returncode, 0)
    self.assertIn('Usage:', result.stderr)
    self.assertNotIn('synthetic-sensitive-value', result.stderr + result.stdout)


if __name__ == '__main__':
  unittest.main()
