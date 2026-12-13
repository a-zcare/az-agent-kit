---
name: az-pages
description: Use for static websites and GitHub Pages, including build, custom domains, redirects, caching, SEO metadata and checks after deployment.
---

Read how the site is built and published: generator or plain files, the Pages source (branch or Actions), the custom domain and DNS, and the checks that guard the default branch.

Build:
- Generate pages from one data file where several pages share content. Never edit generated output by hand.
- Every page has a unique title, description, canonical URL, Open Graph image, `lang` and a valid heading order. Add `sitemap.xml`, `robots.txt` and a useful `404.html`.
- Keep old URLs alive: a small redirect page with `meta refresh` and a canonical link for each moved path.
- Images: fixed width and height, modern formats, lazy loading below the fold.

Caching: GitHub Pages serves files with a short cache lifetime that you cannot configure. Add a content hash or version query to CSS, JavaScript and images that change (`style.css?v=<hash>`), and regenerate it in the build, so visitors never see new HTML with old styles.

Domains: keep the `CNAME` file in the published output, enforce HTTPS, and verify the domain in the account settings to prevent takeover.

After every deployment, wait for the Pages build to finish, then check: each page returns 200, redirects land where they should, there are no console errors or broken links, the new asset URLs are served, and the layout holds at 320, 768 and 1440 pixels. Report the commit that is live.
