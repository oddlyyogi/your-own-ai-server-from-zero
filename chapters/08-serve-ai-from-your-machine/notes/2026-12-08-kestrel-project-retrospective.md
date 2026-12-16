# Kestrel Trails: project retrospective

Written Tuesday 8 December 2026, four days after the handoff. Long, on purpose:
this is the note I want to read before the next big project.

## Summary
Nine weeks, from the kick-off on 2 October to the handoff on 4 December. I
redesigned onboarding and the main navigation of the Kestrel Trails app, tested
it twice with real hikers, and handed Dev a component library with every
screen state. The project finished on time. It did not finish on budget for
me, and that is the main lesson below.

## Timeline
- 2 Oct: kick-off with Tomas Reyna and Dev Ashworth.
- 8 Oct: first weekly check-in. We planned 5 onboarding screens and a tab bar
  with 5 tabs.
- 20 Oct: first usability test, 8 hikers recruited through the Kestrel
  newsletter.
- 22 Oct: check-in #3. Based on the test we cut onboarding to 3 screens and
  the tab bar to 4 tabs.
- 3 Nov: second test, 5 hikers.
- 12 Nov: change request for the offline maps banner, approved.
- 16 Nov: accessibility audit.
- 20 Nov: Noor's final illustrations arrived.
- 4 Dec: handoff meeting, 14:00, and the final invoice sent the same day.

## What the research changed
The biggest shift came from the first test. We had assumed people would accept
two permission requests up front if we explained them well. They did not: 3 of
8 refused notifications, and two of them said it made them distrust the app.
Moving the location request to the first time the map opens, and the
notification request to after the first saved route, removed two screens and
most of the distrust.

The Community tab was the other surprise. 7 of 8 testers never opened it. When
Dev finally pulled the analytics in week 4, only 3 percent of sessions in the
last quarter had opened Community at all. We could have known that in week 1 if
I had asked for the numbers instead of waiting for the test. Community now
lives as a section inside Profile.

After the changes, the second test showed a median onboarding time of 58
seconds, down from 2 minutes 40. All 5 testers reached their first map. Five
people is a small test; the real number will come from the app release.

## Design decisions worth remembering
- Three onboarding screens: welcome, choose your activity, download your first
  offline map.
- Four tabs: Map, Routes, Record, Profile.
- The offline map download starts in the background on the last onboarding
  screen, so the user does not wait on a progress bar.
- Kite Sans everywhere, with the heavier weight for all labels on the map,
  because the light weight disappears in bright sunlight.
- Empty, loading, error and offline states for every screen. Dev asked for
  this on day one and it was the right call.

## Budget and hours
This is the part I need to read twice.

- Original fixed price: 14,000 EUR, estimated from my rate of 85 EUR an hour,
  which means I planned for about 165 hours.
- Change request (offline maps banner): plus 800 EUR. Final total invoiced:
  14,800 EUR.
- Hours I actually tracked: 176 hours.
- Effective hourly rate: 14,800 / 176 = 84.09 EUR an hour, a little under my
  own rate.

Where the extra hours went: the second round of prototype changes after the
first test (about 12 hours I had not planned), and the accessibility fixes
(about 7 hours). The change request itself was quoted correctly.

So the money is fine, but the estimate was too tight. Rule for the next fixed
price: estimate the hours, then add a 15 percent buffer for research-driven
changes, and say so in the proposal.

## Accessibility
The audit on 16 November found 23 colour contrast issues, almost all of them
light green text or icons on white. 21 were fixed before the handoff. The other
2 are on the map legend, which uses colours that match printed trail signs, so
Kestrel wants to keep them for now. They are logged for phase 2 with a note
explaining why.

We also checked every screen at the largest system text size. The tab labels
wrapped onto two lines, so the tab bar now hides labels at the two largest
sizes and keeps the icons, with spoken labels for screen readers.

## Working with Noor and Dev
Noor delivered all 12 illustrations by 20 November, as promised, as SVG with
PNG fallbacks. Splitting the work clearly helped: I decided placement and size,
she decided style. Her hiking boots illustration is going to be the first
picture on the app store page. Because Kestrel paid her directly, none of her
fee touched my budget, which kept the numbers above simple.

Dev was the best developer partner I have had in a while. He reviewed
components every Wednesday, so nothing in the handoff surprised him. The
handoff file has 64 components and 31 screens.

## What I would do differently
1. Ask for the analytics in week 1, before designing anything.
2. Add the 15 percent buffer to fixed prices (see above).
3. Run the accessibility check from the first prototype, not in week 7.
4. Put change requests in writing the same day. Tomas approved the banner in a
   call, and I only sent the written quote the next morning. It worked out, but
   it should not depend on goodwill.

## Personal notes from these nine weeks
I lost two working days in the week of 9 November to a cold, which is part of
why the hours ran over. I kept cycling to the co-working space three days a
week the whole time, even in the November rain; the mudguards only went on at
the end of November. The new desk made the long component weeks much easier on my
back; standing during the weekly calls really helped. Big Leaf grew a 41 cm
leaf in the middle of all this, which felt like a good omen.

I also noticed I stopped reading for most of October. Two books in two months
is my lowest of the year. Protect the evenings on the next big project.

## Next steps
- Kestrel plans to release the new onboarding in late January 2027. Tomas will
  share the onboarding completion numbers after 30 days. The target is still
  above 60 percent (it was 41 percent before).
- Tomas wants a quote for phase 2 (trip planning and the 2 deferred
  accessibility fixes) by 15 January 2027. Quote it at 85 EUR an hour plus the
  15 percent buffer.
- INV-2026-010 (10,600 EUR) is due on 18 December.
