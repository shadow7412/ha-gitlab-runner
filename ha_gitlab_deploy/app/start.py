#!/usr/bin/python3
"""Start the official GitLab shell runner using HA options."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

import tomlkit

def configure_clone_url(config, clone_url):
    """Apply the native clone setting in place without re-registering or losing rotated credentials."""
    document = tomlkit.parse(config.read_text())
    changed = False
    for runner in document.get('runners', []):
        if clone_url and runner.get('clone_url') != clone_url:
            runner['clone_url'] = clone_url
            changed = True
        elif not clone_url and 'clone_url' in runner:
            del runner['clone_url']
            changed = True
    if changed:
        with tempfile.NamedTemporaryFile(mode='w', dir=config.parent, delete=False) as stream:
            candidate = Path(stream.name)
            try:
                stream.write(tomlkit.dumps(document))
                stream.flush()
                candidate.chmod(0o600)
                candidate.replace(config)
            finally:
                candidate.unlink(missing_ok=True)

def configure(options, working, *, run=subprocess.run):
    """Register once; persist normal GitLab Runner config and rotated credentials."""
    url, token = options['gitlab_url'], options['runner_token']
    if not url or not token:
        raise ValueError('GitLab URL and runner authentication token are required')
    working.mkdir(mode=0o700, exist_ok=True)
    config = working / 'config.toml'
    registration = working / 'registration.sha256'
    # No inherited Supervisor token or runner registration token in job env.
    env = {'PATH': '/usr/local/bin:/usr/bin:/bin', 'HOME': str(working), 'LANG': 'C.UTF-8'}
    identity = hashlib.sha256(json.dumps([url, token]).encode()).hexdigest()
    if not config.exists() or not registration.exists() or registration.read_text().strip() != identity:
        # Register into a temporary config so failed registration cannot replace a
        # working installation. GitLab handles the standard runner protocol.
        with tempfile.TemporaryDirectory(dir=working) as temp:
            temp = Path(temp)
            candidate = temp / 'config.toml'
            run(['gitlab-runner', 'register', '--non-interactive', '--config', str(candidate),
                 '--executor', 'shell', '--name', 'home-assistant-deploy'],
                env=dict(env, CI_SERVER_URL=url, CI_SERVER_TOKEN=token), check=True,
                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            candidate.chmod(0o600)
            candidate.replace(config)
            system_id = temp / '.runner_system_id'
            if system_id.exists():
                system_id.replace(working / '.runner_system_id')
        registration.write_text(identity + '\n')
        registration.chmod(0o600)
    configure_clone_url(config, options.get('clone_url') or '')
    args = ['gitlab-runner', 'run', '--config', str(config), '--working-directory', str(working)]
    return args, env

def main():
    try:
        options = json.loads(Path('/data/options.json').read_text())
        args, env = configure(options, Path('/data/runner'))
        os.execvpe(args[0], args, env)
    except (ValueError, OSError, subprocess.CalledProcessError, KeyError, tomlkit.exceptions.TOMLKitError):
        # Do not print config, token, or token-bearing registration diagnostics.
        print('Runner startup failed. Check the GitLab instance URL, optional clone URL, registration token and connectivity.', file=sys.stderr)
        return 1

if __name__ == '__main__':
    raise SystemExit(main())
