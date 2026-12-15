# grupelho.org: move off Wix

Status (15 December 2026): the Astro site builds locally from the scraped content. Not yet deployed; the domain transfer is in progress.

## Goal

Move grupelho.org from Wix to a free static site, so that the only recurring cost is the domain registration (about US$12 a year).

The new site must:

1. Keep the current content and stay close to the current look.
2. Let non-technical members add photos and edit text without touching code or Git.
3. Need no paid plan for hosting, editing, or forms.
4. Stay on the same domain, with old URLs redirected.

Major design changes by editors are out of scope. Editors add photos and edit text a few times a year.

## Why

Wix renewal quotes (December 2026):

- Domain: R$490. The term is not shown; it is presumed to be 3 years.
- Premium plan: R$600 for a 2-year cycle.
- Total: R$1,090 up front. The original purchase was R$240 for 3 years.

Wix promotions apply only to a first purchase, not to renewals.

## Hard deadline

The domain expires on **5 January 2027**. A registrar transfer takes about a week, so the transfer (or a one-year renewal at Wix as a fallback) must start before the end of December. See docs/MIGRATION-PLAN.md.

## Files in this folder

- `README.md`: goal, reasons, deadline (this file).
- `docs/SITE-INVENTORY.md`: what the current Wix site contains.
- `docs/TECH-PLAN.md`: proposed tools, alternatives, and open decisions.
- `docs/MIGRATION-PLAN.md`: ordered steps, including the domain transfer and cutover.
- `docs/DOMAIN-TRANSFER.md`: step by step for moving the domain from Wix to Porkbun.
- `CLAUDE.md`: working instructions for Claude Code in this repository.
- `source/`: reference scrape of the Wix site (page text, `content.json`, media and video lists, original images). Not in the repository (see `.gitignore`); keep a copy on the group's Drive.
- `tools/scrape/`: the rough scripts that produced `source/`.
- `src/`, `public/`, `astro.config.mjs`, `package.json`: the Astro site. Content that editors change is in `src/content/`, images in `src/assets/media/`.
- `tools/import_content.py`: one-off import of the scrape into `src/content/`. Do not re-run once editors have started.
- `tools/build_preview.py` and `preview/`: a throwaway first render of the scraped content. Open `preview/index.html` in a browser. It is not the site scaffold.

## Open questions for the owner

- Which Google or GitHub account owns the repository and hosting? A shared group account is safer than a personal one.
- Who are the editors (names and emails for invitations)?
- Where do contact form messages go (which email address)?
- Does the group have the original photos, or must they be downloaded from the Wix site?
- When does the current Wix premium plan end? The live site stays on Wix until cutover.

## Maintainer notes

- Needs Node 22.24 or newer (`.nvmrc`). Install with `npm install`.
- `npm run dev` starts a local server; `npm run build` writes the site to `dist/`.
- The first build converts about 2,000 images and takes around a minute; later builds reuse the cache.
- Editors work at app.pagescms.org; the forms they see are defined in `.pages.yml`, and `EDITING.md` is their guide (Portuguese). When a field is added or renamed, change `.pages.yml` and `src/content.config.ts` together.
- The repository is public. `tools/strip_metadata.py` removes GPS position and camera details from the images; run it after photos are added and before big batches go live.
- Old Wix URLs are redirected by `public/_redirects` (Cloudflare Pages format).
