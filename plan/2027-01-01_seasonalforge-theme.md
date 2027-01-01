# SeasonalForge theme and template plan

## Recommendation

Build a small, version-pinned Forgejo customization bundle in `seasonal-forgetheme`: **SeasonalNet’s near-monochrome shell, adapted to a working software forge**. Ship `seasonal-dark` and `seasonal-light`, with dark as the proposed default because the existing SeasonalNet shell defaults to dark. Retain Forgejo’s navigation, authentication, repository layouts, editors, and semantic status colors.

Use plain CSS, Go template insertion points, and one homepage override. Do not port React, Next.js, Tailwind, or the shared shell package into Forgejo. No Forgejo source fork, new application server, runtime API dependency, or custom JavaScript is proposed.

Approval of this plan confirms the proposed direction and reuse/resizing of supplied branding. Implementation and deployment remain separate actions; this plan does not authorize production changes.

## Research findings

### Repository and deployment baseline

- `seasonal-forgetheme` is an empty Git repository on `main`, without commits, README, or repository-local `AGENTS.md`. Its initial working tree was clean.
- `../seasonalnet-web` was inspected directly, including its `AGENTS.md`, README, app styles, shared shell, and public branding. Its HEAD is `81d3813`, but it has substantial pre-existing uncommitted work. It was not modified. Findings describe the inspected working tree, not an assumed production deployment.
- Shared context was read from `../.agent-context/shared/seasonalnet.md`; no matching per-repository context directory was present for either repository.
- The public endpoint <https://git.seasonalnet.org/api/v1/version> returned `15.0.15+gitea-1.22.0`. The homepage’s asset version also identifies `15.0.15`.
- Public homepage HTML currently uses `data-theme="catppuccin-mocha-maroon"`, a long SeasonalForge application title, stock Forgejo homepage content and logo URLs, and default Forgejo metadata. This establishes an anonymous baseline only; authenticated settings and server configuration were not inspected.
- Forgejo explicitly labels template/resource customization unsupported and warns that upgrades can break it. Target **15.0.15 initially**, not the moving `latest` documentation, and require a compatibility check before every upgrade.

### SeasonalNet identity to carry across

Canonical inspected references:

| Reference | What it establishes |
| --- | --- |
| `../seasonalnet-web/AGENTS.md` | Black-and-white brand direction, concise operational copy, shared shell identity |
| `../seasonalnet-web/apps/www/src/app/globals.css` | Actual light/dark HSL tokens and `--radius: 0.9rem` |
| `../seasonalnet-web/apps/www/tailwind.config.ts` | Token interpretation and radius mapping; no custom font family declared |
| `../seasonalnet-web/packages/shell/src/components/theme-provider.tsx` | Dark default, system mode disabled |
| `../seasonalnet-web/packages/shell/src/components/site-header.tsx` | Compact brand, bordered header, approximately 60px minimum height, responsive navigation, visible focus treatment |
| `../seasonalnet-web/packages/shell/src/components/site-footer.tsx` | SeasonalNet and policy links, muted text and separators |
| `../seasonalnet-web/packages/shell/src/components/brand-mark.tsx` | Black/white wordmarks selected by the application theme |
| `../seasonalnet-web/apps/www/src/lib/site.ts` | Public Home, Docs, Git and other service destinations; this file has existing user changes |

Use these source values as the mapping baseline, not a new invented palette:

| Role | Light | Dark |
| --- | --- | --- |
| Canvas/card | `hsl(0 0% 100%)` | `hsl(240 10% 3.9%)` |
| Foreground | `hsl(240 10% 3.9%)` | `hsl(0 0% 98%)` |
| Primary | `hsl(240 5.9% 10%)` | `hsl(0 0% 98%)` |
| Primary foreground | `hsl(0 0% 98%)` | `hsl(240 5.9% 10%)` |
| Secondary/muted surface | `hsl(240 4.8% 95.9%)` | `hsl(240 3.7% 15.9%)` |
| Muted text | `hsl(240 3.8% 46.1%)` | `hsl(240 5% 64.9%)` |
| Border | `hsl(240 5.9% 90%)` | `hsl(240 3.7% 15.9%)` |

