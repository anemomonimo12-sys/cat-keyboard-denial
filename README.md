# Deny Everything: The Cat on the Keyboard

One-frame cartoon, drawn by a pure-stdlib Python program: a huge orange
cat sits on the keyboard, one paw still planted on the keys, the other
raised in denial, while the monitor glows with the gibberish it typed --
and the "I QUIT!!" mail to the boss it just sent.

Run: `python3 main.py` writes a 1024x1024 PNG to `/output/entry.png`
(falling back to `./entry.png` if `/output` is not writable). No
dependencies; the PNG encoder and rasterizer are hand-rolled on
`zlib`/`struct`, supersampled 2x for smooth edges.
