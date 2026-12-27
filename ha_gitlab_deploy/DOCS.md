# GitLab Runner for Home Assistant

The ordinary GitLab Runner shell executor, packaged as a Home Assistant OS app.
It is useful for deploying your own integrations directly into Home Assistant.
Use your other runners for builds and tests; tag only the HA deployment jobs
`ha-deploy`.

## Install

1. Add `https://github.com/shadow7412/ha-gitlab-runner` in the Home Assistant app store, then install GitLab HA
   Deployment Runner.
2. In GitLab create a **project runner** with tag `ha-deploy`, turn **Run
   untagged jobs** off and turn **Protected** on. Assign trusted private
   projects via ordinary GitLab runner settings. The app contains no project
   or integration whitelist. Modern runner authentication tokens obtain
   their tag and scope settings from GitLab; the app does not override them.
3. Enter the GitLab instance URL and runner authentication token in the app
   Configuration tab, then start the app. Prefer HTTPS with a trusted
   certificate to avoid transmitting credentials in cleartext. The token is
   used for registration without being echoed; normal GitLab Runner state is
   persisted in app data and reused on restart.
4. If GitLab advertises a repository URL that this runner should not use,
   optionally enter the **Git clone URL override** as an alternate GitLab
   base URL. It sets GitLab Runner's native
   [clone_url](https://docs.gitlab.com/runner/configuration/advanced-configuration/#how-clone_url-works)
   for repository clone/fetch; leave blank for default behavior. The instance
   URL controls the runner API and artifact requests. This override does not
   change Git LFS endpoints or arbitrary URLs in CI scripts. Use trusted HTTPS
   when available: HTTP transmits GitLab credentials and data unencrypted.
   Saving only the clone override does not re-register the runner.
5. Add a job such as:

```yaml
deploy_ha:
  stage: deploy
  tags: [ha-deploy]
  rules:
    - if: '$CI_COMMIT_REF_PROTECTED == "true"'
      when: manual
    - when: never
  script:
    - mkdir -p /homeassistant/custom_components/example
    - rsync -a custom_components/example/ /homeassistant/custom_components/example/
```

Builds/test jobs run elsewhere. This example just demonstrates the ordinary
shell and config mount; choose your own exact versioned artifact, validation,
backup and rollback steps. Confirm Home Assistant configuration and restart
Core separately when desired.

## Trust boundary

This is a **trusted shell runner**, not a sandbox. Jobs run as root *inside the
normal app container*, to match permissions of HA Core-created files. They can
read or modify all of the mounted Home Assistant config, including secrets.
A job can use the runner's state/token and ordinary container network access.
Installed integrations execute with Core's authority after loading. Only assign
projects and maintainers whose CI code you would trust with this access.
Never use this runner for untrusted merge requests or public contributions.

The app uses the standard protected HA app container. It requests no Docker
socket, host PID/network, extra capabilities, hardware, host mounts, SSH
credentials, or Supervisor/Core API permissions. It never changes ownership
or permissions of the HA configuration tree. It does not restart Core.

Runner tags and protected refs are normal GitLab controls, not a sandbox.
Changing the app's registration options registers the new runner identity;
retire the prior identity in GitLab when replacing it. Normal token rotations
are handled by GitLab Runner. Do not publish tokens or runner data.

## Development

This draft uses the official runner image pinned to 19.6.3 (use a matching
major/minor for your GitLab server). Python reads HA options, applies the optional native clone URL, and invokes
GitLab Runner. The app includes rsync, jq and unzip for typical deployment jobs.
Tests simulate registration without contacting any GitLab server (requires Python packages PyYAML and tomlkit):

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests -v
```

Actual HA OS image build, aarch64/amd64 runtime, protected app permissions,
runner registration and live deployment require independent installation
validation.

References: [GitLab shell executor](https://docs.gitlab.com/runner/executors/shell/),
[security](https://docs.gitlab.com/runner/security/),
[registration](https://docs.gitlab.com/runner/register/),
[HA app configuration](https://contributors.home-assistant.io/apps/reference/configuration/).
