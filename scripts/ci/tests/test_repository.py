"""Regression tests exercise disposable repositories, never the user's checkout."""

import importlib.util
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[3]


def load_module(name, path):
  spec = importlib.util.spec_from_file_location(name, path)
  module = importlib.util.module_from_spec(spec)
  spec.loader.exec_module(module)
  return module


checks = load_module('repo_checks', ROOT / 'scripts/ci/repo_checks.py')


class RoadmapCompletionTests(unittest.TestCase):
  def setUp(self):
    self.temporary = tempfile.TemporaryDirectory(prefix='roadmap-completion-')
    self.addCleanup(self.temporary.cleanup)
    self.root = Path(self.temporary.name).resolve()
    self.folder = self.root / 'docs/roadmap/milestone-1-example'
    self.folder.mkdir(parents=True)
    self.schedule = self.root / 'docs/roadmap/README.md'
    self.phase = self.folder / 'phase-1-example.md'
    self.milestone = self.folder / 'README.md'
    self.milestone.write_text(
      '# Milestone\n\n## Milestone Readiness\n\n- [x] Ready\n\n## Phase Index\n\n'
      '| Phase | Outcome |\n| :--- | :--- |\n'
      '| [Phase 1: Example](phase-1-example.md) | Example |\n'
      '\n## Milestone Review and Handoff\n\n- [x] Reviewed\n')

  def write_schedule(self, phase_status='Completed', milestone_status='In Progress',
                     end_date='2026-12-23', start_date='2026-12-23'):
    self.schedule.write_text(
      '| Milestone | Phase | Owner | Estimate | Planned Start | Planned End | Actual Start | Actual End | Variance | Status |\n'
      f'| [Milestone 1: Example](milestone-1-example/README.md) | | Owner | TBD | TBD | TBD | 2026-12-23 | 2026-12-23 | TBD | {milestone_status} |\n'
      f'| | [Phase 1: Example](milestone-1-example/phase-1-example.md) | Owner | TBD | TBD | TBD | {start_date} | {end_date} | TBD | {phase_status} |\n')

  def write_phase(self, development='- [x] Implement outcome', review='- [x] Review outcome',
                  exit_criteria='- [x] Verify outcome', evidence='[Pull request](https://example.com/pull/1)'):
    self.phase.write_text(
      '# Example\n\n## Development Checklist\n\n' + development +
      '\n\n## Review Checklist\n\n' + review +
      '\n\n## Exit Criteria\n\n' + exit_criteria +
      '\n\n## Progress and Evidence\n\n### Completion Evidence\n\n' + evidence + '\n')

  def test_planned_phase_allows_open_tasks_and_no_evidence(self):
    self.write_schedule(phase_status='Planned', end_date='TBD')
    self.write_phase(development='- [ ] Implement outcome', evidence='Not recorded.')
    self.assertEqual(checks.check_roadmap(self.root), [])

  def test_completed_phase_requires_checked_sections_and_specific_evidence(self):
    self.write_schedule()
    for section, value in [('development', '- [ ] Implement outcome'),
                           ('development', '- [x] Implement outcome\n- [ ]'),
                           ('development', '- [x] Implement outcome\n- [?] Unclear'),
                           ('development', '- [x] Implement outcome\n- [x]'),
                           ('review', '- [ ] Review outcome'),
                           ('exit_criteria', '- [ ] Verify outcome'),
                           ('evidence', '[Schedule](../README.md#schedule)')]:
      with self.subTest(section=section):
        self.write_phase(**{section: value})
        self.assertTrue(checks.check_roadmap(self.root))

  def test_completed_phase_accepts_linked_evidence_and_ignores_examples(self):
    self.write_schedule(milestone_status='Completed')
    self.write_phase(development='- [x] Implement outcome\n\n```text\n- [ ] Example\n```\n<!-- - [ ] Example -->')
    self.assertEqual(checks.check_roadmap(self.root), [])

  def test_completed_phase_requires_real_end_date(self):
    self.write_schedule(end_date='2026-02-30')
    self.write_phase()
    self.assertTrue(any('valid actual end date' in error
                        for error in checks.check_roadmap(self.root)))

  def test_completed_phase_requires_start_date_before_end_date(self):
    self.write_schedule(start_date='TBD')
    self.write_phase()
    self.assertTrue(any('valid actual start date' in error
                        for error in checks.check_roadmap(self.root)))
    self.write_schedule(start_date='2026-12-24')
    self.assertTrue(any('starts after it ends' in error
                        for error in checks.check_roadmap(self.root)))

  def test_completed_milestone_cannot_have_incomplete_phase(self):
    self.write_schedule(phase_status='In Progress', milestone_status='Completed')
    self.write_phase()
    self.assertTrue(any('incomplete phase' in error for error in checks.check_roadmap(self.root)))

  def test_phase_index_and_schedule_must_match(self):
    self.write_schedule(phase_status='Planned', end_date='TBD')
    self.write_phase(development='- [ ] Implement outcome', evidence='Not recorded.')
    self.milestone.write_text('# Milestone\n\n## Phase Index\n\n')
    self.assertTrue(any('same phases' in error for error in checks.check_roadmap(self.root)))
    self.milestone.write_text('# Milestone\n')
    self.assertTrue(any('Phase Index' in error for error in checks.check_roadmap(self.root)))

  def test_removed_or_malformed_phase_row_cannot_bypass_index(self):
    self.write_schedule(milestone_status='Completed')
    self.write_phase()
    rows = self.schedule.read_text().splitlines(keepends=True)
    self.schedule.write_text(''.join(rows[:2]))
    self.assertTrue(any('same phases' in error for error in checks.check_roadmap(self.root)))
    self.schedule.write_text(''.join(rows[:2]) + '| | [Phase 1: Example](milestone-1-example/phase-1-example.md) |\n')
    self.assertTrue(any('invalid milestone or phase schedule row' in error
                        for error in checks.check_roadmap(self.root)))

  def test_duplicate_phase_index_link_is_rejected(self):
    self.write_schedule(phase_status='Planned', end_date='TBD')
    self.write_phase(development='- [ ] Implement outcome', evidence='Not recorded.')
    content = self.milestone.read_text().replace(
      '| [Phase 1: Example](phase-1-example.md) | Example |\n',
      '| [Phase 1: Example](phase-1-example.md) | Example |\n'
      '| [Phase 1: Example](phase-1-example.md) | Example |\n')
    self.milestone.write_text(content)
    self.assertTrue(any('duplicate phase index link' in error
                        for error in checks.check_roadmap(self.root)))

  def test_phase_numbers_must_match_between_index_and_schedule(self):
    self.write_schedule(phase_status='Planned', end_date='TBD')
    self.write_phase(development='- [ ] Implement outcome', evidence='Not recorded.')
    self.milestone.write_text(self.milestone.read_text().replace('[Phase 1:', '[Phase 2:'))
    self.assertTrue(any('same phases' in error for error in checks.check_roadmap(self.root)))

  def test_duplicate_phase_numbers_in_schedule_are_rejected(self):
    self.write_schedule(phase_status='Planned', end_date='TBD')
    self.write_phase(development='- [ ] Implement outcome', evidence='Not recorded.')
    with self.schedule.open('a') as output:
      output.write('| | [Phase 1: Another](milestone-1-example/phase-2.md) | Owner | TBD | TBD | TBD | TBD | TBD | TBD | Planned |\n')
    self.assertTrue(any('duplicate phase number' in error
                        for error in checks.check_roadmap(self.root)))

  def test_invalid_status_cannot_bypass_completion_gate(self):
    self.write_schedule(phase_status='complete', end_date='TBD')
    self.write_phase(development='- [ ] Implement outcome', evidence='Not recorded.')
    self.assertTrue(any('invalid status' in error for error in checks.check_roadmap(self.root)))

  def test_completed_milestone_requires_its_review_checklists(self):
    self.write_schedule(milestone_status='Completed')
    self.write_phase()
    self.milestone.write_text(self.milestone.read_text().replace('- [x] Reviewed', '- [ ] Reviewed'))
    self.assertTrue(any('Milestone Review and Handoff' in error
                        for error in checks.check_roadmap(self.root)))


