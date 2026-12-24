"""Preview or apply GitHub project initialization changes."""

import argparse
from datetime import datetime
import os
from pathlib import Path
import re
import subprocess
import sys
from zoneinfo import ZoneInfo


ROOT = Path(__file__).resolve().parents[2]
SOURCE_REPOSITORY = 'austinperrin/aspnet-nextjs-starter'
SOURCE_URL = f'https://github.com/{SOURCE_REPOSITORY}'
SOURCE_EMAIL = 'perrinaustin@gmail.com'
STARTER_OWNER = '@austinperrin'

URL_FILES = {'.github/ISSUE_TEMPLATE/config.yml': 1}
MILESTONE_DIR = 'docs/roadmap/milestone-1-aspnet-nextjs-starter'
BASELINE = 'docs/roadmap/milestone-1-application-baseline.md'
REMOVALS = (
  'docs/architecture/starter-verification.md',
  f'{MILESTONE_DIR}/README.md',
  *(f'{MILESTONE_DIR}/phase-{name}.md' for name in (
    '1-starter-identity', '2-stack-decisions', '3-backend',
    '4-identity-authorization', '5-frontend', '6-integration', '7-adoption')),
  'docs/runbooks/initialize-repository.md',
  'scripts/dev/initialize-project.py',
  'scripts/dev/tests/test_initialize_project.py',
)

PROJECT_FOUNDATION = '''# Milestone 0: Repository Foundation

[Docs](../README.md) > [Roadmap](README.md) > Milestone 0

- **Outcome:** Establish the repository's policies, documentation, decisions,
  tooling, automation, and maintenance procedures.
- **Owner and schedule:** [Roadmap schedule](README.md#schedule).
- **Status:** <span style="color: green;">Completed</span>
- **Target:** No recorded target.

This milestone records the completed repository baseline. Its estimate describes
the typical effort to establish these practices; its actual dates mark when this
baseline was initialized. [Milestone 1](milestone-1-application-baseline.md)
establishes the application baseline on it.

## Completed Scope

| Area | Result |
| :--- | :--- |
| Identity and file hygiene | The root README, license, reporting contacts, ownership guidance, editor settings, Git attributes, and exclusions are in place. |
| Documentation and decisions | The documentation hub, standards, and Architecture Decision Records (ADRs) provide navigation and record established and open choices. |
| Contribution and security | Contribution guidance, issue and pull request forms, security reporting, and the Code of Conduct are available. |
| Local and hosted checks | Developer helpers, repository checks, and GitHub workflows provide the initial validation paths. |
| Maintenance | Runbooks cover issue triage, dependencies, releases, credential exposure, and GitHub settings. |

## Verification and Handoff

Record local and hosted checks, reporting contacts, and repository settings in
the project setup pull request. Follow the
[GitHub configuration runbook](../runbooks/configure-github.md) to verify settings
and when settings or ownership change. Workflow files alone do not activate
settings. Review open choices in the [decision log](../adr/README.md).

## Related Documents

- [Roadmap index](README.md) - Plan subsequent project work.
- [Milestone 1](milestone-1-application-baseline.md) - Application baseline.
- [Documentation hub](../README.md) - Standards, decisions, and runbooks.
- [Repository settings](../architecture/repository-settings.md) - Controls and verification.
'''

PROJECT_BASELINE = '''# Milestone 1: Application Baseline

[Docs](../README.md) > [Roadmap](README.md) > Milestone 1

This milestone records the established ASP.NET Core API, PostgreSQL database,
and Next.js React TypeScript application. It includes account lifecycle,
authentication, authorization, administrative workflows, local operations,
automated checks, and browser journeys. The [roadmap schedule](README.md#schedule)
records its setup dates and status. Plan subsequent work as Milestone 2.

## Verification

The project setup pull request records the project's checks, reporting contacts,
and repository settings. Review open choices in the [decision log](../adr/README.md).

## Related Documents

- [Roadmap index](README.md) - Plan subsequent project work.
- [Repository foundation](milestone-0-repository-foundation.md) - Repository practices.
'''


def run_git(*arguments):
  return subprocess.run(
    ['git', *arguments], cwd=ROOT, capture_output=True, text=True, check=False)


