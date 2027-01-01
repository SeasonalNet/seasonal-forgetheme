# Compatibility

Target: **Forgejo 15.0.15**, observed publicly at SeasonalForge during research. The public API returned `15.0.15+gitea-1.22.0`. Reconfirm the deployed binary before rollout; no production CustomPath, configuration file or deployment packaging was inspected.

Forgejo labels resource/template customization unsupported and regularly changes its templates. This bundle is not declared compatible with another release until tested against it.

## Interface inventory

Five template files are supplied:

| File                                       | Dependency                                                                                                            |
| ------------------------------------------ | --------------------------------------------------------------------------------------------------------------------- |
| `templates/home.tmpl`                      | Native base/head and base/footer, AppSubUrl, AssetUrlPrefix, IsSigned and locale helper                               |
| `templates/custom/header.tmpl`             | Head insertion after native styles                                                                                    |
| `templates/custom/extra_links.tmpl`        | Native navbar extension, including mobile layout                                                                      |
| `templates/custom/extra_links_footer.tmpl` | Policy links within the custom footer                                                                                 |
| `templates/base/footer_content.tmpl`       | SPA-style footer; preserves language-menu markup, license/API links, attribution and native version/timing conditions |

Core navbar, login/account, repository, editor, issue, PR and admin templates are not replaced. Head/footer wrappers and native scripts remain intact. The homepage does not intercept the signed-in dashboard.

The language dropdown retains Forgejo's locale URLs and change handler. A hidden locale-value input makes Forgejo 15.0.15 initialize it as a named combobox/listbox with option children, rather than a menu trigger with no accessible children when collapsed. No custom runtime JavaScript is added.

Selectable themes import the served compiled `theme-forgejo-dark.css` and `theme-forgejo-light.css`, not unresolved source imports. Only neutral/primary variables and narrowly scoped primary label treatment change. The few `!important` declarations counter upstream important primary-label backgrounds, not arbitrary specificity.

Shared structural CSS is loaded once with cache key `0.1.0-footer4`. Bump this version when changing deployed CSS/assets, including image URL versions if necessary. Forgejo's own asset version does not track this repository.

## Drift evidence

`upstream.lock.json` records SHA-256 hashes of the exact-tag homepage, base head/style/navbar/footer and footer-content template, both theme source files and license. The Linux amd64 binary SHA-256 is pinned there and in the fixture.

```sh
make compatibility
```

This verifies source retrieval, not runtime behavior. At upgrade time compare the candidate release with those files, review variable additions/removals and every custom-template call, update the baseline only after review, and run the browser matrix at root and subpath. Do not update hashes merely to silence a mismatch.

Sources: [15.0 customization](https://forgejo.org/docs/v15.0/contributor/customization/), [configuration](https://forgejo.org/docs/v15.0/admin/config-cheat-sheet/), and the [pinned source tag](https://codeberg.org/forgejo/forgejo/src/tag/v15.0.15).

## Remaining acceptance

The disposable real-server browser matrix passed 28/28 tests at root and `/forge` before the current homepage/footer/icon refinements. Rerun Chromium/Forgejo startup, native appearance persistence, mobile menus and third-party theme rendering after these changes. CSP behavior and HTMX transitions remain unverified.

The disposable fixture creates repositories, an issue and PR but does not start a CI runner. Its Actions check covers the empty Actions page, not actual console streaming/log rows. A real disposable job with ANSI output must be reviewed on staging in both themes before release. Screen-reader behavior, Safari/Firefox and actual browser 200% zoom are also manual acceptance items; the automated narrow-viewport test is a reflow proxy, not proof of zoom behavior.
