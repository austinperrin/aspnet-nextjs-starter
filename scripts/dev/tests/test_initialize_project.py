"""Exercise project initialization in disposable Git repositories."""

from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest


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

  def prepare_finish(self, complete=True):
    self.configure('--apply')
    self.helper('owners', '--owner', '@example', '--apply')
    (self.root / 'README.md').write_text('# Example Project\n\nProject overview.\n')
    if complete:
      roadmap = self.root / 'docs/roadmap/README.md'
      rows = roadmap.read_text().splitlines(keepends=True)
      for index, row in enumerate(rows):
        if not (row.startswith('| [Milestone 0:') or
                ('milestone-1-aspnet-nextjs-starter/' in row and
                 (row.startswith('| [Milestone 1:') or row.startswith('|  | [Phase ')))):
          continue
        cells = [cell.strip() for cell in row.strip().strip('|').split('|')]
        cells[6] = '2026-12-23'
        cells[7] = '2026-12-23'
        cells[9] = '<span style="color: green;">Completed</span>'
        rows[index] = '| ' + ' | '.join(cells) + ' |\n'
      roadmap.write_text(''.join(rows))
      phases = self.root / 'docs/roadmap/milestone-1-aspnet-nextjs-starter'
      milestone = phases / 'README.md'
      milestone.write_text(milestone.read_text().replace('- [ ]', '- [x]'))
      for phase in phases.glob('phase-*.md'):
        content = phase.read_text().replace('- [ ]', '- [x]')
        before, heading, section = content.partition('### Completion Evidence\n')
        self.assertTrue(heading, f'Missing completion evidence section: {phase.name}')
        _, next_heading, after = section.partition('\n## ')
        self.assertTrue(next_heading, f'Missing section after completion evidence: {phase.name}')
        phase.write_text(before + heading + '\n[Fixture verification]'
                         '(../../architecture/repository-settings.md)\n' + next_heading + after)
    self.git('add', '.')
    self.git('commit', '-qm', 'test: prepare adopter fixture')

  def test_configure_preview_then_apply(self):
    chooser = self.root / '.github/ISSUE_TEMPLATE/config.yml'
    original = chooser.read_text()
    preview = self.configure()
    self.assertIn('Would update: .github/ISSUE_TEMPLATE/config.yml', preview.stdout)
    self.assertEqual(chooser.read_text(), original)
    self.configure('--apply')
    self.assertIn('https://github.com/example/project/security/policy', chooser.read_text())
    self.assertIn('security@example.test', (self.root / 'SECURITY.md').read_text())
    self.assertIn('conduct@example.test', (self.root / 'CODE_OF_CONDUCT.md').read_text())
    self.assertTrue((self.root / 'scripts/dev/initialize-project.py').exists())
    self.assertTrue((self.root / 'docs/runbooks/initialize-repository.md').exists())

  def test_destination_and_source_remote_are_checked(self):
    result = self.helper('configure', '--repository', 'example/other',
                         '--security-email', 'a@example.test',
                         '--conduct-email', 'b@example.test', check=False)
    self.assertIn('must match the origin', result.stderr)
    self.git('remote', 'set-url', 'origin',
             'https://github.com/austinperrin/aspnet-nextjs-starter.git')
    result = self.helper('owners', '--retain-starter-owner', check=False)
    self.assertNotEqual(result.returncode, 0)
    self.assertIn('starter repository', result.stderr)

  def test_retained_contacts_require_explicit_confirmation(self):
    args = ('configure', '--repository', 'example/project',
            '--security-email', 'perrinaustin@gmail.com',
            '--conduct-email', 'conduct@example.test')
    refused = self.helper(*args, check=False)
    self.assertIn('--retain-source-contact', refused.stderr)
    result = self.helper(*args, '--retain-source-contact', '--apply')
    self.assertIn('Setup changes applied', result.stdout)
    self.assertIn('perrinaustin@gmail.com', (self.root / 'SECURITY.md').read_text())

  def test_unneeded_retain_flag_and_invalid_email_are_rejected(self):
    result = self.configure('--retain-source-contact', check=False)
    self.assertIn('requires a matching reporting address', result.stderr)
    result = self.helper('configure', '--repository', 'example/project',
                         '--security-email', 'invalid', '--conduct-email', 'b@example.test',
                         check=False)
    self.assertIn('single email address', result.stderr)

  def test_owner_can_be_explicitly_retained_or_replaced(self):
    owners = self.root / '.github/CODEOWNERS'
    original = owners.read_text()
    refused = self.helper('owners', '--owner', '@AustinPerrin', check=False)
    self.assertIn('--retain-starter-owner', refused.stderr)
    self.assertIn('explicitly retained', self.helper('owners', '--retain-starter-owner').stdout)
    self.assertEqual(owners.read_text(), original)
    self.assertIn('Would update:', self.helper('owners', '--owner', '@example/team').stdout)
    self.assertEqual(owners.read_text(), original)
    self.helper('owners', '--owner', '@example/team', '--apply')
    self.assertIn('* @example/team', owners.read_text())
    self.assertIn('/.github/CODEOWNERS @example/team', owners.read_text())

  def test_invalid_owner_and_changed_mapping_are_rejected(self):
    owners = self.root / '.github/CODEOWNERS'
    original = owners.read_text()
    for owner in ('example', '@example extra', '@example/team/other'):
      with self.subTest(owner=owner):
        self.assertNotEqual(self.helper('owners', '--owner', owner, '--apply',
                                        check=False).returncode, 0)
        self.assertEqual(owners.read_text(), original)
    owners.write_text('* @someone-else\n')
    self.assertIn('review ownership manually',
                  self.helper('owners', '--retain-starter-owner', check=False).stderr)

  def test_failed_documentation_check_rolls_back_changes(self):
    files = ('.github/ISSUE_TEMPLATE/config.yml', 'SECURITY.md', 'CODE_OF_CONDUCT.md')
    original = {name: (self.root / name).read_bytes() for name in files}
    check = self.root / 'scripts/ci/check-links.sh'
    check.write_text('#!/bin/sh\nexit 1\n')
    check.chmod(0o755)
    result = self.configure('--apply', check=False)
    self.assertNotEqual(result.returncode, 0)
    self.assertIn('check-links.sh failed', result.stderr)
    for name in files:
      self.assertEqual((self.root / name).read_bytes(), original[name])

  def test_finish_refuses_incomplete_milestone(self):
    self.prepare_finish(complete=False)
    result = self.helper('finish', check=False)
    self.assertNotEqual(result.returncode, 0)
    self.assertIn('must be completed with actual end dates', result.stderr)
    self.assertTrue((self.root / 'scripts/dev/initialize-project.py').exists())

  def test_finish_requires_end_dates_and_preserves_existing_baseline(self):
    self.prepare_finish()
    roadmap = self.root / 'docs/roadmap/README.md'
    rows = roadmap.read_text().splitlines(keepends=True)
    for index, row in enumerate(rows):
      if row.startswith('|  | [Phase 4:'):
        cells = [cell.strip() for cell in row.strip().strip('|').split('|')]
        cells[7] = 'TBD'
        rows[index] = '| ' + ' | '.join(cells) + ' |\n'
    roadmap.write_text(''.join(rows))
    self.git('add', '.')
    self.git('commit', '-qm', 'test: remove phase completion date')
    self.assertIn('must be completed with actual end dates',
                  self.helper('finish', check=False).stderr)
    baseline = self.root / 'docs/roadmap/milestone-1-application-baseline.md'
    baseline.write_text('# Existing Project Milestone\n')
    self.assertIn('Project milestone already exists', self.helper('finish', check=False).stderr)
    self.assertEqual(baseline.read_text(), '# Existing Project Milestone\n')

  def test_finish_refuses_completed_phase_with_unchecked_work(self):
    self.prepare_finish()
    phase = self.root / 'docs/roadmap/milestone-1-aspnet-nextjs-starter/phase-1-starter-identity.md'
    phase.write_text(phase.read_text().replace('- [x]', '- [ ]', 1))
    self.git('add', '.')
    self.git('commit', '-qm', 'test: leave phase work incomplete')
    result = self.helper('finish', check=False)
    self.assertNotEqual(result.returncode, 0)
    self.assertIn('Roadmap completion check failed', result.stderr)
    self.assertTrue((self.root / 'scripts/dev/initialize-project.py').exists())

  def test_finish_refuses_completed_phase_without_evidence(self):
    self.prepare_finish()
    phase = self.root / 'docs/roadmap/milestone-1-aspnet-nextjs-starter/phase-1-starter-identity.md'
    phase.write_text(phase.read_text().replace(
      '[Fixture verification](../../architecture/repository-settings.md)',
      'No completion evidence recorded yet.'))
    self.git('add', '.')
    self.git('commit', '-qm', 'test: remove phase completion evidence')
    result = self.helper('finish', check=False)
    self.assertNotEqual(result.returncode, 0)
    self.assertIn('linked Completion Evidence', result.stderr)
    self.assertTrue((self.root / 'docs/runbooks/initialize-repository.md').exists())

  def test_finish_requires_retained_contact_and_owner_confirmation(self):
    self.prepare_finish()
    security = self.root / 'SECURITY.md'
    security.write_text(security.read_text().replace('security@example.test', 'perrinaustin@gmail.com'))
    owners = self.root / '.github/CODEOWNERS'
    owners.write_text(owners.read_text().replace('@example', '@austinperrin'))
    self.assertIn('--retain-source-contact', self.helper('finish', check=False).stderr)
    self.assertIn('--retain-starter-owner',
                  self.helper('finish', '--retain-source-contact', check=False).stderr)
    preview = self.helper('finish', '--retain-source-contact', '--retain-starter-owner')
    self.assertIn('Would remove:', preview.stdout)
    self.helper('finish', '--retain-source-contact', '--retain-starter-owner', '--apply')
    self.assertIn('perrinaustin@gmail.com', security.read_text())
    self.assertIn('* @austinperrin', owners.read_text())

  def test_finish_previews_and_creates_adopter_baselines(self):
    self.prepare_finish()
    retained = ('docs/standards/git-workflow.md', 'docs/adr/0002-secret-management.md')
    originals = {name: (self.root / name).read_bytes() for name in retained}
    preview = self.helper('finish')
    self.assertIn('Would remove: docs/runbooks/initialize-repository.md', preview.stdout)
    self.assertTrue((self.root / 'docs/runbooks/initialize-repository.md').exists())
    self.helper('finish', '--apply')
    self.assertFalse((self.root / 'docs/runbooks/initialize-repository.md').exists())
    self.assertFalse((self.root / 'docs/architecture/starter-verification.md').exists())
    self.assertFalse((self.root / 'scripts/dev/initialize-project.py').exists())
    self.assertTrue((self.root / 'docs/roadmap/milestone-1-application-baseline.md').exists())
    for name in retained:
      self.assertEqual((self.root / name).read_bytes(), originals[name])
    for decision in (self.root / 'docs/adr').glob('*.md'):
      content = decision.read_text()
      self.assertNotIn('milestone-1-aspnet-nextjs-starter/', content, decision.name)
      self.assertNotIn('@austinperrin', content, decision.name)
    roadmap = (self.root / 'docs/roadmap/README.md').read_text()
    self.assertIn('milestone-1-application-baseline.md', roadmap)
    self.assertNotIn('milestone-1-aspnet-nextjs-starter/', roadmap)
    foundation_row = next(row for row in roadmap.splitlines()
                          if row.startswith('| [Milestone 0:'))
    cells = [cell.strip() for cell in foundation_row.strip('|').split('|')]
    self.assertEqual(cells[3:6], ['5–9 weeks', 'Not recorded', 'Not recorded'])
    self.assertEqual(cells[6], cells[7])
    self.assertIn('Completed', cells[9])
    foundation = (self.root / 'docs/roadmap/milestone-0-repository-foundation.md').read_text()
    self.assertNotIn('aspnet-nextjs-starter/pull/1', foundation)
    self.assertNotIn('starter-verification.md', foundation)
    self.assertIn('Record local and hosted checks', foundation)

  def test_finish_refuses_modified_candidates_and_unexpected_links(self):
    self.prepare_finish()
    phase = self.root / 'docs/roadmap/milestone-1-aspnet-nextjs-starter/phase-1-starter-identity.md'
    original = phase.read_text()
    phase.write_text(original + '\nUnreviewed change.\n')
    self.assertIn('missing or modified', self.helper('finish', check=False).stderr)
    phase.write_text(original)
    extra = self.root / 'extra.md'
    extra.write_text('# Extra\n\n[Setup](docs/runbooks/initialize-repository.md)\n')
    self.assertIn('starter-specific reference', self.helper('finish', check=False).stderr)

  def test_finish_rolls_back_created_and_removed_files(self):
    self.prepare_finish()
    check = self.root / 'scripts/ci/check-links.sh'
    check.write_text('#!/bin/sh\nexit 1\n')
    check.chmod(0o755)
    result = self.helper('finish', '--apply', check=False)
    self.assertIn('check-links.sh failed', result.stderr)
    self.assertTrue((self.root / 'scripts/dev/initialize-project.py').exists())
    self.assertTrue((self.root / 'docs/runbooks/initialize-repository.md').exists())
    self.assertFalse((self.root / 'docs/roadmap/milestone-1-application-baseline.md').exists())


if __name__ == '__main__':
  unittest.main()
