# seasonal-forgetheme

SeasonalNet branding for **Forgejo 15.0.15**: selectable `seasonal-dark` and `seasonal-light` themes, a public landing page, and a responsive SeasonalNet SPA-style footer.

This is a customization bundle, not a Forgejo fork or a separate web application. It adds no runtime JavaScript, external fonts or API requests. Native navigation, authentication, editors, repository layouts, semantic colors and user theme choices stay with Forgejo.

| Seasonal dark                                                  | Seasonal light                                                   |
| -------------------------------------------------------------- | ---------------------------------------------------------------- |
| ![SeasonalForge dark homepage](docs/screenshots/home-dark.png) | ![SeasonalForge light homepage](docs/screenshots/home-light.png) |

Mobile views: [dark](docs/screenshots/home-mobile-dark.png) · [light](docs/screenshots/home-mobile-light.png)

**Status:** source, lockfiles, offline tests and the disposable browser harness are implemented. The baseline browser matrix passed 28/28 tests before the current homepage/footer/icon refinements; rerun it after visual changes and complete staging review before deployment. Do not deploy on the strength of offline checks alone.

## Contents

- `custom/`: merge into the operator-confirmed Forgejo CustomPath.
- `assets/source/`: unchanged SeasonalNet artwork and separately licensed Forgejo logos.
- [SeasonalNet artwork license](LICENSES/SeasonalNet-CC-BY-SA-4.0.txt): CC BY-SA 4.0 International.
- `tools/`: reproducible asset generation, checks, disposable server fixture and local archive creation.
- `tests/`: offline unit checks and real-server Playwright tests.
- [Design](DESIGN.md), [asset provenance](docs/asset-manifest.md), [compatibility](docs/compatibility.md), [deployment](docs/deployment.md), [versioning](docs/versioning.md), and [validation status](docs/validation.md).
- [Configuration merge fragment](config/app.ini.example). Never replace a production `app.ini` with this example.

## Development

Use Node.js 24+, pnpm 12.31.0, uv 0.14.0 and Python 3.11+. JavaScript dependencies are declared in `package.json`; Python build dependencies are declared in `pyproject.toml`'s `dev` group. Generate and review both lockfiles in an environment with registry access before frozen installs or Docker builds.

```sh
pnpm install
uv lock
pnpm install --frozen-lockfile
uv sync --locked --group dev
make assets test quality
```

Version is derived from Git tags (`make version`; see [versioning](docs/versioning.md)); manifests carry no version. `make security` runs Gitleaks (pinned 8.30.1 in CI) plus quality/test. CI for both Forgejo and GitHub runs the regular gates and the Docker browser matrix.

Do not hand-edit either lockfile. Use pnpm for JavaScript and `uv lock` / `uv sync` for Python. Normal installs should use the frozen/locked commands after both lockfiles are checked in.

Headless browser tests run in a pinned Playwright Docker image so Chromium and its system libraries do not need a host installation:

```sh
make test-browser
make test-browser-subpath
```

The first browser run requires Docker daemon access to build and run `docker/browser.Dockerfile`. Docker caches are local to that engine. Forgejo 15.0.15 is downloaded and checksum-verified inside the disposable container. Screenshots/logs and the checksum-verified Catppuccin comparison stylesheet use `.artifacts/` and `.cache/` bind mounts. The instance state and temporary credentials are removed on normal shutdown. The fixture never connects to an existing or production server. The fixture refuses other theme names/subpaths and never attaches to an existing server.

`make test-browser` runs twice, with dark and light anonymous defaults. Use `make test-browser-subpath` for the subpath matrix. No retries or skipped tests are configured. Screenshots and diagnostics go under ignored `.artifacts/` (including Playwright's `.artifacts/test-results/`). Fixture credentials are temporary, local-only and removed at shutdown; do not publish test artifacts blindly.

`make compatibility` checks exact-tag upstream source hashes over the network. `make package` runs quality/unit checks and creates a deterministic **local** source/bundle archive in `dist/`; it does not assert browser acceptance, publish or deploy. Packaging intentionally requires a package-manager-generated lockfile.

## Licensing and distribution

Original repository-authored code is licensed under GNU AGPL version 3 only; see [LICENSE](LICENSE). This does not relicense Forgejo or its copied template material, which remains under its upstream GPL version 3 license in `LICENSES/Forgejo-GPL-3.0.txt`, as explained in [NOTICE.md](NOTICE.md). SeasonalNet branding artwork and its generated copies are licensed under Creative Commons Attribution-ShareAlike 4.0 International; see [LICENSES/SeasonalNet-CC-BY-SA-4.0.txt](LICENSES/SeasonalNet-CC-BY-SA-4.0.txt) and the asset manifest. This does not grant a trademark license. No React implementation from `seasonalnet-web` was copied.

Forgejo calls template/resource customization unsupported. Pin the release, keep the override inventory small and rerun staging acceptance before every upgrade.