def repository_root():
  result = run_git('rev-parse', '--show-toplevel')
  if result.returncode or Path(result.stdout.strip()).resolve() != ROOT:
    raise ValueError('Run this helper from a copy rooted at its Git repository.')
  remote = run_git('remote', 'get-url', 'origin')
  if remote.returncode:
    raise ValueError('Configure the destination as the origin remote first.')
  url = remote.stdout.strip().removesuffix('.git')
  for prefix in ('https://github.com/', 'git@github.com:', 'ssh://git@github.com/'):
    if url.startswith(prefix):
      name = url[len(prefix):]
      if not re.fullmatch(r'[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+', name):
        break
      if name.lower() == SOURCE_REPOSITORY:
        raise ValueError('The origin remote still points to the starter repository.')
      return name
  raise ValueError('The origin remote must identify the new GitHub repository.')


def read_file(name):
  path = ROOT / name
  if path.is_symlink() or not path.is_file():
    raise ValueError(f'Required regular file is missing: {name}')
  return path.read_text(encoding='utf-8')


def replace_count(name, old, new, count):
  content = read_file(name)
  if content.count(old) != count:
    raise ValueError(f'Expected {count} source value(s) in {name}; review edits manually.')
  return content.replace(old, new)


def validate_email(value):
  if not re.fullmatch(r'[^\s@<>]+@[^\s@<>]+\.[^\s@<>]+', value):
    raise ValueError('Enter a single email address without spaces or markup.')


def owners_plan(owner, retain_starter_owner):
  repository_root()
  name = '.github/CODEOWNERS'
  content = read_file(name)
  expected = (f'* {STARTER_OWNER}\n', f'/.github/CODEOWNERS {STARTER_OWNER}\n')
  if any(content.splitlines(keepends=True).count(line) != 1 for line in expected):
    raise ValueError('The starter CODEOWNERS mappings changed; review ownership manually.')
  if retain_starter_owner:
    return {}
  if not re.fullmatch(r'@[A-Za-z0-9](?:[A-Za-z0-9-]*[A-Za-z0-9])?(?:/[A-Za-z0-9][A-Za-z0-9_-]*)?', owner):
    raise ValueError('Enter one GitHub user or team as @user or @organization/team.')
  if owner.lower() == STARTER_OWNER.lower():
    raise ValueError('Use --retain-starter-owner to explicitly keep the starter owner.')
  for line in expected:
    content = content.replace(line, line.replace(STARTER_OWNER, owner), 1)
  return {name: content}


def configure_plan(repository, security_email, conduct_email, retain_source_contact=False):
  if not re.fullmatch(r'[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+', repository):
    raise ValueError('Use OWNER/REPOSITORY for --repository.')
  if repository.lower() != repository_root().lower():
    raise ValueError('--repository must match the origin remote.')
  validate_email(security_email)
  validate_email(conduct_email)
  retains_contact = SOURCE_EMAIL in (security_email, conduct_email)
  if retains_contact and not retain_source_contact:
    raise ValueError('Use --retain-source-contact to keep the starter reporting address.')
  if retain_source_contact and not retains_contact:
    raise ValueError('--retain-source-contact requires a matching reporting address.')
  destination = f'https://github.com/{repository}'
  plan = {
    name: replace_count(name, SOURCE_URL, destination, count)
    for name, count in URL_FILES.items()
  }
  for name, address in (('SECURITY.md', security_email),
                        ('CODE_OF_CONDUCT.md', conduct_email)):
    updated = replace_count(name, SOURCE_EMAIL, address, 2)
    if updated != read_file(name):
      plan[name] = updated
  return plan


def tracked_and_unchanged(name):
  if (run_git('ls-files', '--error-unmatch', '--', name).returncode or
      run_git('diff', '--quiet', 'HEAD', '--', name).returncode or
      (ROOT / name).is_symlink()):
    raise ValueError(f'Setup file is missing or modified: {name}')
  read_file(name)


