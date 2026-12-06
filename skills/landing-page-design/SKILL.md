---
name: landing-page-design
description: Use for planning, writing, building or reviewing a landing page, a marketing page or a page section whose job is one conversion.
---

# Landing page design

A landing page has one job: one visitor group, one offer, one next step. Plan the message first, then the layout, then the visuals. Every visual value comes from the project's `DESIGN.md` and tokens; if the project has none, start from `templates/design/DESIGN.md` and `templates/design/design-tokens.json` in the kit.

## 1. Brief

Collect these in one short list of questions, and ask only for what is missing. If an answer is unknown, write the assumption in one line and continue.

- Goal: the single action (sign up, book, buy, join a list, download) and what counts as success.
- Visitor: who arrives, from where (ad, search, email, social), and what they already know.
- Offer: what exactly they get, the price or terms, and the main reasons they hesitate.
- Evidence: real numbers, customer quotes, logos, screenshots, guarantees. Only material the owner supplies or a verifiable source.
- Limits: brand voice, languages, legal text, deadline, mobile share of traffic.

## 2. Message

- Headline: the result for this visitor, in plain words. No slogans that need explanation.
- Supporting line: how it works or who it is for, one or two sentences.
- Primary button: a verb and the result ("Start the free trial", "Get the price list"). Never "Submit" or "Learn more".
- Benefits: three to five, each a concrete result with its proof next to it.
- Objections: answer the top hesitations on the page (price, effort, risk, trust), not only in the FAQ.
- Risk reducer: at least one, if the business offers it (trial, cancellation terms, refund, free plan).
- Facts: never invent prices, figures, quotes or customer names for a real product. Use a visible placeholder such as `{{price}}` until the owner confirms the value.

## 3. Structure

Default order; drop what the offer does not need:

1. First screen: headline, supporting line, primary button, one trust signal, product image or short demo.
2. Problem and result.
3. Benefits with proof.
4. How it works, in three steps.
5. Evidence: quotes, case, numbers.
6. Pricing or offer details, if relevant.
7. Questions and answers (five to ten real questions).
8. Closing call to action that repeats the first one.

Choose the page type and say why: short page for warm traffic and simple offers; long page when visitors need to be convinced; comparison page when visitors search for alternatives. Keep one primary action; secondary links must not compete with it on the first screen. If traffic comes from an ad, repeat its promise in the headline.

## 4. Visual rules

- Use the project's tokens for color, type, spacing, radius and motion. Do not type ad hoc values; if a value is missing, add a token to `DESIGN.md` first.
- One type family (plus a monospace only for code or figures). A clear size scale with at most six text sizes on the page.
- Headline and supporting line at most about 65 characters per line; break lines where the meaning breaks.
- Nested corners: inner radius = outer radius minus the gap, when the result stays positive.
- Contrast: 4.5:1 for body text, 3:1 for large text, icons and focus rings, in light and dark themes.
- One icon set with one stroke weight. Images are the product's own or properly licensed.
- Motion is optional and short (150–300 ms), uses transform and opacity only, never blocks reading, and turns off with `prefers-reduced-motion`.
- Do not copy another company's logo, layout or design system.

## 5. Build

Build and review one section at a time, starting with the first screen. For each section:

- semantic HTML (`header`, `main`, `section`, `footer`), one `h1`, a logical heading order;
- every interactive element has hover, active, focus-visible, disabled and loading states; forms validate inline and say how to fix an error;
- no dead links; buttons that do nothing yet are disabled and labelled;
- images have `alt` text and set dimensions; the page stays fast on a mid-range phone.

## 6. Search and sharing

Indexed pages get a title, meta description, social preview image and the Q&A in plain text. Short-lived campaign pages get `noindex`. Add structured data only when it matches visible content.

## 7. Before release

- [ ] One goal, one primary action, consistent buttons
- [ ] Every claim has real proof or a marked placeholder
- [ ] Tokens only; no stray colors, sizes or spacing
- [ ] Contrast and keyboard path checked in both themes
- [ ] Checked at 390 px, 768 px and 1440 px: no horizontal scroll, the primary button is visible on the first mobile screen
- [ ] Privacy and terms links, cookie notice where the law requires it, favicon, 404 page
- [ ] Form errors, empty and loading states shown
- [ ] Analytics event for the primary action agreed with az-metrics

Hand over with az-browser-qa for a real-browser check and az-marketing for channel and copy testing.
