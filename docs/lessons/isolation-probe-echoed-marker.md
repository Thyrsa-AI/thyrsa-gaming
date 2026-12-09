# An isolation test that finds its own marker

## Problem

An isolation probe checks that one tenant (one game, one studio) cannot see another's rows. Ours planted a row with a unique marker in tenant B, signed in as tenant A, opened a search page with the marker as the query, and failed if the marker appeared in the page.

It failed. Several lines, each saying tenant A's page "shows" tenant B's entry.

Nothing had leaked. **The page echoes its own query.** A search page puts the search term back in the search box, in the links for sorting and paging, in the "no results for ..." line. The probe sent the marker in the URL and then found it in the HTML, hundreds of times, with zero result cards on the page. It would have "found a leak" for any word at all.

## What we ruled out

- **A real cross-tenant read.** Signed in as tenant A's owner, with a probe row placed in tenant B, we searched for a fragment of the row's name, with and without naming the other tenant in the address: zero result cards, and the row's name nowhere in the page.
- **Something specific to the marker.** The page repeated *any* search term the same number of times, with zero cards.

## Fix

Never look for a string that you sent.

- **Search for a fragment, assert on a different one.** Plant a row whose name holds two unrelated tokens. Send only the first as the query. Fail only if the *second* appears in the response.
- **Or assert on structure, not text:** count result cards, or read the JSON the page is built from, and fail on a row whose id belongs to the other tenant.
- **Run a control.** Query for a term that exists nowhere. If the probe reports a leak for the control, the probe is broken.

```python
row = plant(tenant_b, name="probe-ALPHA7 cactus-ZULU3")
page = get(tenant_a, "/assets?q=probe-ALPHA7")
assert "cactus-ZULU3" not in page          # the page may echo ALPHA7; it has no way to know ZULU3
assert "nowhere-QQ9" not in get(tenant_a, "/assets?q=control-term")   # control
```

## How we proved it

- The false alarm was explained completely by counting: the marker appeared in the page as many times as any made-up term did, and the page held zero result cards.
- The manual check above (a fragment as the query, the rest of the name absent from the page) is the corrected probe done by hand.
- Still worth doing for any probe, and the bar we hold new ones to: break the wall on purpose in a test copy and confirm the probe reports it. A probe that cannot fail proves nothing.
