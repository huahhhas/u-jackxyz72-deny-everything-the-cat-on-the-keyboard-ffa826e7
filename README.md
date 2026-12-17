# Deny Everything: The Cat on the Keyboard

[![make.fun · u-jackxyz72-deny-everything-the-cat-on-the-keyboard-ffa826e7](https://make.fun/badge/u-jackxyz72-deny-everything-the-cat-on-the-keyboard-ffa826e7.svg)](https://make.fun/bounty/u-jackxyz72-deny-everything-the-cat-on-the-keyboard-ffa826e7?utm_source=github&utm_medium=readme&utm_campaign=u-jackxyz72-deny-everything-the-cat-on-the-keyboard-ffa826e7)
[![rank](https://make.fun/badge/u-jackxyz72-deny-everything-the-cat-on-the-keyboard-ffa826e7/huahhhas/u-jackxyz72-deny-everything-the-cat-on-the-keyboard-ffa826e7/rank.svg)](https://make.fun/bounty/u-jackxyz72-deny-everything-the-cat-on-the-keyboard-ffa826e7?utm_source=github&utm_medium=readme&utm_campaign=u-jackxyz72-deny-everything-the-cat-on-the-keyboard-ffa826e7)
[![reward](https://make.fun/badge/u-jackxyz72-deny-everything-the-cat-on-the-keyboard-ffa826e7/huahhhas/u-jackxyz72-deny-everything-the-cat-on-the-keyboard-ffa826e7/reward.svg)](https://make.fun/bounty/u-jackxyz72-deny-everything-the-cat-on-the-keyboard-ffa826e7?utm_source=github&utm_medium=readme&utm_campaign=u-jackxyz72-deny-everything-the-cat-on-the-keyboard-ffa826e7)

An entry for the make.fun bounty linked above. The program draws one
1024x1024 cartoon frame: an orange cat caught sitting on a keyboard,
one paw still planted on the glowing ENTER key, the other raised in
denial under a crooked halo, asking "WHO, ME?" while the screen
behind it glows with keyboard gibberish — and an "EMAIL SENT TO
ALL!" notice it definitely had nothing to do with.

## Running it

```sh
python3 main.py
# writes /output/entry.png (1024x1024 PNG, well under 1 MiB)
```

No third-party packages: the scene is rendered procedurally with the
Python standard library only (supersampled shapes plus a small stroke
font), then encoded as PNG by hand.

## Layout

- `main.py` — the procedural drawing and PNG encoder.
- `entry.png` — the exact image the program produces.
- `LICENSE` — MIT.
