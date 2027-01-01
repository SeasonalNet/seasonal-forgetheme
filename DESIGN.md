# SeasonalForge design

Direction: SeasonalNet’s near-monochrome shell adapted to a compact software forge. Energy 1/5, rhythm 2/5, motion 1/5.

## Identity and hierarchy

Use the owner-supplied wordmark and square mark without tracing or redesign. The landing page identifies SeasonalForge, describes its purpose and points to real repositories and sign-in. It has no fabricated counts, activity, testimonials or uptime claims.

The primary action is the focal point: a high-contrast inverted neutral button. The landing introduction stays focused and centered on narrower screens; repository pages retain their native density and width. No global max-width or blanket card treatment applies to repository content.

## Tokens

The source references are `seasonalnet-web/apps/www/src/app/globals.css` and the shared shell’s header, footer, brand mark and theme provider. The theme provider defaults to dark; this bundle therefore proposes dark as the installation default without removing light or existing user choices.

| Role              | Light     | Dark      |
| ----------------- | --------- | --------- |
| Canvas            | `#ffffff` | `#09090b` |
| Text              | `#18181b` | `#fafafa` |
| Primary           | `#18181b` | `#fafafa` |
| Primary text      | `#fafafa` | `#18181b` |
| Muted text        | `#61616a` | `#b4b4bd` |
| Surface separator | `#e4e4e7` | `#27272a` |
| Input boundary    | `#898992` | `#71717a` |

Muted text/input boundaries deliberately differ from the website where contrast needs strengthening. Unit tests measure text/action pairs at 4.5:1 and input boundaries/focus references at 3:1. Browser contrast still requires acceptance testing.

System sans-serif keeps the interface consistent with the web shell without downloading fonts. Forgejo owns monospace fonts, syntax, diffs, ANSI logs, warnings, destructive controls and user colors. No grayscale filter is permitted.

## Interaction and resilience

Use the native navbar and its responsive collapse, account controls and notifications; do not stack a second application header. The footer follows `seasonalnet-web/packages/shell/src/components/site-footer.tsx`: a 72rem container, identity/Links/Policies/Notes grid, 32px section gaps and a separate utility row. It stacks on phones, uses two columns on tablets and four on desktop. Links use wrapping gaps rather than pipes. Native language/API/license controls and conditional version/timing information remain in the utility row. The identity column places theme-aware Forgejo attribution and the underlined modifications link below the SeasonalNet description. No custom animation or JavaScript is introduced.

Explicit theme selection controls image variants and browser color-scheme. The homepage and seasonal navbar use separate matching BOW/WOB files, while the browser favicon and retained native logo use the supplied transparent WOB mark. Full-size PNGs and wordmarks are copied byte-for-byte, with no background, border or recropping. The navbar reserves one left-aligned 36px icon slot; its variant overlays that slot rather than occupying a second slot. Forced colors retains the light homepage wordmark on a white surface.

New links have real destinations, native keyboard behavior and visible outline-based focus. Buttons have hover/active treatment; no inert controls or dynamic loading/error states are invented on the static homepage. Native application states remain upstream-owned.

Modern Web Guidance’s accessibility, color and dark-mode guides informed semantic markup, contrast checks, focus outlines, forced-colors treatment and the explicit selected-theme behavior. Browser/assistive-technology acceptance is not implied by following guidance.
