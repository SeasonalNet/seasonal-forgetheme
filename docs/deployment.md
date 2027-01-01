# Build, test and deploy

## Local prerequisites

Use Node 24+, pnpm 12.31.0, uv 0.14.0 and Python 3.11+. The runtime payload needs no Node or Python process. JavaScript dependencies live in `package.json`; the Python build dependency is in `pyproject.toml`'s `dev` group. Generate and review both `pnpm-lock.yaml` and `uv.lock` in an environment with registry access; this sandbox has neither a valid project lock nor PyPI DNS.

Never hand-create or normalize either lockfile. Use each package manager for its own project:

```sh
pnpm install
uv lock
# Once both generated lockfiles are checked in:
pnpm install --frozen-lockfile
uv sync --locked --group dev
uv run --locked --group dev python -m unittest discover -s tests -p 'test_*.py'
PATH="$PWD/.venv/bin:$PATH" make quality test
```

The disposable fixture uses the current Catppuccin asset for compatibility comparison. `make test-browser` runs `tools/prepare_browser_fixture.py`, which downloads the test-only stylesheet and the checksum-pinned Forgejo 15.0.15 binary when no valid cached copies exist, verifies SHA-256 `1d4850b929dcaec396358912550a50684565397f7877c2df2d2f49e767004e16` and `aa6bd5f5705836f849205bf9784a57e6beb44320b6ba3f0cb7c6174ca7d64921`, and atomically installs both under `.cache/`. The binary is copied into the container's prepared input cache so the runtime test does not depend on container access to Codeberg.

Headless browser checks run inside the pinned Playwright image declared in `docker/browser.Dockerfile`. The commands build the image, then run dark/light browser suites with `.cache/` and `.artifacts/` mounted from the worktree:

```sh
make test-browser
FORGEJO_SUB_URL=/forge make test-browser-subpath
```

The Docker engine must be available to the invoking user. On Linux amd64, the fixture downloads `forgejo-15.0.15-linux-amd64` from the official Codeberg release and verifies SHA-256 `aa6bd5f5705836f849205bf9784a57e6beb44320b6ba3f0cb7c6174ca7d64921` before execution. The container does not use a host/production daemon or connect to an existing Forgejo service.

The fixture listens on loopback port 3218, uses a unique temporary directory, generates local credentials, and seeds public/private/empty repositories, code, an issue and PR through the real API. The Playwright web-server deadline is two minutes; failures print `.artifacts/forgejo.log`. It cleans up its own server and state on normal shutdown. An occupied port must be resolved by the operator; never stop unrelated services. Do not expose the fixture to the network. Playwright disables Chromium's nested sandbox inside the enclosing build sandbox; this is a local test-launch setting, not a production security change.

Do not publish ignored artifacts blindly: `.artifacts/fixture.json` temporarily contains disposable credentials. Normal cleanup removes it. On interruption, remove only this run's known temporary resources, never arbitrary databases or caches.

## Acceptance before rollout

Both themes must pass unit/static/browser checks at root and subpath, and screenshots must be reviewed. Check long names, empty/error states, actual 200% zoom, keyboard navigation, menus/modal focus, diff styles, editing, theme persistence, logos/favicon/social image, native footer and retained Catppuccin. Verify the deployed CSP permits the embedded-raster SVG. Run a disposable CI job with ANSI logs on staging; the fixture does not supply a runner or prove streamed-log rendering.

`make compatibility` verifies pinned upstream source hashes. `make package` runs quality and unit checks and creates `dist/seasonal-forgetheme-<derived-version>.tar.gz` (Git-derived, see [versioning](versioning.md)) plus its SHA-256. It includes editable source, tests, license texts, notices, the pnpm lock and browser Dockerfile with sorted paths, fixed modes, owners and timestamps. It never publishes. Repository-authored work is AGPLv3-only; Forgejo material remains separately GPLv3. Confirm branding redistribution rights before distributing a public archive.

## OCI one-shot installer

