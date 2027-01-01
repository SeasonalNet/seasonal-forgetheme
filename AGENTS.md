# seasonal-forgetheme

Read `README.md`, `DESIGN.md`, and `docs/compatibility.md` before changing the bundle.
The approved scope is `plan/2027-01-01_seasonalforge-theme.md`.

- Target Forgejo 15.0.15. Do not fork Forgejo or replace core navigation/auth templates.
- Ship plain CSS and Go templates under `custom/`; no runtime JS, external fonts or APIs.
- Preserve semantic colors, native workflows, user themes, avatars and repository widths.
- Original brand PNGs under `assets/source/` are immutable; use the documented generator.
- Keep generated image artifacts synchronized with sources using `make assets`.
- Never edit production configuration or deploy, commit, push or publish without explicit authorization.
- Tests use only disposable local data. Never reuse production credentials or data.
- Version is Git-tag-derived (`tools/version.py`); never add a version to `package.json`/`pyproject.toml`. Release by tagging `v<major>.<minor>.<patch>`.
- Run `make quality`, `make test`, and `make test-browser` for relevant changes. Run `make version` and `make security` (Gitleaks) for version/security changes. Report unavailable checks honestly.
- CI/security workflows live in `.forgejo/workflows/` and `.github/workflows/` (CI + Security each). Forgejo jobs use `[docker, normal, general]` / `[docker, normal, builder]`; GitHub jobs use `ubuntu-latest`. Keep both running the regular gates plus the Docker browser matrix.
- Before Forgejo upgrades, verify the upstream checksums and rerun the real-server browser matrix.
