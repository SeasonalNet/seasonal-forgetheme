# Notices and publication prerequisites

## Forgejo

The homepage and footer-content overrides adapt Forgejo `v15.0.15/templates/home.tmpl` and `templates/base/footer_content.tmpl` for SeasonalForge, retaining native template calls, controls and conditional helpers. Upstream source is available at <https://codeberg.org/forgejo/forgejo/src/tag/v15.0.15>. Forgejo's pinned LICENSE contains GNU GPL version 3 and is reproduced unchanged in `LICENSES/Forgejo-GPL-3.0.txt`. This notice does not assert a broader “or later” grant not established for the copied material.

The themes import Forgejo's served compiled CSS. That upstream CSS, JavaScript and font content is not vendored into the production bundle; Forgejo retains its own license notices and attribution. The separately supplied Forgejo branding PNGs are identified below. Do not remove native “Powered by Forgejo” or license links.

## Forgejo logo artwork

`assets/source/forgejo-black.png` and `forgejo-white.png`, copied unchanged to `custom/public/assets/img/seasonalforge/`, are by [Caesar Schinas](https://caesarschinas.com/) and licensed under [Creative Commons Attribution-ShareAlike 4.0 International](https://creativecommons.org/licenses/by-sa/4.0/). Source: [Forgejo governance branding](https://codeberg.org/forgejo/governance/src/branch/main/branding/README.md). No pixel alterations were made. Their source URLs and checksums are recorded in `docs/asset-manifest.md`; visible footer attribution links to the creator and license. These PNGs are not relicensed under AGPL or GPL.

## This repository and SeasonalNet branding

Original work in this repository is licensed under GNU Affero General Public License version 3 only (`AGPL-3.0-only`); see the root `LICENSE`. This license applies to the repository-authored project content and does not relicense Forgejo or any other separately identified third-party material. Forgejo-derived template content remains subject to its upstream GPLv3 license above.

The supplied SeasonalNet branding files and their generated copies are licensed under Creative Commons Attribution-ShareAlike 4.0 International; the complete license text is in `LICENSES/SeasonalNet-CC-BY-SA-4.0.txt` and the [official legal code](https://creativecommons.org/licenses/by-sa/4.0/legalcode). This license covers the artwork only and does not grant a trademark license.

`seasonalnet-web` was consulted for identity, token values and the shared footer's layout/content. The footer is implemented in Go templates and CSS; no React source is bundled.

## Test-only comparison theme

The Catppuccin comparison stylesheet is a locally cached public SeasonalForge asset, checksum pinned for fixture reproducibility. It is excluded from the bundle/archive. It must not be redistributed without its applicable upstream notices and license.
