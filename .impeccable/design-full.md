---
name: JobHub
description: Canadian co-op and internship postings, already read, laid out as a career-fair floor plan and exhibitor directory.
colors:
  ink: "#1b1b1b"
  signage-orange: "#ffa31a"
  orange-ink: "#9a4f00"
  paper: "#f4f4f1"
  sheet-white: "#ffffff"
  muted-ink: "#57534e"
  soft-ink: "#44403c"
  masters-tint: "#ecfdf5"
  masters-text: "#064e3b"
  masters-ring: "#6ee7b7"
  coop-tint: "#fffbeb"
  coop-text: "#78350f"
  coop-ring: "#fcd34d"
  mode-tint: "#f0f9ff"
  mode-text: "#0c4a6e"
  mode-ring: "#7dd3fc"
  pay-tint: "#f5f3ff"
  pay-text: "#4c1d95"
  pay-ring: "#c4b5fd"
  requires-tint: "#fff1f2"
  requires-text: "#881337"
  requires-ring: "#fda4af"
typography:
  display:
    fontFamily: "Archivo, system-ui, sans-serif"
    fontSize: "3.9rem"
    fontWeight: 800
    lineHeight: 1.02
    letterSpacing: "-0.01em"
    fontVariation: "'wdth' 125"
  headline:
    fontFamily: "Archivo, system-ui, sans-serif"
    fontSize: "1.875rem"
    fontWeight: 800
    lineHeight: 1.2
    letterSpacing: "-0.01em"
    fontVariation: "'wdth' 125"
  hall-code:
    fontFamily: "Archivo, system-ui, sans-serif"
    fontSize: "0.75rem"
    fontWeight: 800
    lineHeight: 1
    letterSpacing: "-0.01em"
    fontVariation: "'wdth' 125"
  title:
    fontFamily: "Archivo, system-ui, sans-serif"
    fontSize: "1rem"
    fontWeight: 600
    lineHeight: 1.25
  body:
    fontFamily: "Archivo, system-ui, sans-serif"
    fontSize: "1rem"
    fontWeight: 400
    lineHeight: 1.625
  body-lead:
    fontFamily: "Archivo, system-ui, sans-serif"
    fontSize: "1.125rem"
    fontWeight: 400
    lineHeight: 1.625
  label:
    fontFamily: "Archivo, system-ui, sans-serif"
    fontSize: "0.875rem"
    fontWeight: 600
    lineHeight: 1.43
  billing:
    fontFamily: "Archivo, system-ui, sans-serif"
    fontSize: "0.875rem"
    fontWeight: 700
    lineHeight: 1.43
    letterSpacing: "0.025em"
  agate:
    fontFamily: "Archivo, system-ui, sans-serif"
    fontSize: "0.8125rem"
    fontWeight: 400
    lineHeight: "1.5rem"
  caption:
    fontFamily: "Archivo, system-ui, sans-serif"
    fontSize: "0.75rem"
    fontWeight: 500
    lineHeight: 1.33
rounded:
  none: "0px"
  sm: "2px"
spacing:
  booth: "10px"
  booth-gap: "4px"
  room-pad: "12px"
  gutter: "16px"
  gutter-wide: "32px"
  section: "56px"
  section-wide: "80px"