class RepositoryTests(unittest.TestCase):
  def setUp(self):
    self.temporary = tempfile.TemporaryDirectory(prefix='repository-tests-')
    self.addCleanup(self.temporary.cleanup)
    self.root = Path(self.temporary.name).resolve()
    self.run_command('git', 'init', '-q', '-b', 'main')
    self.run_command('git', 'config', 'user.name', 'Repository Tests')
    self.run_command('git', 'config', 'user.email', 'tests@example.invalid')

  def run_command(self, *args, check=True):
    return subprocess.run(args, cwd=self.root, text=True, capture_output=True, check=check)

  def write(self, name, content):
    path = self.root / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content)
    return path

  def copy(self, name):
    destination = self.root / name
    destination.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(ROOT / name, destination)
    return destination

  def test_code_labels_and_heading_fragments_are_checked(self):
    self.write('README.md', '# Home\n[`missing`](missing.md)\n[Heading](target.md#absent)\n')
    self.write('target.md', '# Target\n')
    errors = checks.check_links(self.root)
    self.assertEqual(len(errors), 2, errors)

  def test_fences_inline_examples_references_and_encoded_paths(self):
    self.write('README.md', '''# Home
````markdown
```bash
[example](missing.md)
```
````
~~~text
[example](missing.md)
~~~
`[example](missing.md)`
[reference][doc]
[doc]: target.md#target
[space](my%20file.md)
[angle](<my file.md>)
[balanced](thing(one).md)
''')
    self.write('target.md', '# Target\n')
    self.write('my file.md', '# File\n')
    self.write('thing(one).md', '# Thing\n')
    self.assertEqual(checks.check_links(self.root), [])

  def test_undefined_reference_is_rejected(self):
    self.write('README.md', '# Home\n[missing][undefined]\n')
    self.assertTrue(checks.check_links(self.root))

  def test_github_directory_is_checked_but_dependency_trees_are_skipped(self):
    self.write('.github/PULL_REQUEST_TEMPLATE.md', '# PR\n[broken](missing.md)\n')
    self.write('node_modules/package/README.md', '[broken](missing.md)')
    errors = checks.check_links(self.root)
    self.assertEqual(len(errors), 1, errors)
    self.assertIn('.github/', errors[0])

  def test_pull_request_body_links_resolve_from_repository(self):
    self.write('CONTRIBUTING.md', '# Contributing\n')
    template = self.write('.github/PULL_REQUEST_TEMPLATE.md',
                          '# PR\n[Contributing](../blob/HEAD/CONTRIBUTING.md)\n')
    self.assertEqual(checks.check_links(self.root), [])
    template.write_text('# PR\n[Missing](../blob/HEAD/missing.md)\n')
    self.assertTrue(any('missing link target' in error
                        for error in checks.check_links(self.root)))

  def test_document_registration_and_hub_reachability(self):
    self.write('docs/README.md', '# Docs\n')
    self.write('docs/guides/README.md', '# Guides\n')
    self.write('docs/guides/task.md', '# Task\n[Docs](../README.md) > [Guides](README.md)\n\n## Related Documents\n[Guide](README.md)\n')
    errors = checks.check_docs(self.root)
    self.assertTrue(any('registration' in e for e in errors), errors)
    self.assertTrue(any('unreachable' in e for e in errors), errors)
    self.write('docs/README.md', '# Docs\n[Guides](guides/README.md)\n')
    self.write('docs/guides/README.md', '# Guides\n[Task](task.md)\n')
    self.assertEqual(checks.check_docs(self.root), [])

  def test_markdown_structure_failures(self):
    self.write('README.md', '# Home\n### Skipped\n# Second\n```\nexample\n```\n')
    errors = checks.check_docs(self.root)
    self.assertEqual(len(errors), 3, errors)

  def test_links_cannot_escape_repository(self):
    self.write('README.md', '# Home\n[Escape](../outside.md)\n')
    self.assertTrue(any('escapes repository' in e for e in checks.check_links(self.root)))

  def test_root_policy_navigation(self):
    self.write('README.md', '# Home\n')
    self.write('SECURITY.md', '# Security\n')
    errors = checks.check_docs(self.root)
    self.assertTrue(any('breadcrumb' in e for e in errors), errors)
    self.assertTrue(any('Related Documents' in e for e in errors), errors)
    self.write('SECURITY.md', '# Security\n[Home](README.md) > Security\n\n## Related Documents\n[Home](README.md)\n')
    self.assertEqual(checks.check_docs(self.root), [])

  def test_unclosed_fence_is_reported(self):
    self.write('README.md', '# Home\n```text\nunfinished\n')
    self.assertTrue(any('unclosed' in e for e in checks.check_docs(self.root)))

  def test_duplicate_heading_anchors_and_comments(self):
    self.write('README.md', '# Home\n[Repeat](target.md#repeat-1)\n<!-- [Ignored](missing.md) -->\n')
    self.write('target.md', '# Target\n## Repeat\n## Repeat\n')
    self.assertEqual(checks.check_links(self.root), [])

  def test_wrappers_run_from_another_directory_without_source_changes(self):
    for name in ['scripts/ci/repo_checks.py', 'scripts/ci/check-docs.sh', 'scripts/ci/check-links.sh']:
      self.copy(name)
    self.write('README.md', '# Home\n')
    before = {p.relative_to(self.root): p.read_bytes() for p in self.root.rglob('*')
              if p.is_file() and '.git' not in p.relative_to(self.root).parts}
    for name in ['check-docs.sh', 'check-links.sh']:
      result = subprocess.run(['bash', str(self.root / 'scripts/ci' / name)], cwd=self.root.parent,
                              capture_output=True, text=True)
      self.assertEqual(result.returncode, 0, result.stderr)
    after = {p.relative_to(self.root): p.read_bytes() for p in self.root.rglob('*')
             if p.is_file() and '.git' not in p.relative_to(self.root).parts}
    self.assertEqual(before, after)
    self.write('README.md', '# Home\n[Broken](absent.md)\n')
    result = self.run_command('bash', 'scripts/ci/check-links.sh', check=False)
    self.assertNotEqual(result.returncode, 0)
    self.assertIn('absent.md', result.stderr)

  def test_secret_filenames_and_examples(self):
    self.copy('.gitignore')
    private = ['.env', '.env.production', 'service/prod.env', 'id_rsa',
               'id_ed25519', 'keys/private.key', 'keys/private.pem', 'keys/private.p12']
    examples = ['.env.example', '.env.production.example', 'service/prod.env.example']
    for name in private:
      with self.subTest(name=name):
        self.assertTrue(checks.secret_path(name))
        self.assertEqual(self.run_command('git', 'check-ignore', name, check=False).returncode, 0)
    for name in examples:
      with self.subTest(name=name):
        self.assertFalse(checks.secret_path(name))
        self.assertEqual(self.run_command('git', 'check-ignore', name, check=False).returncode, 1)

  def test_secret_check_uses_index_and_never_prints_contents(self):
    self.write('service/.env.test', 'fixture value must not appear in output\n')
    self.write('.env.example', 'PUBLIC_SETTING=placeholder\n')
    self.run_command('git', 'add', 'service/.env.test', '.env.example')
    errors = checks.check_secrets(self.root)
    self.assertEqual(len(errors), 1, errors)
    self.assertIn('service/.env.test', errors[0])
    self.assertNotIn('fixture value', errors[0])
    self.run_command('git', 'rm', '--cached', 'service/.env.test')
    self.assertEqual(checks.check_secrets(self.root), [])

  def baseline(self):
    for name in checks.REQUIRED_FILES:
      self.copy(name)
    self.copy('.githooks/commit-msg')
    self.copy('scripts/dev/setup.sh')

  def test_repository_baseline_does_not_require_secret_or_ci_implementation(self):
    self.baseline()
    self.assertFalse((self.root / '.env.example').exists())
    self.assertFalse((self.root / '.github/workflows').exists())
    self.assertEqual(checks.check_repository(self.root), [])
    (self.root / 'LICENSE').unlink()
    self.assertIn('Missing required repository file: LICENSE', checks.check_repository(self.root))

  def test_permissions_are_reported_without_repair(self):
    self.baseline()
    path = self.root / 'scripts/dev/setup.sh'
    path.chmod(0o644)
    errors = checks.check_repository(self.root)
    self.assertTrue(any('must be executable' in error for error in errors), errors)
    self.assertEqual(path.stat().st_mode & 0o111, 0)

  def test_workflow_refs_require_full_sha_in_both_extensions(self):
    self.baseline()
    for extension in ['yml', 'yaml']:
      path = self.write(f'.github/workflows/check.{extension}',
                        "steps:\n  - uses: 'actions/checkout@v4'\n")
      self.assertTrue(any('full commit SHA' in error for error in checks.check_repository(self.root)))
      path.write_text('steps:\n  - uses: actions/checkout@' + 'a' * 40 + '\n  - uses: ./local-action\n')
      self.assertEqual(checks.check_repository(self.root), [])

  def test_reusable_workflow_refs_are_checked(self):
    self.baseline()
    path = self.write('.github/workflows/reuse.yml',
                      'jobs:\n  check:\n    uses: owner/project/.github/workflows/check.yml@main\n')
    self.assertTrue(any('full commit SHA' in error for error in checks.check_repository(self.root)))
    path.write_text('jobs:\n  check:\n    uses: owner/project/.github/workflows/check.yml@' + 'b' * 40 + '\n')
    self.assertEqual(checks.check_repository(self.root), [])

  def test_new_entry_points_report_cli_failures(self):
    for name in ['scripts/ci/repo_checks.py', 'scripts/ci/check-secrets.sh', 'scripts/ci/check-repository.sh']:
      self.copy(name)
    self.baseline()
    for name in ['check-secrets.sh', 'check-repository.sh']:
      result = self.run_command('bash', f'scripts/ci/{name}')
      self.assertEqual(result.returncode, 0, result.stderr)
    self.write('.env', 'fixture only\n')
    self.run_command('git', 'add', '-f', '.env')
    result = self.run_command('bash', 'scripts/ci/check-secrets.sh', check=False)
    self.assertNotEqual(result.returncode, 0)
    self.assertNotIn('fixture only', result.stderr)
    (self.root / 'README.md').unlink()
    result = self.run_command('bash', 'scripts/ci/check-repository.sh', check=False)
    self.assertNotEqual(result.returncode, 0)
    self.assertIn('README.md', result.stderr)


if __name__ == '__main__':
  unittest.main()
