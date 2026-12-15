# Migration plan

Two tracks run in parallel. Track A has a hard deadline. Track B does not, because the Wix site stays live until cutover.

## Track A: domain (deadline 5 January 2027)

Start before the end of December. A transfer usually takes 5 to 7 days.

1. In the Wix account that owns the domain, open Domains (`manage.wix.com/account/domains`), then the domain's actions menu, then "Transfer away from Wix". Wix emails an authorisation (EPP) code and removes the transfer lock.
2. Create the registrar account (see TECH-PLAN.md for the choice). Use a shared group email if possible.
3. Start the incoming transfer with the EPP code and pay the transfer fee. This adds one year to the registration.
4. **Before the transfer completes**, plan DNS. Wix states that the Wix site is disconnected when the domain leaves. To keep the Wix site visible during the rebuild, connect the domain back to Wix as an external domain (Wix supports nameserver or pointing methods; this needs the Wix premium plan to still be active).
5. Confirm the new expiry date at the new registrar and turn on auto-renew.

Fallback if the transfer cannot start in time: renew for one year only at Wix, then transfer later. A later transfer still adds a year, so no paid time is lost.

To check: whether Wix lets the renewal term be set to one year, since the quote of R$490 appears to be for several years.

## Track B: site rebuild

1. **Inventory**: complete SITE-INVENTORY.md against the live site, including the year pages.
2. **Export content**: copy all text; download all images at the best available resolution; record fonts and colours; take full-page screenshots of every page as visual reference.
3. **Scaffold**: create the repository, choose the generator, set up the content model.
4. **Build**: templates for home sections, member grid, galleries, year pages, contact.
5. **Editor setup**: add `.pages.yml`, connect Pages CMS, invite one test editor.
6. **Deploy preview**: publish to the host's free preview address (for example `*.pages.dev`).
7. **Review**: compare with the screenshots; one editor adds a photo and edits a text without help.
8. **Redirects**: map old Wix URLs to new paths.
9. **Write EDITING.md**: a short guide in Portuguese for editors.

## Cutover

1. Lower DNS TTLs a day before, if the registrar allows it.
2. Point `www.grupelho.org` and the bare domain to the new host. Confirm HTTPS works on both.
3. Check every page, the contact form, and the old-URL redirects.
4. Keep the Wix site untouched for at least a week as a fallback.
5. Cancel the Wix premium plan and turn off its auto-renew. Confirm no Wix charge is pending.

## After cutover

- Calendar reminder for the yearly domain renewal.
- At least two people with owner access to the repository, host, and registrar.