components:
  button-primary:
    backgroundColor: "{colors.ink}"
    textColor: "{colors.sheet-white}"
    typography: "{typography.title}"
    rounded: "{rounded.sm}"
    padding: "10px 20px"
  nav-link:
    textColor: "{colors.ink}"
    typography: "{typography.label}"
    rounded: "{rounded.sm}"
    padding: "4px 8px"
  nav-link-active:
    backgroundColor: "{colors.signage-orange}"
    textColor: "{colors.ink}"
    typography: "{typography.label}"
    rounded: "{rounded.sm}"
    padding: "4px 8px"
  input-search:
    backgroundColor: "{colors.paper}"
    textColor: "{colors.ink}"
    typography: "{typography.body}"
    rounded: "{rounded.sm}"
    padding: "10px 12px"
  input-search-focus:
    backgroundColor: "{colors.sheet-white}"
    textColor: "{colors.ink}"
  tag-masters:
    backgroundColor: "{colors.masters-tint}"
    textColor: "{colors.masters-text}"
    typography: "{typography.caption}"
    rounded: "{rounded.sm}"
    padding: "2px 8px"
  tag-coop:
    backgroundColor: "{colors.coop-tint}"
    textColor: "{colors.coop-text}"
    typography: "{typography.caption}"
    rounded: "{rounded.sm}"
    padding: "2px 8px"
  tag-kind-coop:
    backgroundColor: "{colors.signage-orange}"
    textColor: "{colors.ink}"
    typography: "{typography.caption}"
    rounded: "{rounded.sm}"
    padding: "2px 8px"
  tag-kind-internship:
    backgroundColor: "{colors.ink}"
    textColor: "{colors.sheet-white}"
    typography: "{typography.caption}"
    rounded: "{rounded.sm}"
    padding: "2px 8px"
  tag-mode:
    backgroundColor: "{colors.mode-tint}"
    textColor: "{colors.mode-text}"
    typography: "{typography.caption}"
    rounded: "{rounded.sm}"
    padding: "2px 8px"
  tag-pay:
    backgroundColor: "{colors.pay-tint}"
    textColor: "{colors.pay-text}"
    typography: "{typography.caption}"
    rounded: "{rounded.sm}"
    padding: "2px 8px"
  tag-requires:
    backgroundColor: "{colors.requires-tint}"
    textColor: "{colors.requires-text}"
    typography: "{typography.caption}"
    rounded: "{rounded.sm}"
    padding: "2px 8px"
  hall-code:
    backgroundColor: "{colors.ink}"
    textColor: "{colors.signage-orange}"
    typography: "{typography.hall-code}"
    rounded: "{rounded.none}"
    size: "24px"
  booth:
    backgroundColor: "{colors.ink}"
    rounded: "{rounded.none}"
    size: "{spacing.booth}"
  hall-room:
    textColor: "{colors.ink}"
    typography: "{typography.title}"
    rounded: "{rounded.none}"
    padding: "{spacing.room-pad}"
  plan-panel:
    backgroundColor: "{colors.signage-orange}"
    textColor: "{colors.ink}"
    padding: "48px 32px 56px"
  read-band:
    backgroundColor: "{colors.sheet-white}"
    textColor: "{colors.ink}"
    padding: "80px 32px"
---

# Design System: JobHub

## Overview

**Creative North Star: "The Fair That Never Closes"**

JobHub is set as the wayfinding of a career fair: the venue's "you are here" panel, a ruled floor plan of halls, and the printed exhibitor directory behind it. Signage orange owns whole regions the way a venue panel does; ink draws the plan in hard rules; neutral paper carries the printed pages. Nothing floats, nothing glows. Structure is drawn, not implied.

Density follows the printed fair booklet: rows of exhibitors, agate billing of every employer, counts set in tabular figures. Data is the decoration. Booths on the plan are a real unit (one square is ten postings) and their ink is a real reading (freshness), so the most graphic element on the page is also a chart. One family, Archivo, speaks in two voices: stretched and heavy for signage, normal width for everything you read.

The directory at `/jobs/` uses the system's walls, tags and focus outline for its filters, list frame, notices and buttons. Its job tags are the one place the palette widens: each question a tag answers has its own colour, so a student can find the pay or the blockers on a card without reading every tag (see Job Tags).

**Key Characteristics:**
- Orange as a field, never a sliver: the plan panel and the active nav tag.
- Ink 2px walls as the only structural device; no shadows, no cards floating on cards.
- Archivo Expanded 800 for signage, Archivo normal width for reading.
- Booths: 10px ink squares, 4px apart, inked 25/60/100% by freshness.
- Square corners on structure, a 2px corner on controls and tags.
- Live counts everywhere, in tabular figures; nothing hard-coded.

## Colors

A two-colour venue palette, ink and signage orange, on neutral paper, with two quiet verdict tints reserved for eligibility.

### Primary
- **Signage Orange** (`signage-orange`): the panel colour. It fills the full-bleed "you are here" region, the active nav tag, and the hall-code letters set on ink. Ink on it reads at about 8.6:1. It is never used as text on a light ground.
- **Orange Ink** (`orange-ink`): orange that can be read. Used when orange must be text on white or paper (the "Hub" in the wordmark, text links such as "Clear filters", the input caret). Passes 4.5:1 on white and on paper.

### Neutral
- **Plan Ink** (`ink`): the near-black of every wall, booth, hall-code block, primary button and all primary text. It is the drawing pen of the system.
- **Directory Paper** (`paper`): the page ground under the header, the newest-postings directory, the exhibitor billing and the footer. Neutral, not cream. Also the resting fill of the search input on the orange panel.
- **Sheet White** (`sheet-white`): the "what each posting is read for" band, the one place the page turns to a clean sheet, and the input's fill on focus. Text on ink buttons.
- **Muted Ink** (`muted-ink`): secondary text on paper and white: dates, meta lines (kind · city · term · pay), visited titles, footer.
- **Soft Ink** (`soft-ink`): longer explanatory copy and the exhibitor agate, one step quieter than ink.

