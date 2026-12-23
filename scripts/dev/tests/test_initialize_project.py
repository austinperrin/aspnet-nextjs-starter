"""Exercise one-time project setup in disposable Git repositories."""

from datetime import datetime
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from zoneinfo import ZoneInfo


SOURCE = Path(__file__).resolve().parents[3]


class ProjectInitializationTests(unittest.TestCase):
  def setUp(self):
    self.directory = tempfile.TemporaryDirectory(prefix='project-initialization-test-')
    self.addCleanup(self.directory.cleanup)
    self.root = Path(self.directory.name) / 'project'
    self.root.mkdir()
    names = subprocess.check_output(
      ['git', 'ls-files', '--cached', '--others', '--exclude-standard', '-z'], cwd=SOURCE)
    for raw_name in names.split(b'\0'):
      if not raw_name:
        continue
      name = raw_name.decode('utf-8')
      source = SOURCE / name
      if source.is_file():
        target = self.root / name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, target)
    for name in ('scripts/dev/initialize-project.py',
                 'scripts/dev/tests/test_initialize_project.py'):
      target = self.root / name
      target.parent.mkdir(parents=True, exist_ok=True)
      shutil.copy2(SOURCE / name, target)
    # Exercise the scaffold initializer against its original input state even
    # after this repository has initialized its own identity and ownership.
    chooser = self.root / '.github/ISSUE_TEMPLATE/config.yml'
    chooser.write_text(chooser.read_text().replace(
      'https://github.com/austinperrin/aspnet-nextjs-starter/security/policy',
      'https://github.com/austinperrin/scaffolding/security/policy'))
    (self.root / '.github/CODEOWNERS').write_text(
      '# Example owner\n# * @your-maintainer\n')
    self.git('init', '-q', '-b', 'main')
    self.git('config', 'user.name', 'Fixture Maintainer')
    self.git('config', 'user.email', 'fixture@example.test')
    self.git('add', '.')
    self.git('commit', '-qm', 'test: create project fixture')
    self.git('remote', 'add', 'origin', 'https://github.com/example/project.git')

  def git(self, *arguments):
    return subprocess.run(['git', *arguments], cwd=self.root,
                          capture_output=True, text=True, check=True)

  def helper(self, *arguments, check=True):
    return subprocess.run(
      [sys.executable, str(self.root / 'scripts/dev/initialize-project.py'), *arguments],
      cwd=self.root, capture_output=True, text=True, check=check)

  def configure(self, *arguments, check=True):
    return self.helper('configure', '--repository', 'example/project',
                       '--security-email', 'security@example.test',
                       '--conduct-email', 'conduct@example.test',
                       *arguments, check=check)

  def prepare_finish(self):
    self.configure('--apply')
    (self.root / 'README.md').write_text('# Example Project\n\nProject overview.\n')
    (self.root / '.github/CODEOWNERS').write_text(
      '# Project owners\n* @example\n/.github/CODEOWNERS @example\n')

  def test_preview_does_not_modify_source_files(self):
    result = self.configure()
    self.assertIn('Would update: .github/ISSUE_TEMPLATE/config.yml', result.stdout)
    self.assertEqual(self.git('status', '--porcelain').stdout, '')

  def test_apply_replaces_values_and_finish_removes_only_source_files(self):
    self.prepare_finish()
    self.assertIn('https://github.com/example/project/security/policy',
                  (self.root / '.github/ISSUE_TEMPLATE/config.yml').read_text())
    self.assertIn('../blob/HEAD/SECURITY.md',
                  (self.root / '.github/ISSUE_TEMPLATE/bug_report.yml').read_text())
    self.assertIn('../blob/HEAD/CONTRIBUTING.md',
                  (self.root / '.github/PULL_REQUEST_TEMPLATE.md').read_text())
    self.assertIn('security@example.test',
                  (self.root / 'SECURITY.md').read_text())
    self.assertIn('conduct@example.test',
                  (self.root / 'CODE_OF_CONDUCT.md').read_text())
    preview = self.helper('finish')
    self.assertIn('Would remove: docs/architecture/phase-6-verification.md', preview.stdout)
    self.assertIn('Milestone 0 actual start and end:', preview.stdout)
    self.assertTrue((self.root / 'docs/architecture/phase-6-verification.md').exists())
    date_before = datetime.now(ZoneInfo('America/Chicago')).date().isoformat()
    self.helper('finish', '--apply')
    date_after = datetime.now(ZoneInfo('America/Chicago')).date().isoformat()
    for name in ('docs/architecture/phase-6-verification.md',
                 'docs/runbooks/initialize-repository.md',
                 'scripts/dev/initialize-project.py',
                 'scripts/dev/tests/test_initialize_project.py'):
      self.assertFalse((self.root / name).exists())
    self.assertTrue((self.root / 'docs/adr/template.md').exists())
    self.assertTrue((self.root / 'docs/runbooks/template.md').exists())
    milestone = (self.root / 'docs/roadmap/milestone-0-repository-scaffolding.md').read_text()
    self.assertIn('This milestone records the completed repository baseline', milestone)
    self.assertIn('<span style="color: green;">Completed</span>', milestone)
    self.assertIn('[milestone planning template](milestone-template.md)', milestone)
    roadmap = (self.root / 'docs/roadmap/README.md').read_text()
    milestone_row = next(row for row in roadmap.splitlines()
                         if row.startswith('| [Milestone 0: Repository Scaffolding]'))
    cells = [cell.strip() for cell in milestone_row.strip('|').split('|')]
    self.assertEqual(cells[3], '5–9 weeks')
    self.assertEqual(cells[4:6], ['Not recorded', 'Not recorded'])
    self.assertIn(cells[6], (date_before, date_after))
    self.assertEqual(cells[7], cells[6])
    self.assertEqual(cells[8], 'Not measured')
    self.assertNotIn('|  | [Phase 0:', roadmap)
    self.assertNotIn('austinperrin/scaffolding', milestone)
    self.assertNotIn('austinperrin/base', milestone)
    self.assertNotIn('phase-6-verification.md', milestone)
    self.assertNotIn('PRs #', milestone)
    self.assertNotIn('foundation', (self.root / 'docs/runbooks/configure-github.md').read_text())
    for path in self.root.rglob('*.md'):
      if '.git' not in path.parts:
        content = path.read_text()
        self.assertNotIn('austinperrin/scaffolding', content, str(path))
        self.assertNotIn('austinperrin/base', content, str(path))
        self.assertNotIn('the foundation', content.lower(), str(path))

  def test_modified_removal_candidate_blocks_finish(self):
    self.prepare_finish()
    record = self.root / 'docs/architecture/phase-6-verification.md'
    record.write_text(record.read_text() + '\nProject note.\n')
    result = self.helper('finish', '--apply', check=False)
    self.assertNotEqual(result.returncode, 0)
    self.assertIn('modified', result.stderr)
    self.assertTrue(record.exists())

  def test_modified_milestone_blocks_replacement(self):
    self.prepare_finish()
    milestone = self.root / 'docs/roadmap/milestone-0-repository-scaffolding.md'
    milestone.write_text(milestone.read_text() + '\nProject note.\n')
    result = self.helper('finish', '--apply', check=False)
    self.assertNotEqual(result.returncode, 0)
    self.assertIn('modified', result.stderr)
    self.assertTrue((self.root / 'scripts/dev/initialize-project.py').exists())

  def test_source_remote_blocks_changes(self):
    for repository in ('austinperrin/base', 'austinperrin/scaffolding'):
      with self.subTest(repository=repository):
        self.git('remote', 'set-url', 'origin', f'https://github.com/{repository}.git')
        result = self.configure('--apply', check=False)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('foundation repository', result.stderr)
        self.assertEqual(self.git('status', '--porcelain').stdout, '')

  def test_retaining_source_contact_requires_explicit_flag(self):
    result = self.helper('configure', '--repository', 'example/project',
                         '--security-email', 'perrinaustin@gmail.com',
                         '--conduct-email', 'conduct@example.test',
                         '--apply', check=False)
    self.assertNotEqual(result.returncode, 0)
    self.assertIn('Use --retain-source-contact', result.stderr)
    self.assertEqual(self.git('status', '--porcelain').stdout, '')

  def test_any_owner_can_explicitly_keep_monitored_contacts(self):
    result = self.helper('configure', '--repository', 'example/project',
                         '--security-email', 'perrinaustin@gmail.com',
                         '--conduct-email', 'perrinaustin@gmail.com',
                         '--retain-source-contact', '--apply')
    self.assertIn('Setup changes applied', result.stdout)
    (self.root / 'README.md').write_text('# New Project\n\nProject overview.\n')
    (self.root / '.github/CODEOWNERS').write_text(
      '# Project owners\n* @example\n/.github/CODEOWNERS @example\n')
    refused = self.helper('finish', check=False)
    self.assertNotEqual(refused.returncode, 0)
    self.assertIn('Use --retain-source-contact', refused.stderr)
    preview = self.helper('finish', '--retain-source-contact')
    self.assertIn('Would remove: docs/runbooks/initialize-repository.md', preview.stdout)
    self.helper('finish', '--retain-source-contact', '--apply')
    self.assertIn('perrinaustin@gmail.com', (self.root / 'SECURITY.md').read_text())

  def test_same_owner_can_explicitly_keep_monitored_contact(self):
    self.git('remote', 'set-url', 'origin', 'https://github.com/austinperrin/new-project.git')
    preview = self.helper('configure', '--repository', 'austinperrin/new-project',
                          '--security-email', 'perrinaustin@gmail.com',
                          '--conduct-email', 'conduct@example.test',
                          '--retain-source-contact')
    self.assertNotIn('Would update: SECURITY.md', preview.stdout)
    result = self.helper('configure', '--repository', 'austinperrin/new-project',
                         '--security-email', 'perrinaustin@gmail.com',
                         '--conduct-email', 'conduct@example.test',
                         '--retain-source-contact', '--apply')
    self.assertIn('Setup changes applied', result.stdout)

  def test_unneeded_retain_contact_flag_is_rejected(self):
    result = self.configure('--retain-source-contact', check=False)
    self.assertNotEqual(result.returncode, 0)
    self.assertIn('requires a matching reporting address', result.stderr)
    self.assertEqual(self.git('status', '--porcelain').stdout, '')

  def test_starter_owner_can_be_explicitly_retained_or_replaced(self):
    owners = self.root / '.github/CODEOWNERS'
    owners.write_text('# Starter owners\n* @austinperrin\n/.github/CODEOWNERS @austinperrin\n')
    original = owners.read_text()
    refused = self.helper('owners', '--owner', '@AustinPerrin', check=False)
    self.assertNotEqual(refused.returncode, 0)
    self.assertIn('--retain-starter-owner', refused.stderr)
    retained = self.helper('owners', '--retain-starter-owner', '--apply')
    self.assertIn('Starter owner explicitly retained', retained.stdout)
    self.assertEqual(owners.read_text(), original)
    preview = self.helper('owners', '--owner', '@example/team')
    self.assertIn('Would update: .github/CODEOWNERS', preview.stdout)
    self.assertEqual(owners.read_text(), original)
    self.helper('owners', '--owner', '@example/team', '--apply')
    self.assertEqual(owners.read_text(),
                     '# Starter owners\n* @example/team\n/.github/CODEOWNERS @example/team\n')

  def test_owner_selection_rejects_invalid_or_changed_mappings(self):
    owners = self.root / '.github/CODEOWNERS'
    owners.write_text('* @austinperrin\n/.github/CODEOWNERS @austinperrin\n')
    for owner in ('example', '@example extra', '@example/team/other'):
      with self.subTest(owner=owner):
        result = self.helper('owners', '--owner', owner, '--apply', check=False)
        self.assertNotEqual(result.returncode, 0)
    owners.write_text('* @someone-else\n')
    result = self.helper('owners', '--retain-starter-owner', check=False)
    self.assertNotEqual(result.returncode, 0)
    self.assertIn('review ownership manually', result.stderr)
    self.assertEqual(owners.read_text(), '* @someone-else\n')

  def test_finish_requires_explicit_confirmation_of_active_starter_owner(self):
    self.prepare_finish()
    owners = self.root / '.github/CODEOWNERS'
    owners.write_text('* @AustinPerrin\n/.github/CODEOWNERS @austinperrin\n')
    refused = self.helper('finish', check=False)
    self.assertNotEqual(refused.returncode, 0)
    self.assertIn('--retain-starter-owner', refused.stderr)
    self.assertIn('Would remove:', self.helper('finish', '--retain-starter-owner').stdout)
    owners.write_text('# @austinperrin\n* @example\n')
    refused = self.helper('finish', '--retain-starter-owner', check=False)
    self.assertNotEqual(refused.returncode, 0)
    self.assertIn('requires an active starter owner mapping', refused.stderr)
    self.assertIn('Would remove:', self.helper('finish').stdout)

  def test_example_owners_block_finish(self):
    self.configure('--apply')
    (self.root / 'README.md').write_text('# Example Project\n')
    result = self.helper('finish', '--apply', check=False)
    self.assertNotEqual(result.returncode, 0)
    self.assertIn('CODEOWNERS', result.stderr)
    self.assertTrue((self.root / 'docs/architecture/phase-6-verification.md').exists())

  def test_wrong_destination_link_blocks_finish(self):
    self.prepare_finish()
    chooser = self.root / '.github/ISSUE_TEMPLATE/config.yml'
    chooser.write_text(chooser.read_text().replace('example/project', 'example/other'))
    result = self.helper('finish', '--apply', check=False)
    self.assertNotEqual(result.returncode, 0)
    self.assertIn('Confirm the new repository links', result.stderr)
    self.assertTrue((self.root / 'docs/architecture/phase-6-verification.md').exists())

  def test_failed_link_check_restores_all_cleanup_candidates(self):
    self.prepare_finish()
    (self.root / 'README.md').write_text('# Example Project\n\n[Missing](missing.md)\n')
    result = self.helper('finish', '--apply', check=False)
    self.assertNotEqual(result.returncode, 0)
    self.assertIn('check-links.sh failed', result.stderr)
    self.assertTrue((self.root / 'docs/architecture/phase-6-verification.md').exists())
    self.assertTrue((self.root / 'scripts/dev/initialize-project.py').exists())
    self.assertIn('initialize-repository.md',
                  (self.root / 'docs/runbooks/README.md').read_text())

  def test_unexpected_incoming_link_blocks_finish(self):
    self.prepare_finish()
    extra = self.root / 'docs' / 'project-note.md'
    extra.write_text('# Project Note\n\n[Setup](runbooks/initialize-repository.md)\n')
    result = self.helper('finish', '--apply', check=False)
    self.assertNotEqual(result.returncode, 0)
    self.assertIn('incoming initialization-runbook link', result.stderr)
    self.assertTrue((self.root / 'docs/runbooks/initialize-repository.md').exists())


if __name__ == '__main__':
  unittest.main()
