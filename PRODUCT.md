# Product

<!-- impeccable:product-schema 1 -->

> The init interview went unanswered (2026-12-04). Facts marked **(inferred)** come from the repository
> and the owner's requests in the build conversation, not from a confirmed answer. Confirm or correct them.

## Platform

web

## Users

- Canadian university students hunting co-op and internship roles in tech, on a laptop during the
  application season, juggling job boards, their school's co-op portal and a tracking spreadsheet.
  **(inferred)**
- Master's students are a first-class audience: the owner is one, and the product answers "may a
  Master's student apply?" and "must I be in a school co-op program?" per posting. **(inferred from
  the owner's requests)**

## Product Purpose

One public, searchable list of Canadian student and early-career tech postings, refreshed on a
schedule, where each posting has already been read for the questions students ask before applying.
One click opens the original posting. Success: a student finds roles they are actually eligible for
without opening every posting to check. **(inferred)**

## Positioning

Job boards list postings; this list *reads* them. Every posting carries what the rules and a second
classifier pulled out of its text: Co-op / Internship / Full-time, pay, term and length, work mode,
tech stack, special requirements (undergrad only, year of study, clearance, citizenship), whether a
Master's student may apply, and whether a school co-op program is required. Sources are the big boards
plus 32 Canadian employers' own career feeds. **(inferred)**

## Operating Context

- Students hunt by term (Winter / Summer / Fall), apply in batches, and track what they have opened
  and applied to. Viewed / Applied marks live in the browser only.
- The site is a static export reading one `jobs.json`; a scheduled scraper rewrites it. There are no
  accounts and no server-side user data.

## Capabilities and Constraints

- Filters: search, job type, province, role, date posted, plus Master's welcome and co-op program
  required. Filters persist in localStorage.
- Data per posting: title, company, location, posted date, scraped date, kind, mode, pay, season,
  months, stack, requirements, eligibility answers. Descriptions are never published.
- Postings older than `MAX_AGE_DAYS` are pruned; company-feed postings age by when they were last seen.
- Product scope is a scraper plus a public listing page. No accounts, no database, no backend.
- Labels are machine-read and can be wrong; the UI says so and never asserts eligibility it is
  unsure about.

## Brand Commitments

- Name: JobHub. Logo: the orange rounded square with the "J" hook (`client/app/logo.tsx`), introduced
  in this fork. **(inferred: kept because the owner asked for the new logo earlier)**
- Keep the Apache 2.0 license and credit to the original jobless-devs authors.

## Evidence on Hand

- Live counts from `jobs.json` (about 2,000 postings, about 1,000 employers, 830+ student roles,
  130+ "Master's welcome"). Counts change every run: show them computed, never hard-coded.
- No testimonials, users, partners, press or usage numbers exist. Do not invent them.
- The old landing art (`client/public/images/Jobhub Landing.svg`, `Dream Logo.svg`) uses big-tech logos
  the project has no relationship with; do not reuse it.

## Product Principles

1. Show the posting's facts, not marketing about the list.
2. Never claim eligibility the text doesn't support; uncertain stays unlabelled.
3. One click to the real posting; the site never stands between a student and the application.
4. Cheap and static: nothing that needs a server or an account.
