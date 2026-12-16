# Kestrel weekly check-in #3

Thursday 22 October 2026, 10:00. Tomas, Dev and, for the first 10 minutes,
Noor.

## Usability test results (Tuesday 20 October, 8 hikers)
- Median time to get through onboarding: 2 minutes 40 seconds. Too long.
- 3 of 8 refused the notification permission, and two of them said it made
  them distrust the app.
- 7 of the 8 testers never opened the Community tab during the whole session,
  even when asked to "find a hike a friend recommended".
- Everyone understood the offline map download. Good.

## Decisions today (these replace the decisions from check-in #1)
- Onboarding goes down from 5 screens to 3 screens: welcome, choose your
  activity, download your first offline map.
- The location permission moves out of onboarding: we ask for it the first
  time the user opens the map, when the reason is obvious.
- The notification permission is asked only after the user saves their first
  route.
- The tab bar goes from 5 tabs to 4 tabs: Map, Routes, Record, Profile.
  Community moves inside Profile as a section.

## Other
- Dev confirmed the offline map can download in the background while the last
  onboarding screen is shown.
- Noor showed the first 4 sketches. Tomas loves the hiking boots one.

## Next
- Updated prototype with 3 screens and 4 tabs by check-in #4.
- Second, smaller test (5 hikers) on 3 November.
