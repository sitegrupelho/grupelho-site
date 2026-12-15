# Technical plan

Nothing here is final. Items marked **Open** need a decision before or during the build.

## Requirements that drive the choices

- Editors are non-technical. They add photos and edit text a few times a year. They do not change layouts.
- Zero hosting and tooling cost.
- Content must be easy to regenerate or move later (no lock-in like Wix, which has no export).
- One technical person does the setup once and occasional maintenance.

## Proposed architecture

```
Editors -> Pages CMS (web forms) -> GitHub repository -> build -> static host -> www.grupelho.org
```

1. **Content in a Git repository** as Markdown, YAML or JSON, plus image files.
2. **A static site generator** turns content and templates into HTML.
3. **Pages CMS** gives editors a form-based web editor and a media uploader. Each save is a commit to the repository.
4. **A static host** rebuilds and publishes on every commit.

## Components

### Editing layer: Pages CMS (proposed)

- https://pagescms.org, open source, free tier.
- Works on GitHub repositories only.
- Editors are invited by email and do not need a GitHub account.
- Configured by a `.pages.yml` file that defines collections, fields and media folders.
- It is form-based, not drag and drop. That matches the editing needs.

To verify during setup: limits of the free tier (number of collaborators), and how large image uploads behave.

Alternatives if Pages CMS does not fit:

- **Decap CMS** or **Sveltia CMS**: similar Git-based editors, self-hosted admin page.
- **Silex** (https://silex.me): free drag-and-drop builder, hosts on GitLab Pages with a custom domain. Closer to Wix, but harder for casual editors, and HTML import is unconfirmed.
- **Google Sites**: free, easiest for editors, custom domain supported. No import, so the rebuild is manual, and the design options are limited. This is the fallback if the static route proves too much maintenance.

### Static site generator: **Decided: Astro** (15 December 2026)

Candidates:

- **Astro**: built-in image optimisation and content collections; good fit for photo-heavy pages.
- **Eleventy (11ty)**: simpler and lighter; image optimisation through a plugin.

Requirement for either: editors will upload large photos straight from phones or cameras, so the build must resize and compress images automatically.

Plain hand-written HTML without a generator is not recommended, because the member list and galleries repeat the same markup many times and Pages CMS edits structured content, not raw HTML.

### Hosting: **Decided: Cloudflare Pages** (15 December 2026)

- **Cloudflare Pages** (proposed): free plan with unlimited bandwidth and requests, custom domains, builds from GitHub, 500 builds a month. Supports a `_redirects` file.
- **GitHub Pages**: free, simplest if everything stays on GitHub. Builds through GitHub Actions.

### Domain registrar: **Decided: Porkbun** (15 December 2026)

Current state: registered through Wix (registrar of record Tucows), nameservers `ns4.wixdns.net` and `ns5.wixdns.net`, transfer lock on, expires 5 January 2027.

- **Porkbun** (proposed): about US$11 to transfer (includes one year), about US$12 a year after. Any nameservers allowed. Simple transfer.
- **Cloudflare Registrar**: about US$11 a year at cost. Requires Cloudflare nameservers, which is acceptable if hosting is on Cloudflare Pages. The domain must be an active zone in Cloudflare before the transfer, which adds a step and risk before the deadline.

Prices are from public listings in the second half of 2026. Check them at checkout.

### Contact form: **Decided: Jotform, embedded** (15 December 2026)

A static site has no form backend. Options:

- Embedded Google Form (free, replies in a Google Sheet, looks different from the site).
- A form service with a free tier, such as Formspree or Web3Forms (keeps the site design, monthly submission limits).
- A Cloudflare Pages Function that sends email (free, but more code to maintain).
- A plain `mailto:` link (no backend at all).

### Redirects

Old Wix URLs (for example `/cópia-2015-new`) should redirect to clean new paths (for example `/2015`). Note the accented characters: test both the raw and the percent-encoded form.

## Proposed content model (draft)

- `members`: name, photo, order. About 30 entries.
- `galleries`: one per section (Produtchones, Partiçypêichons, Extervenções, Incontri), each a list of images with optional caption.
- `years`: one entry per year page (2013 to 2019), with text and images. Structure to confirm after reading those pages.
- `pages`: free text blocks (about, contact intro).
- `settings`: site title, menu labels, contact email.

## Decisions already made

- Astro 7 as generator, Cloudflare Pages as host, Porkbun as registrar, Jotform for the contact form, Pages CMS for editing (owner approval, 15 December 2026).
- One shared group email owns the Porkbun, GitHub, Cloudflare and Jotform accounts.
- Videos go to YouTube. The site links to them and embeds nothing.
- The 15 Wix pages not linked from the home page are dropped (`source/dropped-pages.txt`).
- The 18 photos of the dropped "galeria" page are left out of the new site (owner, 15 December 2026). The originals stay in `source/media/dropped/galeria/`.
- The repository is public.
- Images are committed at no more than 1,600 px on the long side (`src/assets/media/`, about 300 MB). Originals and videos stay out of the repository.

- Leave Wix.
- Static site with a Git-based form editor is the first choice; Google Sites is the fallback.
- Rebuild from content and visual reference. Do not copy Wix's generated markup.

## Risks

- **Deadline**: domain expiry on 5 January 2027 is independent of the rebuild. Handle the domain first.
- **Images**: Wix exposes resized images; originals may be hard to get in bulk.
- **Editor adoption**: if editors find the forms confusing, edits will route through the technical maintainer. Test with one real editor before cutover.
- **Single maintainer**: document the setup so that someone else can take over.
