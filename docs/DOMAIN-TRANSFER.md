# Moving grupelho.org from Wix to Porkbun

Written 15 December 2026. These steps are manual and done by the owner.
The domain expires on **5 January 2027**, so start the transfer well before that.

Wix's button labels may differ slightly from the wording here. Follow what the screen says.

The Wix premium plan runs until April 2027. The Wix site therefore stays live after the transfer,
and the switch to the new site happens later, in a separate step (see the end).

## Before you start

1. In Wix, check which email is the domain's contact (Domains → the domain → contact information).
   The transfer code is sent there, so make sure you can read that inbox.
2. Do not edit the contact details at Wix now. Changing them can trigger a 60-day transfer lock.

## First: move the DNS to Cloudflare (keeps the downtime short)

Today the domain's DNS is run by Wix. When the domain leaves, Wix disconnects the site and stops
managing the domain, so its DNS cannot be relied on. Moving the DNS to Cloudflare first means the
transfer itself changes nothing that visitors see. It is free, and the new site will need the
Cloudflare account anyway.

A. Create a Cloudflare account with the shared group email. Add `grupelho.org` on the free plan.
B. In Cloudflare's DNS page, make sure these records exist (they are today's values, listed at the
   end of this file). Set each one to **DNS only** (grey cloud), because Wix does not work behind
   Cloudflare's proxy:
   - three `A` records for `grupelho.org`
   - one `CNAME` record for `www`
C. Cloudflare shows two nameserver names. In Wix: Domains → the domain's menu → Manage DNS records
   → custom name servers. Enter Cloudflare's two names.
D. Wait until Cloudflare shows the domain as active, then check that `www.grupelho.org` still opens
   the Wix site. Changes take up to one hour to reach everyone (the cache time on this domain).
E. If Wix does not offer custom name servers for this domain, skip this section and continue.
   The fallback is described under step 10.

## At Porkbun

3. Create the account with the shared group email and turn on two-factor login.

## At Wix

4. Go to Domains, open the menu next to `grupelho.org`, and choose "Transfer away from Wix". Confirm.
5. Wix emails the authorisation code (also called EPP code) to the contact address and removes
   the transfer lock.

## Back at Porkbun

6. Choose "Transfer", enter `grupelho.org` and paste the code.
7. Pay the transfer fee. It should be about US$11 and adds one year, making the new expiry
   5 January 2028. Check both at checkout.
8. Watch the contact inbox. If Wix or its registrar (Tucows) sends an email asking you to approve
   the transfer, approve it. That finishes it in hours instead of about five days.

## When Porkbun says the transfer is complete

9. Check the expiry date at Porkbun and turn on auto-renew.
10. Reconnect the Wix site straight away, because Wix disconnects it when the domain leaves:
    - In Wix: Domains → "Connect a domain you already own" → choose the grupelho site → enter
      `grupelho.org`.
    - Pick the **pointing** method. Wix shows an `A` record and a `CNAME` record.
    - In Cloudflare's DNS page, compare them with the records already there and change any that
      differ. Keep them on DNS only (grey cloud).
    - Wait for Wix to show the domain as connected, then open `www.grupelho.org` to confirm.

    Fallback, if the DNS was not moved to Cloudflare: pick the **name servers** method instead and
    enter the two names Wix shows at Porkbun (domain details → nameservers).

## How long can the site be down?

- DNS changes on this domain reach everyone within about one hour. Both the nameserver entry at
  the .org registry and the records themselves have a one-hour cache time (checked 15 December 2026).
- The gap that cannot be avoided is between the transfer completing and step 10. Porkbun emails
  when the transfer completes; doing step 10 then keeps the gap to minutes or a few hours.
- Not verified: how long Wix itself takes to accept the reconnected domain and issue its security
  certificate again. Wix's guide for the pointing method says to allow up to 48 hours for DNS
  changes, which is a general upper limit, longer than this domain's one-hour cache time.
- Reconnecting needs an active Wix premium plan. The plan runs until April 2027.

## Later: switching to the new site

Not part of the transfer. When the new site is deployed and checked:

11. In Cloudflare, replace the Wix records with the ones for the new site. If the DNS was not
    moved to Cloudflare earlier, change the nameservers at Porkbun to the two Cloudflare gives.
12. Check `www.grupelho.org` and a few old Wix addresses (they should redirect).
13. If something is wrong, put the Wix records (or nameservers) back. This works for as long as the Wix
    premium plan is active (until April 2027).
14. Cancel the Wix premium plan once the new site has run without problems for a week.

## State before the transfer (15 December 2026)

- Registrar: Tucows (through Wix). Created 5 January 2023, expires 5 January 2027.
- Nameservers: `ns4.wixdns.net`, `ns5.wixdns.net`.
- `grupelho.org` has three A records: `185.230.63.186`, `185.230.63.171`, `185.230.63.107`.
- `www` is a CNAME to `cdn3.wixdns.net`. No mail (MX) or other records exist, so nothing else
  needs to be copied.