def finish_plan(setup_date, retain_source_contact=False, retain_starter_owner=False):
  repository = repository_root()
  roadmap_name = 'docs/roadmap/README.md'
  foundation_name = 'docs/roadmap/milestone-0-repository-foundation.md'
  for name in (*REMOVALS, roadmap_name, foundation_name):
    tracked_and_unchanged(name)
  if (ROOT / BASELINE).exists() or (ROOT / BASELINE).is_symlink():
    raise ValueError(f'Project milestone already exists: {BASELINE}')
  destination = f'https://github.com/{repository}'
  for name, count in URL_FILES.items():
    content = read_file(name)
    if SOURCE_URL in content or content.count(destination) != count:
      raise ValueError(f'Confirm the new repository links in {name} before finishing.')
  retained = any(SOURCE_EMAIL in read_file(name) for name in ('SECURITY.md', 'CODE_OF_CONDUCT.md'))
  if retained != retain_source_contact:
    raise ValueError('Use --retain-source-contact only when keeping the starter reporting address.')
  owner_lines = (line.split('#', 1)[0].split()[1:]
                 for line in read_file('.github/CODEOWNERS').splitlines())
  retained_owner = any(token.lower() == STARTER_OWNER.lower()
                       for tokens in owner_lines for token in tokens)
  if retained_owner != retain_starter_owner:
    raise ValueError('Use --retain-starter-owner only when keeping an active starter owner mapping.')
  owners = read_file('.github/CODEOWNERS')
  if '@your-maintainer' in owners or '@your-org' in owners:
    raise ValueError('Assign or remove the example CODEOWNERS accounts before finishing.')
  readme = read_file('README.md')
  if ('# ASP.NET Core and Next.js Starter' in readme.splitlines() or
      'initialize-repository.md' in readme or SOURCE_URL in readme):
    raise ValueError('Replace the root README and its setup link before finishing.')

  rows = read_file(roadmap_name).splitlines(keepends=True)
  foundation_rows = [row for row in rows if row.startswith('| [Milestone 0:')]
  milestone_rows = [row for row in rows if row.startswith('| [Milestone 1:')]
  phase_rows = [row for row in rows if row.startswith('|  | [Phase ')
                and f'({MILESTONE_DIR.removeprefix("docs/roadmap/")}/' in row]
  if len(foundation_rows) != 1 or len(milestone_rows) != 1 or len(phase_rows) != 7:
    raise ValueError('The milestone schedule changed; review it manually.')
  for row in foundation_rows + milestone_rows + phase_rows:
    cells = [cell.strip() for cell in row.strip().strip('|').split('|')]
    if (len(cells) != 10 or cells[9] != '<span style="color: green;">Completed</span>' or
        not re.fullmatch(r'\d{4}-\d{2}-\d{2}', cells[7])):
      raise ValueError('Milestones 0 and 1 and each phase must be completed with actual end dates before finishing.')
  if any(sum(row.startswith(f'|  | [Phase {number}:') for row in phase_rows) != 1
         for number in range(1, 8)):
    raise ValueError('The milestone phases changed; review them manually.')
  roadmap_check = subprocess.run(
    [sys.executable, str(ROOT / 'scripts/ci/repo_checks.py'), 'roadmap'],
    cwd=ROOT, capture_output=True, text=True, check=False)
  if roadmap_check.returncode:
    raise ValueError(f'Roadmap completion check failed:\n{roadmap_check.stdout}{roadmap_check.stderr}')
  foundation_row = ('| [Milestone 0: Repository foundation](milestone-0-repository-foundation.md) '
                    f'|  | Repository maintainers | 5–9 weeks | Not recorded | Not recorded | {setup_date} '
                    f'| {setup_date} | Not measured | <span style="color: green;">Completed</span> |\n')
  baseline_row = ('| [Milestone 1: Application baseline](milestone-1-application-baseline.md) '
                  f'|  | Repository maintainers | TBD | Not recorded | Not recorded | {setup_date} '
                  f'| {setup_date} | Not measured | <span style="color: green;">Completed</span> |\n')
  plan = {
    roadmap_name: ''.join(foundation_row if row in foundation_rows else
                          baseline_row if row in milestone_rows else row
                          for row in rows if row not in phase_rows),
    foundation_name: PROJECT_FOUNDATION,
    BASELINE: PROJECT_BASELINE,
  }
  name = 'docs/architecture/README.md'
  row = "| [Starter repository verification](starter-verification.md) | This repository's settings, hosted checks, and remaining verification cases |\n"
  plan[name] = replace_count(name, row, '', 1)
  name = 'docs/runbooks/README.md'
  row = '| [Initialize a project repository](initialize-repository.md) | Initialize a project from the starter |\n'
  plan[name] = replace_count(name, row, '', 1)
  name = 'scripts/README.md'
  row = '| [initialize-project.py](dev/initialize-project.py) | Previews or applies one-time project setup and cleanup | `python3 scripts/dev/initialize-project.py --help` |\n'
  content = replace_count(name, row, '', 1)
  section_start = content.index('## One-Time Project Initialization\n')
  section_end = content.index('\n## ADR Generation\n', section_start)
  plan[name] = content[:section_start] + content[section_end + 1:]
  name = 'docs/runbooks/configure-github.md'
  content = read_file(name)
  old = ('- Complete the [identity and contact setup](initialize-repository.md#set-identity-and-reporting-contacts)\n'
         '  for identity and reporting contacts before inviting reports or relying on\n'
         '  the issue forms.\n')
  related = '- [Initialize a project repository](initialize-repository.md) - Identity and reporting-contact setup.\n'
  if content.count(old) != 1 or content.count(related) != 1:
    raise ValueError('The GitHub runbook setup links changed; review them manually.')
  plan[name] = content.replace(old, '- Confirm the project identity and reporting contacts before inviting\n'
                                '  reports or relying on the issue forms.\n').replace(
    related, '- [Security policy](../../SECURITY.md) - Private reporting channels.\n')
  plan.update({name: None for name in REMOVALS})
  for current, directories, files in os.walk(ROOT, followlinks=False):
    directories[:] = [name for name in directories
                      if name != '.git' and not (Path(current) / name).is_symlink()]
    for filename in files:
      path = Path(current) / filename
      if path.suffix != '.md' or path.is_symlink():
        continue
      name = path.relative_to(ROOT).as_posix()
      if name in plan and plan[name] is None:
        continue
      content = plan[name] if name in plan else path.read_text(encoding='utf-8')
      if ('initialize-repository.md' in content or 'starter-verification.md' in content or
          'milestone-1-aspnet-nextjs-starter/' in content or SOURCE_URL in content):
        raise ValueError(f'A starter-specific reference remains in {name}.')
  return plan


