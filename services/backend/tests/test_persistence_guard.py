"""Verify database checks reject unsafe or missing destinations before connecting."""

import os
from pathlib import Path
import subprocess
import unittest


BACKEND = Path(__file__).resolve().parents[1]
PROJECT = 'tests/Backend.PersistenceChecks/Backend.PersistenceChecks.csproj'


class PersistenceGuardTests(unittest.TestCase):
  def run_checks(self, connection, *arguments):
    environment = os.environ.copy()
    environment.pop('BACKEND_TEST_CONNECTION', None)
    environment.pop('BACKEND_TEST_KEYRING_DIRECTORY', None)
    environment.pop('BACKEND_TEST_KEYRING_GUARD', None)
    if connection is not None:
      environment['BACKEND_TEST_CONNECTION'] = connection
    return subprocess.run(
      ['dotnet', 'run', '--project', PROJECT, '--no-build', '--no-restore', '--', *arguments],
      cwd=BACKEND, env=environment, capture_output=True, text=True, timeout=30,
    )

  def test_missing_connection_is_rejected(self):
    result = self.run_checks(None)
    self.assertNotEqual(result.returncode, 0)
    self.assertIn('Set BACKEND_TEST_CONNECTION', result.stderr)

  def test_non_test_database_is_rejected_before_connecting(self):
    result = self.run_checks('Host=invalid;Database=production;Username=unused')
    self.assertNotEqual(result.returncode, 0)
    self.assertIn('database name must start with backend_test_', result.stderr)

  def test_test_database_prefix_requires_a_suffix(self):
    result = self.run_checks('Host=invalid;Database=backend_test_;Username=unused')
    self.assertNotEqual(result.returncode, 0)
    self.assertIn('database name must start with backend_test_', result.stderr)

  def test_child_without_live_parent_guard_fails_before_connecting(self):
    result = self.run_checks('Host=invalid;Database=backend_test_unused;Username=unused',
                             '--key-ring-child', 'write-new')
    self.assertNotEqual(result.returncode, 0)
    self.assertNotIn('NpgsqlException', result.stderr)


if __name__ == '__main__':
  unittest.main()
