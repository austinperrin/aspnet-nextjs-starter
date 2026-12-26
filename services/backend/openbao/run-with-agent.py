#!/usr/bin/env python3
"""Run a command with an OpenBao Agent-rendered private runtime file."""

import argparse
import json
import os
from pathlib import Path
import signal
import stat
import subprocess
import sys
import tempfile
import time
from urllib.parse import urlsplit


REPOSITORY = Path(__file__).resolve().parents[3]
TEMPLATE = Path(__file__).resolve().with_name('backend.ctmpl')


def private_input(value):
  path = Path(value)
  if not path.is_absolute() or any(part.is_symlink() for part in (path, *path.parents)):
    raise ValueError('Bootstrap files must use absolute paths without symbolic links.')
  path = path.resolve(strict=True)
  info = path.stat()
  if (not stat.S_ISREG(info.st_mode) or info.st_uid != os.geteuid() or
      stat.S_IMODE(info.st_mode) & 0o077 or path.is_relative_to(REPOSITORY)):
    raise ValueError('Bootstrap files must be private, owned, and outside the repository.')
  return str(path)


def stop(process):
  if process is None or process.poll() is not None:
    return
  process.terminate()
  try:
    process.wait(timeout=5)
  except subprocess.TimeoutExpired:
    process.kill()
    process.wait()


def run(arguments):
  address = urlsplit(arguments.address)
  if (address.scheme != 'https' or not address.hostname or address.username is not None or
      address.password is not None or address.path not in ('', '/') or address.query or address.fragment):
    raise ValueError('The OpenBao address must be an HTTPS origin without credentials.')
  role = private_input(arguments.role_id_file)
  secret = private_input(arguments.secret_id_file)
  if role == secret:
    raise ValueError('The role ID and secret ID must use separate files.')
  if arguments.timeout <= 0 or arguments.timeout > 300:
    raise ValueError('The startup timeout must be between 1 and 300 seconds.')
  if not arguments.command:
    raise ValueError('A command is required after --.')
  command = arguments.command[1:] if arguments.command[0] == '--' else arguments.command
  if not command:
    raise ValueError('A command is required after --.')

  parent = Path(tempfile.gettempdir()).resolve()
  if parent == REPOSITORY or parent.is_relative_to(REPOSITORY):
    raise ValueError('The temporary directory must be outside the repository.')
  ca_line = ''
  if arguments.ca_cert:
    ca = Path(arguments.ca_cert)
    if not ca.is_absolute() or not ca.is_file():
      raise ValueError('The CA certificate must be an existing absolute path.')
    ca_line = f'  ca_cert = {json.dumps(str(ca))}\n'

  agent = None
  child = None
  with tempfile.TemporaryDirectory(prefix='backend-openbao-', dir=parent) as directory:
    runtime = Path(directory) / 'runtime.json'
    configuration = Path(directory) / 'agent.hcl'
    config = (
      f'vault {{\n  address = {json.dumps(arguments.address)}\n{ca_line}}}\n'
      'auto_auth {\n  method {\n    type = "approle"\n    config = {\n'
      f'      role_id_file_path = {json.dumps(role)}\n'
      f'      secret_id_file_path = {json.dumps(secret)}\n'
      '    }\n  }\n}\n'
      'template_config {\n  exit_on_retry_failure = true\n}\n'
      f'template {{\n  source = {json.dumps(str(TEMPLATE))}\n'
      f'  destination = {json.dumps(str(runtime))}\n'
      '  perms = "0600"\n  backup = false\n  error_on_missing_key = true\n}\n'
    )
    fd = os.open(configuration, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(fd, 'w', encoding='utf-8') as output:
      output.write(config)
    environment = os.environ.copy()
    environment.pop('BAO_TOKEN', None)
    environment.pop('VAULT_TOKEN', None)
    agent_environment = environment.copy()
    for prefix in ('BAO_', 'VAULT_'):
      for suffix in ('ADDR', 'SKIP_VERIFY', 'CACERT', 'CAPATH', 'CLIENT_CERT', 'CLIENT_KEY', 'TLS_SERVER_NAME', 'NAMESPACE'):
        agent_environment.pop(prefix + suffix, None)
    try:
      agent = subprocess.Popen(['bao', 'agent', '-log-level=err', f'-config={configuration}'],
                               stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                               stderr=subprocess.DEVNULL, env=agent_environment)
      deadline = time.monotonic() + arguments.timeout
      while time.monotonic() < deadline:
        if agent.poll() is not None:
          raise RuntimeError('OpenBao Agent exited before delivering configuration.')
        if runtime.is_file() and not runtime.is_symlink():
          info = runtime.stat()
          if info.st_uid == os.geteuid() and not stat.S_IMODE(info.st_mode) & 0o077 and info.st_size:
            break
        time.sleep(0.1)
      else:
        raise RuntimeError('OpenBao Agent did not deliver private configuration before the timeout.')
      environment['BACKEND_RUNTIME_FILE'] = str(runtime)
      child = subprocess.Popen(command, env=environment)
      while True:
        result = child.poll()
        if result is not None:
          return result
        if agent.poll() is not None:
          raise RuntimeError('OpenBao Agent exited while the command was running.')
        time.sleep(0.1)
    finally:
      stop(child)
      stop(agent)


def main():
  parser = argparse.ArgumentParser(description=__doc__)
  parser.add_argument('--address', required=True, help='HTTPS origin of the authorized OpenBao server')
  parser.add_argument('--role-id-file', required=True, help='private file containing the AppRole role ID')
  parser.add_argument('--secret-id-file', required=True, help='private file containing the AppRole secret ID')
  parser.add_argument('--ca-cert', help='trusted public CA certificate for a private CA')
  parser.add_argument('--timeout', type=int, default=30, help='maximum seconds to wait for secret delivery')
  parser.add_argument('command', nargs=argparse.REMAINDER)
  arguments = parser.parse_args()
  previous = signal.getsignal(signal.SIGTERM)
  signal.signal(signal.SIGTERM, lambda signum, frame: sys.exit(128 + signum))
  try:
    return run(arguments)
  except (OSError, ValueError, RuntimeError) as error:
    print(f'OpenBao startup failed: {error}', file=sys.stderr)
    return 1
  except KeyboardInterrupt:
    return 130
  finally:
    signal.signal(signal.SIGTERM, previous)


if __name__ == '__main__':
  sys.exit(main())