def apply_plan(plan):
  originals = {name: (ROOT / name).read_bytes() if (ROOT / name).exists() else None
               for name in plan}
  try:
    for name, content in plan.items():
      path = ROOT / name
      current = path.read_bytes() if path.exists() else None
      if path.is_symlink() or current != originals[name]:
        raise ValueError(f'{name} changed during setup; no further files were updated.')
      if content is None:
        path.unlink()
      else:
        path.write_text(content, encoding='utf-8')
    for check in ('check-links.sh', 'check-docs.sh'):
      result = subprocess.run(
        [str(ROOT / 'scripts/ci' / check)], cwd=ROOT,
        capture_output=True, text=True, check=False)
      if result.returncode:
        raise ValueError(f'{check} failed after setup:\n{result.stdout}{result.stderr}')
  except (OSError, ValueError):
    for name, content in originals.items():
      path = ROOT / name
      if content is None:
        path.unlink(missing_ok=True)
      else:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content)
    raise


def main():
  if sys.version_info < (3, 9):
    raise ValueError('Python 3.9 or newer is required.')
  parser = argparse.ArgumentParser(description=__doc__)
  commands = parser.add_subparsers(dest='command', required=True)
  configure = commands.add_parser('configure', help='Replace the issue chooser URL and reporting contacts')
  configure.add_argument('--repository', required=True, help='New GitHub OWNER/REPOSITORY')
  configure.add_argument('--security-email', required=True)
  configure.add_argument('--conduct-email', required=True)
  configure.add_argument('--retain-source-contact', action='store_true',
                         help='Explicitly keep the monitored starter reporting address')
  configure.add_argument('--apply', action='store_true', help='Apply the previewed changes')
  owners = commands.add_parser('owners', help='Select the default starter review owner')
  selection = owners.add_mutually_exclusive_group(required=True)
  selection.add_argument('--owner', help='Replacement GitHub user or team, including @')
  selection.add_argument('--retain-starter-owner', action='store_true',
                         help='Explicitly keep the starter owner')
  owners.add_argument('--apply', action='store_true', help='Apply the previewed changes')
  finish = commands.add_parser('finish', help='Convert completed starter records for the new project')
  finish.add_argument('--retain-source-contact', action='store_true')
  finish.add_argument('--retain-starter-owner', action='store_true')
  finish.add_argument('--apply', action='store_true', help='Apply the previewed changes')
  args = parser.parse_args()
  if args.command == 'configure':
    plan = configure_plan(args.repository, args.security_email, args.conduct_email,
                          args.retain_source_contact)
  elif args.command == 'owners':
    plan = owners_plan(args.owner, args.retain_starter_owner)
    if args.retain_starter_owner:
      print(f'Starter owner explicitly retained: {STARTER_OWNER}')
  else:
    setup_date = datetime.now(ZoneInfo('America/Chicago')).date().isoformat()
    plan = finish_plan(setup_date, args.retain_source_contact, args.retain_starter_owner)
    print(f'Baseline setup date: {setup_date} (America/Chicago)')
  for name, content in plan.items():
    action = 'remove' if content is None else 'update'
    print(f'{"Will" if args.apply else "Would"} {action}: {name}')
  if args.apply:
    apply_plan(plan)
    print('Setup changes applied; review and commit the resulting diff.')
  else:
    print('Preview only. Re-run with --apply after reviewing every path.')


if __name__ == '__main__':
  try:
    main()
  except (OSError, ValueError) as error:
    sys.exit(f'Error: {error}')
