# Instructions for Claude Code

Read README.md, docs/SITE-INVENTORY.md, docs/TECH-PLAN.md and docs/MIGRATION-PLAN.md before doing anything.

## Project in one paragraph

Rebuild https://www.grupelho.org (currently on Wix) as a free static site whose content non-technical members can edit through a form-based Git CMS. Editors add photos and edit text; they do not change layouts.

## Rules

- Stack choices marked **Open** in docs/TECH-PLAN.md are not decided. Propose, give the trade-off in a few lines, and ask before committing to one.
- Do not invent content. If text, a caption, or a description is missing from the source site, leave it empty and list it as missing.
- Keep the site's unusual spellings and mixed-language labels exactly as they appear (for example "Produtchones", "Partiçypêichons", "Extervenções"). They are intentional.
- Site content is in Portuguese. Code, comments, and commit messages are in English.
- Rebuild from content and screenshots. Do not copy Wix-generated HTML, CSS, or scripts.
- No paid services and no tracking scripts.
- Keep dependencies few. A person with basic web knowledge should be able to maintain this.
- All content that editors change must live in content files that the CMS can edit, never hard-coded in templates.
- Images uploaded by editors may be very large. The build must resize and compress them.
- Do not touch the domain, DNS, or the Wix account. Those steps are manual and are described in docs/MIGRATION-PLAN.md.

## First tasks

1. Fetch every page listed in docs/SITE-INVENTORY.md and complete the inventory, including the year pages and the sitemap.
2. Save the text of each page under `source/` as reference, and list all image URLs.
3. Propose the generator, host, and form option with a short justification, then wait for approval.
4. Scaffold the project with the content model from docs/TECH-PLAN.md and build the home page first.

## Definition of done

- All current pages and images are present on the new site.
- Old Wix URLs redirect to the new paths.
- A non-technical editor can add a member, add a photo to a gallery, and edit a text block through the CMS without help.
- The site builds and deploys automatically on each commit.
- EDITING.md (Portuguese, for editors) and a maintainer section in README.md exist.