These are brand references, not proof that every resulting contrast pair passes. Adjust functional control borders, muted text and interaction states where measurement requires it.

### Supplied assets

`~/Documents/branding-assets/` contains four PNG files under `new/`, with transparency and no accompanying license, font, SVG, or brand-guide files:

| File | Dimensions | Intended use |
| --- | --- | --- |
| `sn-header-bow.png` | 800 × 200 | Black wordmark on a light surface |
| `sn-header-wob.png` | 800 × 200 | White wordmark on a dark surface |
| `sn-newlog-bow.png` | 512 × 512 | Black square mark |
| `sn-newlog-wob.png` | 512 × 512 | White square mark |

Pixel-channel inspection confirms black/white artwork with alpha, not solid background tiles. The two header files are **byte-identical** to `apps/www/public/brand/logo-black.png` and `logo-white.png`, respectively. This is one existing identity, not a competing redesign. The square assets include transparent padding; inspect optical size at 16px, 32px and the native 30px navbar slot before deriving icons.

Preserve originals and record checksums, provenance and intended surface in an asset manifest. Do not trace, redraw, upscale as fake vector artwork, or introduce a new SeasonalForge logo. Confirm redistribution terms before publication. `seasonalnet-web` declares AGPL-3.0-only; preserve applicable attribution/license requirements if copying implementation, not merely referencing its appearance.

## Proposed visual direction

A calm, compact workspace with an identifiable SeasonalNet mark and wordmark, neutral surfaces, fine separators, and a high-contrast primary action. Design dials: **energy 1/5, rhythm 2/5, motion 1/5**. Identity comes from the supplied artwork, restrained typography, inverted monochrome actions and the site-family footer, not decorative graphics.

- Use system sans-serif for interface text and retain Forgejo’s monospace/code fonts. No external font requests.
- Apply the shell’s soft radius to standalone panels and homepage sections, but use smaller radii for inputs/buttons and preserve dense table/diff geometry.
- Keep repository content wide. Do not apply the website’s `max-w-6xl` container globally or turn file lists, issues and diffs into oversized cards.
- Keep the native navbar as the sole application navigation. Add Home and Docs through its extension hook, rather than stacking a second site header above it. Retain native mobile collapse, account menus and notifications.
- Preserve colored diffs, syntax highlighting, ANSI logs, checks, warnings, destructive controls, user labels and avatars. Monochrome is the **brand chrome**, not a blanket grayscale filter. Status must also remain identifiable through text/icons.
- Keep the native footer, language selector, API and license links and Forgejo attribution. Add compact site-family/policy links; do not transplant the website’s full four-column footer onto every repository page.
- No decorative animation or backdrop blur is required. Preserve reduced-motion behavior and visible keyboard focus.

### Homepage composition

Replace installation marketing with a useful public entrance:

1. Existing SeasonalNet wordmark, a text heading `SeasonalForge`, and the proposed description: “SeasonalNet’s public software forge.”
2. A prominent **Browse repositories** link to the native explore view and a native-compatible **Sign in** link where appropriate.
3. A small supporting area linking to SeasonalNet and Docs. No fake activity feed, repository counts, uptime promises, featured-project claims or registration CTA unless the deployed registration policy permits it.

Preserve the signed-in dashboard route and navigation. Do not query the Forgejo API from the landing page just to populate decorative content.

## Implementation steps and principal files

### 1. Establish compatibility and asset provenance

Create `README.md`, `AGENTS.md`, `DESIGN.md`, `docs/compatibility.md`, `docs/asset-manifest.md` and `docs/deployment.md`. Record Forgejo version, upstream template paths/checksums, copied-source notices, brand tokens, and which files are shipped.

Before coding, confirm the operator’s actual `CustomPath`, `CustomConf`, deployment packaging and any existing customization files. Do not assume a Docker volume path or overwrite an existing custom directory. Extract the relevant upstream templates from the exact deployed binary, or verify them against tag `v15.0.15`.

Retain the four supplied PNG originals under `assets/source/`. Produce only necessary derivatives through a documented, pinned image command. For required `.svg` asset endpoints, prefer an owner-supplied genuine vector; otherwise an explicitly documented SVG wrapper embedding the supplied raster is acceptable, not a claimed vector conversion. Validate the wrapper against the real browser/CSP before accepting it.

