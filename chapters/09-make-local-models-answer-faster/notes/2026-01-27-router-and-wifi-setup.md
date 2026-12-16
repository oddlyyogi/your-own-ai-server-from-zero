# Router and wifi setup (home and studio)

Tuesday 27 January 2026. The studio corner kept dropping video calls, so I
spent the evening sorting out the network.

## The hardware
- Router: the grey Kitewave HX-6 that came with the internet contract.
- Firmware updated tonight from 3.1.4 to 3.2.1.
- Admin page: http://192.168.50.1 (only works from inside the flat).

No passwords in this note. The admin password and both wifi passwords are in
the password manager, entry "Home router".

## Networks
- "mira-studio": 5 GHz, channel 36, for the laptop and the phone.
- "mira-home": 2.4 GHz, for the printer, the speaker and the old tablet.
- "mira-guest": separate guest network. I set a schedule so it switches itself
  off every night at 23:00 and comes back at 07:00. Guests cannot see the
  printer or my laptop.

## The fix that actually mattered
The router used to sit in the hallway cupboard, behind the coats. I moved it to
the top shelf of the living-room bookcase, about 4 metres closer to the studio
desk and with no door in between.

Speed test at the studio desk, same time of evening:
- Before the move: 38 Mbps down, 9 Mbps up, two bars.
- After the move: 410 Mbps down, 48 Mbps up, full bars.

Decision: keep it on the bookcase, even though it is ugly. A small plant pot in
front of it hides most of the blinking lights.

## Other settings
- The printer has a reserved address, 192.168.50.20, so the laptop always
  finds it.
- Automatic firmware updates: on, at 04:00.
- Remote admin from outside the flat: off.
- WPS button: off.
