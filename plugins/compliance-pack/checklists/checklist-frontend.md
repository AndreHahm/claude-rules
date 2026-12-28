---
id: CHK-0017
name: checklist-frontend
description: Design quality, browser and device diversity, frontend accessibility, visual evidence in published text
categories: [52, 62, 71, 72]
scopes: [frontend]
always-load: false
triggers: [frontend, ui, accessibility, wcag, browser, screenshot]
tags: [frontend, accessibility]
enforced-by: [hooks/accessibility-mechanical-checks.py, hooks/frontend-render-gate.py]
version: 1.0.0
---

# Frontend Checklist

Covers what a person sees and uses in a browser or app: design quality, device diversity, accessibility and visual evidence. Load it for every frontend change. The routing tables are in [`README.md`](https://github.com/AndreHahm/claude-rules/blob/main/checklists/README.md).

## How to Apply

- **Completion gates:** render the change in a real engine and check each item against the result.
- **`/review`:** check each item against the diff and the attached captures.
- **`/assessment`:** check the design, accessibility and device support of the implementation.

No category here is skipped for a frontend change.

## Categories

### 52. Design Quality

**Applies when:** frontend changes.

- [ ] Typography hierarchy consistent: max 3-4 distinct sizes per page, clear visual weight progression
- [ ] Color palette uses semantic tokens from the design system, no hardcoded hex values
- [ ] All color combinations pass WCAG AA contrast such as 4.5:1 normal text, or 3:1 large text
- [ ] Spacing follows the project's grid system, 4px or 8px scale, no arbitrary pixel values
- [ ] Every interactive element has visible focus state. 3:1 contrast minimum
- [ ] All async operations have loading states
- [ ] Empty states designed with guidance, not blank screens
- [ ] Error states are informative and actionable, not generic "Something went wrong"
- [ ] Component renders correctly at mobile, tablet, and desktop breakpoints
- [ ] Touch targets at least 44x44px on mobile viewports
- [ ] No AI-pattern defaults accepted without intentional customization such as generic fonts, stock layouts, or placeholder gradients

**Reference:** `/review design` subcommand, [`standards/frontend.md`](../standards/frontend.md), [`standards/browser-testing.md`](https://github.com/AndreHahm/claude-rules/blob/main/standards/browser-testing.md).

### 62. Browser and Device Diversity

#### Browsers

- [ ] Tested on the latest Chrome, Firefox, Safari, Edge
- [ ] Mobile Safari and Chrome on Android verified for any responsive change
- [ ] Polyfills loaded only for browsers that need them. No unnecessary payload

#### Inputs

- [ ] Touch events handled alongside mouse and keyboard
- [ ] On-screen keyboard does not obscure focused input
- [ ] Hardware keyboard shortcuts work without a mouse

#### Network

- [ ] Slow 3G profile tested for critical path
- [ ] Offline state degrades gracefully such as cached UI, or queued mutations
- [ ] Reconnection retries do not duplicate writes

### 71. Frontend Accessibility

**Applies when:** every frontend change. Target WCAG 2.2 AA, and AAA where feasible.

The strictest applicable rule wins, and a rule that exists but is not yet mandatory counts as mandatory.

- [ ] Every `<img>` has an `alt` attribute. Decorative images use `alt=""`. Icon-only buttons have `aria-label`
- [ ] Every form input has a programmatic label via `<label>`, `aria-label`, or `aria-labelledby`
- [ ] Every interactive element is keyboard-operable. Click handlers on non-interactive elements have `role`, `tabIndex`, and key handlers
- [ ] Heading order: one `<h1>` per page, no skipped levels
- [ ] `<html>` has `lang` attribute; multi-language content uses `lang` on inline elements
- [ ] Focus indicator is visible with 3:1 contrast against adjacent colors
- [ ] Color contrast aims for 7:1 (AAA target); 4.5:1 is the absolute floor
- [ ] `prefers-reduced-motion: reduce` is honored on every animation
- [ ] Authentication uses passkey, OAuth, or magic link; no image-recognition CAPTCHA, no math puzzle
- [ ] Time limits are user-adjustable with warning + extension within security envelope
- [ ] Sign-language video provided where signing community exists for the locale
- [ ] Every accessibility feature implemented per supported language (locale equivalence)
- [ ] Accessibility statement present on every project
- [ ] WCAG 2.2 new criteria covered: 2.4.11 Focus Not Obscured, 2.5.7 Dragging Movements, 2.5.8 Target Size, 3.2.6 Consistent Help, 3.3.7 Redundant Entry, 3.3.8 Accessible Authentication
- [ ] WCAG 2.0 SC 4.1.1 Parsing still met despite removal in 2.2 (older laws reference it)

#### Accessibility (WCAG 2.2)

Full testing strategy: [`standards/accessibility-testing.md`](../standards/accessibility-testing.md). Design rules: [`standards/frontend.md`](../standards/frontend.md).

- [ ] All interactive targets meet the 44x44 CSS pixel minimum from [`rules/accessibility-defaults.md`](../rules/accessibility-defaults.md), 48x48 on Android, above the WCAG 2.5.8 floor of 24x24
- [ ] Focused element not entirely hidden by sticky headers, footers, or overlays, WCAG 2.4.11. `scroll-margin-top`/`scroll-margin-bottom` set to account for fixed bars
- [ ] Drag actions have single-pointer alternatives: buttons, inputs, or click-based interactions. WCAG 2.5.7
- [ ] Help mechanisms, contact, chat, FAQ appear in the same relative position across pages. WCAG 3.2.6
- [ ] Users not forced to re-enter information already provided in the same session. WCAG 3.3.7
- [ ] Login does not rely solely on cognitive function tests. Paste allowed in password fields. `autocomplete="current-password"` set. Alternative auth methods available. WCAG 3.3.8

**Reference:** [`rules/compliance-defaults.md`](../rules/compliance-defaults.md)

### 72. Visual Evidence in Published Text

**Applies when:** every frontend change.

The strictest applicable rule wins, and a rule that exists but is not yet mandatory counts as mandatory.

- [ ] A pull request, issue, review reply, or tracker item about a visible change attaches image files, never a text-only Before and After section
- [ ] Each capture is the full page at device scale 2 or more, longer side at least 1600 px; no image is exactly one viewport tall when the page scrolls
- [ ] An inner scroll container was unclipped with `height: auto` before capture, never `overflow: visible`
- [ ] Every image in one set has the same pixel width, reached by proportional scaling, never by padding onto a canvas
- [ ] Desktop and mobile sit in separate groups under their own headings; every alt text starts with `Before:` or `After:` and names device and viewport
- [ ] A new page states in one line that it has no Before

**Reference:** [`rules/compliance-defaults.md`](../rules/compliance-defaults.md)

## Neighbours

| Concern | Owner |
|---------|-------|
| Frontend performance and budgets | [`checklist-performance.md`](https://github.com/AndreHahm/claude-rules/blob/main/checklists/checklist-performance.md) |
| Privacy and cookies | [`checklist-privacy.md`](https://github.com/AndreHahm/claude-rules/blob/main/checklists/checklist-privacy.md) |
| Consumer protection and AI compliance | [`checklist-regulatory.md`](https://github.com/AndreHahm/claude-rules/blob/main/checklists/checklist-regulatory.md) |
| Cybersecurity baseline | [`checklist-security.md`](https://github.com/AndreHahm/claude-rules/blob/main/checklists/checklist-security.md) |

## Related Standards

- [`standards/frontend.md`](../standards/frontend.md): frontend design rules
- [`standards/accessibility-testing.md`](../standards/accessibility-testing.md): the accessibility test strategy
- [`standards/browser-testing.md`](https://github.com/AndreHahm/claude-rules/blob/main/standards/browser-testing.md): browser and device testing
- [`rules/compliance-defaults.md`](../rules/compliance-defaults.md): the compliance defaults behind category 71
- [`rules/frontend-render-gate.md`](../rules/frontend-render-gate.md): the render gate behind category 72
