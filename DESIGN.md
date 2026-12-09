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

<!-- impeccable:design-map -->
Name: JobHub
Colors: primary: signage-orange #ffa31a; tertiary: masters-tint #ecfdf5; neutral: ink #1b1b1b; primary: orange-ink #9a4f00; tertiary: masters-text #064e3b; tertiary: masters-ring #6ee7b7 (+7 more in the sidecar)
Fonts: Archivo (display, headline, hall-code, title, body, body-lead, label, billing, agate, caption)
Spacing: booth 10px, booth-gap 4px, room-pad 12px, gutter 16px, gutter-wide 32px, section 56px, section-wide 80px
Radius: none 0px, sm 2px
North Star: "The Fair That Never Closes"
Rules:
- The Panel Rule. Signage orange owns whole regions or a whole tag; it never appears as a thin accent line, an icon tint, or orange text on a light ground.
- The Verdict Colours Rule. Emerald and amber mean exactly two eligibility answers, Master's welcome and co-op program required.
- The One Question, One Colour Rule. On a job card each tag's colour names the question it answers: job type (orange Co-op, ink Internship, ink outline for part-time and contract), where (sky), pay (violet), what can rule you out (rose), who may apply (emerald, stone, amber).
- The One Family Rule. Every word is Archivo.
- The Signage Rule. The expanded heavy cut is for signs: the panel headline, section heads, page titles and hall codes.
- The Booth Arithmetic Rule. One booth is ten postings and its ink is freshness (25% older, 60% this week, 100% the last two days).
- The Printed Plan Rule. Nothing casts a shadow, blurs, or floats.
- The Wall Rule. All structure is drawn in ink at 2px.
Don't:
- Don't add shadows, blurs or floating cards; separate with a wall or a change of ground.
- Don't use emerald or amber for anything except the two eligibility verdicts.
- Don't use the tag hues (sky, violet, rose) outside job tags, or give one answer two colours.
- Don't set running text, buttons or labels in the expanded signage cut.
- Don't introduce a second typeface; hierarchy comes from Archivo's width, weight and size.
- Don't round controls past 2px or use pill shapes; the logo's rounded square belongs to the mark only.
- Don't use dashed walls for anything but the corridor.
- Don't use booth squares as decoration or at any other size.
- Don't replace the ink focus outline with an orange glow ring.
Full: .impeccable/design-full.md (read a section when you need its detail)
