# Validation matrix

Current-worktree validation only; this is not an activity log or deployment sign-off.

## Run successfully

| Check                       | Result                                                                                                                                                     |
| --------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `make assets`               | Passed: transparent artwork and local Forgejo logos generated/copied; originals checksum-verified.                                                         |
| `make quality`              | Passed: formatting, static bundle inventory, JavaScript syntax, reproducible assets.                                                                       |
| `make test`                 | Passed: 12 Node tests and 12 Python tests, including transparent asset preservation and footer native-control contracts.                                   |
| `git diff --check`          | Passed.                                                                                                                                                    |
| `make compatibility`        | Host run passed: all nine upstream files verified, including `templates/base/footer_content.tmpl`.                                                         |
| `make test-browser`         | Host run passed: 9/9 tests for each dark/light default; 18/18 total at root.                                                                               |
| `make test-browser-subpath` | Host run passed: 9/9 tests for each dark/light default; 18/18 total at `/forge`.                                                                           |
| Browser matrix total        | Passed: 36/36, including footer language switching/axe checks, copyright placement, 3px row gaps, 28px desktop link boxes and retained 44px touch targets. |
| Screenshot visual QA        | Owner reviewed all Playwright screenshots and accepted their appearance.                                                                                   |

## Not run

| Check                                          | Status                                                                                                                                                              |
| ---------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `make package`                                 | Archive not regenerated for the current footer.                                                                                                                     |
| Additional manual accessibility/browser checks | Actual browser zoom, screen-reader behavior, high-DPI-specific testing and Safari/Firefox remain unverified. Screenshot acceptance does not establish these checks. |
| Staging/deployment                             | Not run. Deployed CSP, streamed Actions/ANSI logs and production integration remain unverified. No deployment was performed.                                        |

No commits or publications were made.