Use a contrast-safe square tile for favicon/social fallbacks, independent of browser theme. In custom homepage markup, switch wordmarks using the **selected Forgejo theme**, not OS preference alone. Keep the existing navbar’s square logo accessible and visible in light, dark and retained third-party themes. Do not replace default user or repository avatars as a side effect of generating logos.

### 2. Implement selectable themes

Create:

- `custom/public/assets/css/theme-seasonal-dark.css`
- `custom/public/assets/css/theme-seasonal-light.css`
- `custom/public/assets/css/seasonalforge.css`
- `custom/public/assets/img/seasonalforge/` for named brand assets
- Only required native image replacements under `custom/public/assets/img/`, including logo/favicon endpoints and social/touch derivatives.

Each selectable theme imports its corresponding **served, compiled** Forgejo theme, then overrides verified neutral/primary variables and scoped component treatments. Do not copy upstream source CSS with unresolved build-time imports into the bundle.

Map the complete primary/secondary ramps and alpha variants, not just `--color-primary`, plus canvas, panels, menus, inputs, text, nav, footer and interaction colors. Preserve upstream semantic/code variables. The pinned source confirms `--is-dark-theme` and `color-scheme`; set the correct light/dark values and test contrast for primary badges and buttons.

Use `seasonalforge.css` for narrowly scoped shared structure and homepage classes, with custom selectors prefixed `sf-`. Avoid global element resets and blanket `!important`. Load it once through the head insertion template. No auto/system theme is needed for the first release; use native Forgejo appearance preferences.

### 3. Add the smallest template surface

| File | Purpose |
| --- | --- |
| `custom/templates/custom/header.tmpl` | Load shared structural CSS using Forgejo asset helpers and a bundle-specific cache version |
| `custom/templates/custom/extra_links.tmpl` | Home and Docs links inside native responsive navigation |
| `custom/templates/custom/extra_links_footer.tmpl` | SeasonalNet and policy destinations, compact enough for mobile |
| `custom/templates/home.tmpl` | Branded public entrance while preserving the version-matched base head/footer and main landmark |

Keep all core navbar, account, login, repository, issue, pull-request, admin and editor templates untouched. Use native escaping, locale helpers where applicable, `AppSubUrl` for internal links and `AssetUrlPrefix` for assets. Preserve application scripts and HTMX navigation behavior. Do not use DOM-rewriting scripts, unsafe template helpers, or production variable dumps.

### 4. Package and document configuration

Add `config/app.ini.example` as a **merge fragment**, never a replacement production configuration:

- `APP_NAME = SeasonalForge` is proposed; put descriptive copy in metadata/homepage, not every document title.
- `[ui] DEFAULT_THEME = seasonal-dark` and append both new identifiers to the operator’s existing `THEMES` list. Retain existing themes and user choice during rollout; do not silently remove Catppuccin.
- `[ui.meta] AUTHOR` and `DESCRIPTION` identify SeasonalNet accurately.
- Keep `[server] LANDING_PAGE = home` where already configured; confirm before changing it.
- Optionally disable footer template timing through `[other] SHOW_FOOTER_TEMPLATE_LOAD_TIME`, with operator approval, rather than hiding it with CSS. Do not change unrelated footer settings.

Publish a deterministic archive of the `custom/` subtree plus documentation/checksums when publication is separately authorized. A small Makefile should provide validation and packaging entrypoints; no frontend framework build is necessary. If CI is added, use `[node24, normal, general]` for browser tests and no publishing/deployment job without authorization.

### 5. Validate against a disposable Forgejo instance

Add a version-pinned local test fixture and focused browser tests, for example `tests/theme.spec.ts`, plus a disposable seeded public/private repository, issue, PR and log content. Run real Forgejo, not a static mock of its templates. Never attach the fixture to production data or credentials.

Acceptance checks:

- Both themes render home, Explore, repository tree/README, code, unified and split diff, issues/PRs, login/error states, settings and Actions logs without template errors or missing assets.
- Anonymous and signed-in navigation, account dropdowns, mobile menu, notifications, theme persistence and signed-in dashboard retain native behavior.
- No document overflow at 360px, 768px and 1440px; code/diff/table regions may scroll locally. Test long names, empty repositories, errors and 200% zoom.
- Keyboard focus remains visible; controls have accessible names, usable target sizes and native behavior. Measure normal text at 4.5:1, large text at 3:1, and meaningful controls/focus indicators at 3:1 where applicable.
- Logos remain legible in both new themes and at least the current Catppuccin theme; favicon, touch icon and Open Graph image load and have correct dimensions.
- Semantic colors and syntax/log content remain readable; no information is removed by monochrome styling.
- Screenshot representative views in both themes; inspect dropdowns/modals and HTMX page transitions for stacking/style regressions. Record click-through results and console/network errors.
- CSS/static tests check asset references, supported theme identifiers, forbidden external imports/scripts and the narrow override inventory. Template drift checks compare against the pinned release; browser rendering is the authoritative integration check.
- Run applicable formatting/lint/unit/browser checks and `git diff --check`. Do not claim visual acceptance from a successful package command alone.

Before implementation, run the Modern Web Guidance focused searches for theme colors and accessible focus, retrieving applicable guidance. Its npm CLI was not run during this read-only planning session; no dependency installation was attempted.

## Rollout and upgrade procedure

1. Inventory and back up existing custom files and only the relevant configuration keys; keep secrets out of this repository.
2. Test on a disposable/staging instance matching the production binary. Reconfirm version immediately before deployment.
3. Install the new bundle into the resolved custom path without deleting unrelated customizations. Merge the configuration fragment and restart Forgejo under the operator’s normal process.
4. Check anonymous and authenticated smoke paths, asset caching, theme selection and server logs. A custom bundle cache version is necessary because Forgejo’s asset version may not change when only this bundle changes.
5. Roll back by restoring the previous custom files and relevant settings, then restarting. No database changes or migrations are part of the theme.
6. For every Forgejo update, review upstream changes to overridden templates and theme variables, rebase the small overrides and rerun the matrix before promotion. Never represent unsupported templates as upgrade-stable.

## Decisions and limits

Plan approval selects the proposed dark-default/light-alternative direction, compact native header/footer integration and homepage replacement. Asset redistribution terms, actual server paths, existing overrides and deployment mechanism must be confirmed before packaging for distribution or rollout.

Not included: new logo artwork, automatic system theme, website shell rewrite, authentication changes, mail templates, avatar replacement, announcements service, production deployment, or Forgejo upgrades.

Planning quality gate: **PASS for research-backed scope**: identity references and asset equivalence verified; proposed copy and links have named sources; no artwork or application code generated; upgrade and accessibility gates are explicit. **Runtime/visual gate remains unexecuted**, because this deliverable is a plan, not a completed theme. No build, unit tests, browser tests or screenshots were run. The public fetches verified version, HTML and compiled CSS only, not authenticated behavior or deployed filesystem state.

## Upstream sources checked

- [Live version endpoint](https://git.seasonalnet.org/api/v1/version) and [public homepage](https://git.seasonalnet.org/)
- [Forgejo 15 customization guide](https://forgejo.org/docs/v15.0/contributor/customization/)
- [Forgejo 15 configuration reference](https://forgejo.org/docs/v15.0/admin/config-cheat-sheet/)
- [Administrator warning about unsupported overrides](https://forgejo.org/docs/latest/admin/advanced/customization/)
- Pinned `v15.0.15` source: [home.tmpl](https://codeberg.org/forgejo/forgejo/raw/tag/v15.0.15/templates/home.tmpl), [head.tmpl](https://codeberg.org/forgejo/forgejo/raw/tag/v15.0.15/templates/base/head.tmpl), [head_style.tmpl](https://codeberg.org/forgejo/forgejo/raw/tag/v15.0.15/templates/base/head_style.tmpl), [head_navbar.tmpl](https://codeberg.org/forgejo/forgejo/raw/tag/v15.0.15/templates/base/head_navbar.tmpl), [dark theme](https://codeberg.org/forgejo/forgejo/raw/tag/v15.0.15/web_src/css/themes/theme-forgejo-dark.css)

The attempted GitHub mirror URLs returned 404; authoritative Codeberg tag URLs succeeded. No repository contents or local assets were uploaded to external services.
