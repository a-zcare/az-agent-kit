# DESIGN.md — <project name>

Base template of the AZ Design System. Copy it into the project root and fill it in.
Every project keeps its own colors, type and voice; nothing here is a brand to copy.
Agents read this file before changing UI and check their work against it (az-ui).

## 1. Product and audience
- Who uses it, on which devices, in which languages:
- Main tasks (top 3):
- Tone of the interface (e.g. calm, technical, friendly):

## 2. Tokens
Source of truth: `design-tokens.json` (same folder). Code reads tokens; never hard-code values.

| Group | Tokens | Rules |
|---|---|---|
| Color | `color.bg`, `color.surface`, `color.text`, `color.muted`, `color.accent`, `color.danger`, `color.success`, `color.focus` | Text contrast ≥ 4.5:1, large text and UI parts ≥ 3:1, in both themes |
| Type | `font.family.base`, `font.family.mono`, `font.size.{xs..2xl}`, `font.weight.{regular,medium,bold}`, `line.height.{tight,base}` | Base size ≥ 16px on mobile; at most 2 families |
| Space | `space.{0,1,2,3,4,6,8,12}` (4px steps) | Use the scale only |
| Radius | `radius.{sm,md,lg,full}` | One radius per component type |
| Elevation | `shadow.{1,2}` | Shadows only for overlays and raised cards |
| Motion | `motion.duration.{fast,base,slow}`, `motion.easing.standard` | 120–300 ms; honor `prefers-reduced-motion` |

## 3. Themes
- Light and dark use the same token names with different values.
- Follow the system setting by default; allow a manual switch if the product has settings.
- Check focus rings, borders and disabled states in both themes.

## 4. Layout and responsive rules
- Mobile first. Breakpoints: `sm 640`, `md 768`, `lg 1024`, `xl 1280` (adjust per project).
- Touch targets ≥ 44×44 px. No horizontal scroll at 320 px width.
- Content width limits for reading text (≈ 60–80 characters).

## 5. Components
For each component list: purpose, variants, states (default, hover, focus, active, disabled, loading, error, empty), keyboard behavior and the tokens it uses.

| Component | Variants | Required states | Notes |
|---|---|---|---|
| Button | primary, secondary, ghost, danger | all | One primary action per view |
| Input | text, select, checkbox, radio | focus, error with message, disabled | Labels always visible |
| Dialog | modal, sheet (mobile) | open, closing | Focus trap, Esc closes, returns focus |
| Toast / alert | info, success, warning, error | – | Not the only place for errors |

## 6. Motion and micro-interactions
- Animate opacity and transform only; avoid layout shifts.
- Motion explains a change (enter, exit, reorder); no decorative loops.
- Reduced motion: replace movement with a fade or no animation.

## 7. Content
- Labels are verbs for actions ("Save changes"), nouns for navigation.
- Error messages say what happened and what to do next.
- Numbers, dates and currency follow the user's locale.

## 8. Accessibility checklist (WCAG 2.2 AA)
- [ ] Keyboard: every action reachable, visible focus, logical order
- [ ] Screen reader: names, roles, states; landmarks; live regions for async results
- [ ] Contrast in both themes; zoom to 200% without loss
- [ ] Forms: labels, errors linked to fields, no time limits without control

## 9. Review and validation
- Visual review: compare real screens at 360, 768 and 1280 px, light and dark, against this file.
- Design system validation: no raw colors or sizes in code (`azkit` does not lint code; use the project's linter or a search for hex values).
- Record deviations with screenshot, location and the token or rule broken.

## 10. Assets and licenses
- Logos and illustrations: owned or licensed (list the license).
- Fonts: license allows web embedding.
- Do not copy other companies' brand assets or proprietary design systems.