### Tertiary (eligibility verdicts)
- **Master's Welcome** (`masters-tint` fill, `masters-text` text, `masters-ring` 1px inset ring): the tag that says a Master's student may apply.
- **Co-op Program Required** (`coop-tint` fill, `coop-text` text, `coop-ring` 1px inset ring): the tag that says only students in a school co-op program may apply.

### Tag hues (job cards only)
- **Work Mode Sky** (`mode-tint` fill, `mode-text` text, `mode-ring` 1px inset ring): remote, hybrid or on-site.
- **Pay Violet** (`pay-tint`, `pay-text`, `pay-ring`): the stated pay, in semibold tabular figures. Not green, which belongs to the Master's verdict.
- **Requirement Rose** (`requires-tint`, `requires-text`, `requires-ring`): what a posting requires that can rule a reader out (clearance, citizenship, year of study, GPA, a licence).

### Named Rules
**The Panel Rule.** Signage orange owns whole regions or a whole tag; it never appears as a thin accent line, an icon tint, or orange text on a light ground. When orange must be read as text on white or paper, it is Orange Ink.

**The Verdict Colours Rule.** Emerald and amber mean exactly two eligibility answers, Master's welcome and co-op program required. They are never used for decoration, status, success or warning anywhere else.

**The One Question, One Colour Rule.** On a job card each tag's colour names the question it answers: job type (orange Co-op, ink Internship, ink outline for part-time and contract), where (sky), pay (violet), what can rule you out (rose), who may apply (emerald, stone, amber). One answer never wears two colours, and these hues stay on job tags; the text always says what the colour says.

## Typography

**Display Font:** Archivo variable, width axis at 125% (with system-ui, sans-serif)
**Body Font:** Archivo variable at normal width (with system-ui, sans-serif)

**Character:** One grotesque family in two voices. Stretched to 125% at weight 800 with a hair of negative tracking, Archivo becomes venue signage; at normal width it becomes the quiet directory text of a printed booklet. The voice changes by width, never by family.

### Hierarchy
- **Display** (800, 125% width, 2.15rem on phones → 3rem → 3.9rem at large screens, line-height 1.02, balanced): the single panel headline on the landing.
- **Headline** (800, 125% width, 1.5rem → 1.875rem): section heads ("Newest co-op and internship postings", "Exhibitors") and the Directory page title. Always sits on a 2px ink rule.
- **Hall Code** (800, 125% width, 0.75rem): the single letter A–K on a 24px ink block, orange on ink.
- **Title** (600, 1rem, tight leading): hall names, posting titles, field names. Underlines on hover.
- **Body** (400, 1rem, line-height 1.625, max ~65ch): explanatory copy. **Body Lead** (1.125rem) is the panel's one line of live-count proof, counts in bold tabular figures.
- **Label** (600, 0.875rem): nav links, the "You are here" mark, counts under hall names.
- **Billing** (700, 0.875rem, uppercase, +0.025em tracking): employer names in directory rows, as an exhibitor is billed in a fair booklet.
- **Agate** (400, 0.8125rem, 1.5rem leading): the run-in list of every exhibitor with its count.
- **Caption** (500, 0.75rem): legend, tags, small meta.

### Named Rules
**The One Family Rule.** Every word is Archivo. Hierarchy comes from width (125% vs normal), weight and size, never from a second typeface.

**The Signage Rule.** The expanded heavy cut is for signs: the panel headline, section heads, page titles and hall codes. It is never used for running text, buttons or labels.

## Layout

A single centred column, max 72rem (`max-w-6xl`), with a 16px gutter on phones and 32px from 768px. Sections breathe at 56px vertical padding on phones and 80px from 768px. The header is a fixed 56px bar on paper closed by a 2px ink rule.

The landing reads as one route, entrance to exit: header, the full-bleed orange plan panel (headline, proof line, then the plan box holding the search entrance, the halls, the corridor and the legend), the newest-postings directory, the white "read for" band, the exhibitor billing, the footer.

The floor plan is a flex-wrap of rooms. Each room's flex-grow is its posting count with a 9.5rem basis, so rooms are sized by what they hold and every row fills, leaving no holes at any width. Booths inside a room wrap on a 14px pitch (10px square, 4px gap). Directory rows use a fixed grid: a 1.5rem hall-code column, a 13rem billing column, the title and meta, then tags; on phones they collapse to code plus a stacked text column. The "read for" band splits 5:7 from 768px. Breakpoints are Tailwind's defaults (640, 768, 1024); the third nav link hides below 640px and the updated date below 768px.

