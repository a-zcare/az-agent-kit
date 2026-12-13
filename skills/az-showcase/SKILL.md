---
name: az-showcase
description: Use for product screenshots, store or portfolio covers, demo data for captures, and consistent image sets of your own apps.
---

Capture real screens of the owner's own product, never mockups presented as the product. Agree the set first: which screens, one image size and aspect ratio for the whole set (for example 1600x1000 and a half-size copy), light or dark, language.

Prepare the state before capturing:
- Run the app locally or against a demo environment. Never capture production with real customer data.
- Seed believable demo data: neutral names, round amounts, dates in the current year. No real people, emails, phone numbers, tokens or internal URLs.
- Set the browser viewport to the target size, wait for fonts, images and network to settle, and close banners, toasts and dev overlays.
- Hide or replace text only through a capture-time script or demo configuration. Never edit the product to suit a screenshot.

Capture with a scripted browser (Playwright or the project's own tool) so the set can be regenerated after every UI change. Keep the script and seed data in the repository next to the images.

Export WebP or AVIF with a PNG fallback when a host needs it, a full-size and a half-size file, and descriptive alt text per image. Check every image at 100 percent: no personal data, no error states, no cropped controls, the same aspect ratio and the same chrome across the set. Report which screens came from which build or commit.