The repository also builds `docker/deploy.Dockerfile`, a scratch-based, network-disabled installer for only `public/**` and `templates/**`. Build the manifest and image locally with `make deploy-image`; the image is non-root and uses a receipt plus an atomic pending journal under the mounted state directory. `version` prints the buildstamp embedded in the Go executable.

The buildstamp and OCI labels include the Git-derived version, commit SHA, UTC build time, build host, build-host kernel and Go toolchain. CI should pass these values explicitly; the Make target derives local values from the current host. The image has no registry credentials and is not published by local builds.

Tagged releases publish the validated image only after the regular, Docker/browser and Gitleaks jobs succeed. Forgejo publishes `registry.lan.seasonalnet.org/seasonalnet/seasonal-forgetheme:<derived-version>` to Harbor; GitHub publishes `ghcr.io/seasonalnet/seasonal-forgetheme:<derived-version>` to GHCR. The workflow logs the registry digest. Deploy the version tag from the corresponding release rather than relying on `latest`.

`examples/compose.theme.yaml` and `examples/kubernetes.theme.yaml` are integration examples, not drop-in production manifests. Mount only the Forgejo CustomPath `public` and `templates` directories plus a dedicated writable state directory. Verify the actual Forgejo UID/GID, paths and volume permissions first; do not mount the whole custom directory. Compose runs the installer before Forgejo with `service_completed_successfully`. Kubernetes runs a one-shot Job; an operator must sequence Forgejo after Job success and account for PVC ownership and K3s storage-provider behavior.

Upgrade and downgrade are both reconciliations against the new manifest. Unchanged files owned by the previous receipt may be replaced or pruned; unmanaged collisions and operator drift fail closed. To roll back, run the previous image tag against the same mounts. `uninstall` removes only unchanged files recorded by the receipt. A pending journal requires operator recovery rather than an automatic retry. These examples do not deploy, mutate production infrastructure or manage registry publication.

## Operator-confirmed installation

Production paths and existing overrides are unknown. Obtain CustomPath and CustomConf through `forgejo help` or Site Administration, and inspect the deployment's actual mounts/service settings. Do not assume a Docker layout.

1. Reconfirm binary version and inventory existing custom templates/assets and relevant configuration values.
2. Back up existing files and relevant settings using the operator's normal process. Keep configuration backups/secrets outside this repository.
3. Compare each bundle destination with existing customizations. Merge deliberately; never replace the entire custom directory or blindly overwrite an existing hook.
4. Install the `custom/` subtree relative to the actual CustomPath. Preserve ownership and modes appropriate to the service.
5. Merge individual entries from `config/app.ini.example`. Append `seasonal-dark,seasonal-light` to the **complete existing** THEMES list, including Catppuccin and any accessibility themes. Do not replace user preferences or change registration/authentication policy.
6. Apply the proposed short application name and accurate metadata only after reviewing the current values. Preserve the current landing-page policy unless intentionally selecting home. Footer timing is an optional configuration change, not a CSS hide.
7. Restart using the existing service/deployment mechanism. Check anonymous and signed-in paths, assets, appearance settings, native actions and server logs.

Only the payload is deployed, not the source tooling, fixture data or tests. This repository contains no automated production installer because paths/ownership/merge decisions are operator-specific.

## Cache and rollback

Native Forgejo assets are versioned with Forgejo itself. Custom shared CSS uses its own cache key (`0.1.0-footer4`); bump it when deployed CSS/assets change, not on a release tag. Theme imports and replaced native image paths can remain cached without a Forgejo version change: invalidate those specific URLs in the existing proxy/browser cache, or use the deployment's documented asset-cache strategy. Do not assume restarting purges client caches.

Roll back by restoring only this rollout's previous files and changed configuration keys, restarting, and repeating smoke checks. Leave unrelated customizations untouched. There are no database migrations or persistent data mutations in a theme rollout.

For every Forgejo upgrade, rebase the small template overrides against the new release, review theme-variable changes and rerun staging acceptance before promotion.
