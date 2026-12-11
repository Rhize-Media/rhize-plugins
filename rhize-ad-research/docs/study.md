# Client research study

Invoke `/rhize-ad-research:study` (or `/rhize-ad-research:research`) in Claude Code or `$rhize-ad-research-study` in Codex. A study researches one client in any industry in a single pass. It joins the plugin's two separate tools: Meta Ads Library collection and public research briefs. Each part keeps its own skill, gates and evidence format; the study adds no tool, provider or permission.

## The single-pass contract

1. **Scope.** Client, industry, market or service area and countries, two to five topic labels, the client's own Facebook Page, known competitor Pages, and any Meta special ad category that applies (housing, employment, financial products, or social issues, elections and politics). Topic labels are lowercase words joined by hyphens, as accepted by `plan --topic` (for example `new-homes`, `online-coaching`). Confidential client facts never go into a query sent to a provider.
2. **Part A, ads.** The collect skill plans one bounded Meta Ads Library sample per topic, plus the client's own Page and known competitor Page IDs. Every collection is a bounded sample, never an inventory or a performance ranking.
3. **Part B, customer voice.** The brief skill (purpose `customer`) records what buyers ask, fear and value, from existing approved public tools or the shipped public adapter.
4. **Part C, competitor landing pages and offers.** The brief skill (purpose `competitive`) reads public pages on advertisers' own sites that the operator has reviewed. URLs from ad payloads are never followed without review; Meta and Facebook pages are not read this way; nothing requires a login.
5. **Completeness ledger.** Every part gets exactly one status: `done`, `unavailable` (with the reason and what was attempted) or `declined by operator`. A part is never silently omitted, and the study is not complete while any part lacks a status. A blocked or empty read is `unavailable`, not "no mentions".
6. **Report.** One combined answer: what competitors run, what customers say, what landing pages offer, gaps, and hypotheses to test. Observed evidence stays apart from proposals. The ledger and export paths are attached.

Running one half alone stays possible (`/rhize-ad-research:ads` or `/rhize-ad-research:brief`), but the answer must then say plainly which parts were not run.

## Ledger template

| Part | Status | Run IDs | Coverage notes |
| --- | --- | --- | --- |
| A. Ads (Meta Ads Library) | done / unavailable / declined by operator | plan run IDs, one per topic | topics, countries, limits, shortfalls, rejected rows |
| B. Customer voice | done / unavailable / declined by operator | brief run ID | sources attempted and retrieved, unavailable reads, date window |
| C. Competitor landing pages | done / unavailable / declined by operator | brief run ID | pages reviewed and read, refusals, missing pages |

For `unavailable`, write the reason and what was attempted (for example "Meta login not authorized in this host; no search made" or "public adapter returned rate limit on two of three reads").

## Worked illustrations

These use placeholder client names. They show shape, not real research.

- **Local service business** ("Example Lawn Co", a lawn care company). Topics `lawn-care` and `weed-control`; country US; own Page plus three competitor Pages. Part A plans two keyword samples and one Page-ID sample. Part B asks what buyers worry about before booking. Part C reads the operator-approved booking pages of two competitors. Ledger: A done, B done, C unavailable (one page refused by the reader, the other had no offer section).
- **Home builder** ("Example Homes", regional new construction). Topics `new-homes`, `move-in-ready` and `home-financing`. Meta treats housing ads as a special ad category, so note it in scope and expect fewer targeting details in results. Part B looks for first-time buyer questions about build timelines and incentives. Part C reviews community pages that advertise incentives. Ledger: A done, B done, C declined by operator (pages already audited last month).
- **Online coaching business** ("Example Fitness Coaching"). Topics `online-coaching` and `fat-loss-program`; countries US and CA. Part A plans one sample per topic. Part B collects objections about price, time and results claims. Part C reads two competitor sales pages chosen by the operator. Ledger: all three parts done; the report keeps any results claims as observed advertiser statements, not verified facts.
