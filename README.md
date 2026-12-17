# Deny Everything: The Cat on the Keyboard

![make.fun](https://make.fun/badge/u-jackxyz72-deny-everything-the-cat-on-the-keyboard-ffa826e7.svg)
![rank](https://make.fun/badge/u-jackxyz72-deny-everything-the-cat-on-the-keyboard-ffa826e7/rsronihasan5/u-jackxyz72-deny-everything-the-cat-on-the-keyboard-ffa826e7-entry/rank.svg)
![reward](https://make.fun/badge/u-jackxyz72-deny-everything-the-cat-on-the-keyboard-ffa826e7/rsronihasan5/u-jackxyz72-deny-everything-the-cat-on-the-keyboard-ffa826e7-entry/reward.svg)

Entry for the make.fun bounty
[Deny Everything: The Cat on the Keyboard](https://make.fun/c/u-jackxyz72-deny-everything-the-cat-on-the-keyboard-ffa826e7).

`main.py` (Python standard library only) hand-draws one 1024x1024
picture-book frame and writes it to `/output/entry.png` (or
`$OUTPUT_DIR/entry.png` when that variable is set): an orange tabby
caught sitting squarely on a keyboard at 3:14 a.m., one paw still
planted on the glowing home row, the other raised palm-out in denial,
enormous innocent eyes aimed at the viewer, a "WASN'T ME!" speech
bubble — while the monitor behind it glows with the gibberish e-mail it
just sent: **EMAIL SENT! TO: THE BOSS — I QUIT! ;;;ASDF;;;**, signed
with a paw print. Around the gag: a "NO CATS!" sticky note, flying
keycaps, a spilled mug, hind feet on the bottom row, and a tail curled
possessively around the mouse.

Everything is rasterised from scratch — shapes plus a tiny 5x7 bitmap
font — at 2x and box-downsampled for smooth edges, then encoded as a
PNG with `zlib`/`struct`. No assets, no network, deterministic output.

Run it with:

```sh
python3 -P -s main.py
```