**The Booth Arithmetic Rule.** One booth is ten postings and its ink is freshness (25% older, 60% this week, 100% the last two days). Booths are never decorative filler, never resized, and always explained by the legend beside them.

## Elevation & Depth

The system is flat: there are no shadows anywhere. Depth is a printed plan's depth, made from walls and grounds. Regions separate by a change of ground (paper, then orange, then white) and by 2px ink rules; rooms separate by shared walls. Hover deepens a surface with a faint ink wash (6–7% ink) rather than lifting it.

**The Printed Plan Rule.** Nothing casts a shadow, blurs, or floats. If something needs to stand apart, draw a wall around it or change its ground. The one sanctioned exception is the directory's page controls, which the owner asked to be persistent: they are fixed to the window edge but still drawn flat, walled and shadowless (see Page Column).

## Shapes

Structure is square. Walls are 2px ink rules: the header base, the plan box, section-head underlines, the "read for" band's top and bottom, the footer. Rooms on the plan each draw a 1px ink ring so neighbours meet in a 2px shared wall, and the plan box adds a 1px inset so outer walls match. The corridor, which holds everything that fits no hall, is set off by a dashed 2px top wall: circulation space, not a room. Booths and hall-code blocks are hard squares (0 radius). Within a list, rows divide with 1px rules at 15% ink.

Controls and tags carry a barely-softened corner (2px): buttons, the search input, nav tags, eligibility tags. The one larger curve is the logo's own rounded orange square, which belongs to the mark and is not a radius for the interface. The "You are here" mark is the only circle: an ink dot inside a 40%-ink halo.

**The Wall Rule.** All structure is drawn in ink at 2px. Shared walls are two 1px rings meeting; dashed is reserved for the corridor.

## Components

### Buttons
Blunt and printed: an ink slab with white type.
- **Shape:** barely-softened corner (2px).
- **Primary:** ink fill, white text, weight 600, 10px × 20px padding (12px vertical on phones), followed by an inline arrow. The label carries the live count where it can ("Search 2,054 postings").
- **Hover / Focus:** a colour transition at Tailwind's default 150ms; focus is the global 2px ink outline offset 2px.
- **Inline text action:** "Try again" and "and N more" links are weight 600, underlined, in ink.

### Navigation
The venue signpost, shared by the plan and the directory.
- **Style:** paper bar, 56px tall, 2px ink base rule. Logo left, then links in Label type (600, 0.875rem) with 4px × 8px padding and a 2px corner.
- **Active:** the page you are on keeps an orange tag (signage-orange fill, ink text) and `aria-current="page"`.
- **Hover:** a 6% ink wash.
- **Mobile:** "Exhibitors" hides below 768px; the "Updated" date shows from 1024px, in muted ink. Below 640px the bar wraps and the audience toggle takes its own full-width row.

