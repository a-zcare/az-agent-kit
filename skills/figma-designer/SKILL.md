---
name: figma-designer
description: Use for creating, editing or reviewing screens, components, tokens or design systems in a Figma file through a Figma MCP connection.
---

# Figma designer

Work in Figma the same way the code works: from tokens, with real components and every state. The project's `DESIGN.md` is the source of truth; if it does not exist, start from `templates/design/DESIGN.md` and `templates/design/design-tokens.json` in the kit and agree the values with the owner.

Before any write call, read the host's Figma tool instructions (API rules, font loading, sizing). This skill adds design rules only.

## 1. Inspect first

- List the file's pages, variable collections, text styles and components, and search connected libraries.
- Reuse what exists. Create new variables, styles or components only when nothing fits, and say what you added.
- Never move, rename or delete the owner's existing layers unless asked. Place new frames in empty canvas space.

## 2. Foundations

Set these up once per file, before screens:

- **Variables.** Collections for color, spacing and radius. Color has two layers: a palette collection with raw values, and a semantic collection (`surface`, `text`, `border`, `action`, `icon`, `overlay`, `status`) with `Light` and `Dark` modes whose values are aliases to the palette. Designs bind only to semantic tokens, so a rebrand changes only the palette.
- **Scopes.** Limit each variable to what it can color or size (fills, text, strokes, gaps, radius). Do not leave variables usable everywhere.
- **Text styles.** One style per role (display, headings, body, label, caption, code), named by role and grouped in folders. Sizes and line heights come from the type scale in `DESIGN.md`.
- **Foundations page.** One frame that shows every color, spacing value, radius and text style, with each sample bound to its variable or style, so it updates when a token changes. Update the text labels when you rename or add tokens.

## 3. Building screens

- Work one section at a time. Take a screenshot after each section, compare it with `DESIGN.md`, fix it, then continue.
- Use auto layout for every frame with children. Bind padding, gap, radius, fills and strokes to variables; never type raw numbers or hex values.
- Every text layer uses a text style. Changing size or weight by hand detaches the style; add a new style instead.
- Frames: 1440 desktop with a centered content width from `DESIGN.md`, plus 768 and 390 when the screen must be responsive.
- Nested corners: inner radius = outer radius minus the gap, when the result stays positive.
- Vary layouts by content. Do not default to rows of identical cards. Align shared elements (titles, prices, buttons) across neighbouring cards.

## 4. Components and states

- Anything used twice is a component, with its text and icons exposed as properties.
- Interactive components have variants for default, hover, pressed, focus, disabled; inputs also have filled and error. Focus is a visible ring, not only a color change.
- Data views have loading (a skeleton in the real layout), empty and error states.
- Buttons are one component set with type and state properties; all combinations exist.

## 5. Accessibility

- Contrast at least 4.5:1 for body text and 3:1 for large text, icons, borders of inputs and focus rings, in both modes.
- Never show state by color only; add an icon, label or weight change.
- Touch targets at least 44 × 44 on mobile frames.
- If a brand color fails contrast, use a darker palette step for the action token instead of changing the text color.

## 6. Content and assets

- Real draft copy in the product's voice and languages; no lorem ipsum. Never invent facts for a real product; use a marked placeholder such as `{{price}}`.
- One icon set and one stroke weight; insert icons as vector and color them with an icon token.
- Use only the project's own or properly licensed images, fonts and icons. Do not copy other companies' logos or design systems.

## 7. Prototype motion

Short transitions (150–300 ms) with the easing token from `DESIGN.md`; no default linear presets. Motion explains a change; it is never needed to read the content.

## 8. File hygiene

- Pages: `Foundations`, `Components`, `Screens` (plus `Archive` if needed).
- Meaningful layer names (`Pricing / Card / Pro`), never `Frame 12` or `Group 3`.
- Component descriptions say when to use the component and which tokens it uses.

## 9. Before you report

- [ ] Every fill, stroke, padding, gap and radius is bound to a variable; no raw values
- [ ] Every text layer uses a text style
- [ ] Light and dark modes both render correctly
- [ ] Foundations frame is complete and in sync
- [ ] All component states exist; focus is visible
- [ ] Contrast and touch targets pass
- [ ] No placeholder copy, no unnamed layers, no unlicensed assets

Report what you built, which tokens and components you added, what you could not check, and screenshots of the result. For code implementation, continue with az-ui and az-web.
