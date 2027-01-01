# Versioning

Version is derived from Git tags. `tools/version.py` is the single source.
`package.json` carries no version. `pyproject.toml` keeps a static
`0.1.0` placeholder because uv 0.14.0 requires one for virtual projects;
it is never authoritative and must not be bumped for releases.

```sh
make version            # print the derived version
python3 tools/version.py --docker-tag   # Docker-safe tag for the browser image
```

Rules:

- Release tags are `v<major>.<minor>.<patch>` (SemVer). Tagging a commit is
  the release action; there is no separate version bump commit.
- An exact tag yields `1.2.3`. Commits after the nearest tag yield
  `1.2.3.dev<N>+<short-sha>`. Before any tag, the version is
  `0.0.0.dev<N>+<short-sha>`. A dirty working tree appends `+dirty`.
- `SEASONAL_FORGETHEME_VERSION` overrides derivation for tests and hermetic
  builds only; it must be a valid derived version.
- `make package` names the archive from the derived version
  (`seasonal-forgetheme-1.2.3.tar.gz`, development builds use `-dev<N>`).
- The browser image tag uses the Docker-safe form of the derived version.
- The CSS cache key in `custom/templates/custom/header.tmpl`
  (`0.1.0-footer4`) is an asset cache key, not the release version; bump it
  when deployed CSS/assets change, not when a tag is cut.

CI checks the derivation on every push/PR (`make version` in the regular job).