### Audience Toggle
Splits the whole site into Students (every role that isn't full-time) and Full-time: the plan, the newest postings and the directory all follow it, and each half keeps its own saved filters.
- **Style:** two segments in one 2px ink wall with a 2px corner, Label type; the segments share a 2px ink divider.
- **Active:** the chosen half takes the orange tag fill (`aria-pressed`); the other is paper with a 6% ink hover wash.
- **Placement:** the right end of the navigation bar.

### Page Column
The directory's pagination: numbered boxes stacked vertically, pinned to the window's right edge from 1280px.
- **Boxes:** 40px wide, 36px tall, hard squares (0 radius), 2px ink walls shared between neighbours, tabular Label type. Eleven numbered slots: the first and last page always, and a run around the current page that slides at the ends so the column keeps its height. A gap box (three drawn 3px ink dots, stacked) marks skipped pages and never hides a single page.
- **Current page:** orange tag fill, ink text, `aria-current="page"`. Others: paper, inverting to ink with white text on hover.
- **Ends:** an ink step box above (previous) and below (next) with a drawn chevron; disabled ends turn paper with muted chevrons.
- **Below 1280px:** the same boxes run horizontally (five slots) in a bar fixed to the bottom edge, paper with a 2px ink top wall. A side column there would cover the cards.
- **Keys:** the left and right arrow keys turn pages unless focus is in a field.

### Directory Filters
- **Fields:** paper, 2px ink wall, 2px corner, white on focus, the global ink focus outline. A select with a value set takes the orange tag fill and weight 600, so active filters read at a glance.
- **Students:** search, job type, province, role, date posted, work mode, degree level (Master's welcome / Undergrad only / PhD only), co-op program (not needed / required). **Full-time:** search, province, role, date posted, work mode (the eligibility layer doesn't read full-time roles).

### Search Entrance
The first band inside the plan box, closed by a 2px ink wall: the "You are here" mark (ink dot with halo, Label type), a paper-filled input with a 2px ink border and 2px corner (10px × 12px padding, muted-ink placeholder, white fill on focus, orange-ink caret), and the primary button. Stacks vertically on phones.

### Chips (eligibility tags)
- **Style:** 2px corner, 2px × 8px padding, 0.75rem at weight 600, tinted fill with a 1px inset ring of the same hue (Master's welcome in emerald, Co-op program required in amber).
- **State:** tags are verdicts, not controls. A posting shows a tag only when its text is clear; uncertain stays untagged.

### Job Tags
The tags on a directory card, coloured by the question they answer (The One Question, One Colour Rule). All share the chip shape: 2px corner, 2px × 8px padding, caption type.
- **Job type:** Co-op fills signage orange with ink text; Internship fills ink with white text; part-time and contract are white with a 1px ink ring. Both fills are semibold. Hidden in the full-time half, where every role is full-time.
- **Facts:** work mode in Work Mode Sky, pay in Pay Violet (semibold, tabular figures), term in stone, each tinted with a 1px inset ring.
- **Requires:** a muted "Requires" label, then each requirement in Requirement Rose. The rules' own degree tags ("Undergrad only", "Grad students only") wear the stone degree verdict instead, so one answer has one colour.
- **Contrast:** every tag's text is at least 8.6:1 on its fill (ink on orange is the lowest).

### Hall Room (signature)
A ruled room on the floor plan that opens the directory filtered to its role. A 24px ink hall-code block with an orange expanded letter, the hall name in Title type, its count in tabular label type, then its booths. 12px padding, 1px ink ring. Hover and focus lay a 7% ink wash over the room and underline the name.

### Booth (signature)
A 10px ink square, 4px from its neighbours, at 25%, 60% or 100% opacity by freshness. On load booths ink in once: from 40% opacity to their level over 900ms on an expo ease-out (cubic-bezier(0.16, 1, 0.3, 1)), staggered 9ms per booth and offset 12 booths per hall so the plan fills largest hall first. They start visible, so nothing waits on the animation, and under reduced motion the animation is off.

### Directory Row
A posting set like a fair-booklet entry: hall-code block, employer in Billing type, title in Title type with a muted meta line (kind · city · term · pay), then eligibility tags. Rows divide with 1px rules at 15% ink; the whole row is one link to the original posting in a new tab, and a visited posting's title drops to muted ink.

### Browser Surfaces
Selection is signage orange with ink text. Focus everywhere is a 2px solid ink outline offset 2px. The scrollbar is ink on paper. Inputs use an orange-ink caret. Underlines sit 0.2em below the baseline.

## Do's and Don'ts

### Do:
- **Do** fill whole regions with signage orange (#ffa31a) and set ink on it; use orange ink (#9a4f00) whenever orange must be read on white or paper.
- **Do** draw structure with 2px ink rules, and let neighbouring rooms each draw a 1px ring so shared walls meet at 2px.
- **Do** set headlines, section heads and hall codes in Archivo at 125% width, weight 800, -0.01em; set everything else in Archivo at normal width.
- **Do** give controls and tags a 2px corner and keep walls, booths and hall codes square.
- **Do** compute every count from the data and set it in tabular figures.
- **Do** keep booths at 10px with a 4px gap, one booth per ten postings, inked 25/60/100% by freshness, with the legend beside them.
- **Do** use the 2px ink outline offset 2px for focus on every interactive element.
- **Do** switch the booth ink-in off under reduced motion.

### Don't:
- **Don't** add shadows, blurs or floating cards; separate with a wall or a change of ground.
- **Don't** use emerald or amber for anything except the two eligibility verdicts.
- **Don't** use the tag hues (sky, violet, rose) outside job tags, or give one answer two colours.
- **Don't** set running text, buttons or labels in the expanded signage cut.
- **Don't** introduce a second typeface; hierarchy comes from Archivo's width, weight and size.
- **Don't** round controls past 2px or use pill shapes; the logo's rounded square belongs to the mark only.
- **Don't** use dashed walls for anything but the corridor.
- **Don't** use booth squares as decoration or at any other size.
- **Don't** replace the ink focus outline with an orange glow ring.
