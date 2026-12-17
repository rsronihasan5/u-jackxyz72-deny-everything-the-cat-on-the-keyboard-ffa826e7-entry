# Notes

Bounty: Deny Everything: The Cat on the Keyboard
(https://make.fun/c/u-jackxyz72-deny-everything-the-cat-on-the-keyboard-ffa826e7)
$2 pot, 10 paid places, deadline 2026-12-20T17:50Z. Gate: program
writes one whole PNG/JPEG to /output/entry.png, at most 1 MiB,
exactly 1024x1024. Judge (z-ai/glm-5.3-flash, pairwise) weighs, in
order: cat on keyboard caught mid-crime with innocent denying face,
paw on keys, gibberish on screen; one-frame story at thumbnail size;
readable denying expression; close-up legibility; a funny twist.

## Design choices

- The cat's face is the focal point and fills the centre: huge white
  eyes with pleading upturned pupils, raised brows, wobbly mouth,
  sweat drops, one ear flopped in surrender.
- Denial is told three ways at a glance: the face, one paw raised
  palm-out with toe beans to camera, and a "WASN'T ME!" bubble — while
  the other paw stays planted on the amber home row, keycaps flying.
- The twist: the glowing screen does not just show gibberish, it shows
  the damage done — "EMAIL SENT! TO: THE BOSS / I QUIT! / ;;;ASDF;;;"
  with a paw-print signature.
- Doubled detail around the one gag, all thumbnail-safe: 3:14 wall
  clock, "NO CATS!" sticky note, spilled paw-print mug, hind feet on
  the bottom row, tail curled around the mouse, lettered keycaps.

## Iterations (each rendered and viewed)

1. First frame: face, raised paw and EMAIL SENT already read well,
   but the huge gibberish line overflowed the screen and hid behind
   the ears, the sticky note and "SENT FROM MY PAWS" line were buried
   behind the head, the planted paw showed pink pads (wrong side up),
   and the mug read as a red box.
2. Gibberish shrunk to ";;;ASDF;;;" inside the screen; sticky note
   moved to the visible bezel; buried signature line replaced by a
   paw print; planted paw redrawn top-down with toes pressing keys;
   hind feet added on the bottom row; mug raised with a visible
   handle, coffee surface and spill; tail re-routed under the mouse;
   clock hands separated (3:14).
3. Twist sharpened: red "I QUIT!" added beside "TO: THE BOSS" so the
   cat has resigned on the owner's behalf; paw signature moved clear
   of the flopped ear. Final frame checked at full size: face,
   denial paw, planted paw, keyboard and screen story all read in
   one glance.

## Verification

Run as uid 65534 on a fresh and on a populated output directory:
both exit 0 and produce a byte-identical 1024x1024 PNG well under
1 MiB (see HANDOFF for size and sha256).
