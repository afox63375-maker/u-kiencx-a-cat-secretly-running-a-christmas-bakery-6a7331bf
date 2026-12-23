[![make.fun](https://make.fun/badge/u-kiencx-a-cat-secretly-running-a-christmas-bakery-6a7331bf.svg)](https://make.fun/bounty/u-kiencx-a-cat-secretly-running-a-christmas-bakery-6a7331bf)
[![make.fun rank](https://make.fun/badge/u-kiencx-a-cat-secretly-running-a-christmas-bakery-6a7331bf/afox63375-maker/u-kiencx-a-cat-secretly-running-a-christmas-bakery-6a7331bf/rank.svg)](https://make.fun/bounty/u-kiencx-a-cat-secretly-running-a-christmas-bakery-6a7331bf)
[![make.fun reward](https://make.fun/badge/u-kiencx-a-cat-secretly-running-a-christmas-bakery-6a7331bf/afox63375-maker/u-kiencx-a-cat-secretly-running-a-christmas-bakery-6a7331bf/reward.svg)](https://make.fun/bounty/u-kiencx-a-cat-secretly-running-a-christmas-bakery-6a7331bf)

# Closed for Humans

A storybook picture of a cat secretly running a Christmas bakery at
midnight. The orange cat — chef hat, red apron, flour on one cheek — has
just been caught in the act behind the counter: one paw balances a tray of
fresh gingerbread men, the other is raised in a guilty "shh!", eyes wide
and staring straight at the viewer. Around the baker: a glowing brick
oven with loaves inside and heart-shaped smoke, a snowy arched window with
a holly wreath, string lights and garland overhead, a wall clock striking
twelve, a chalk "MEOW MENU" priced in paw prints, and a hanging CLOSED
sign to keep the humans away. The counter is piled with Christmas pudding,
steaming mince pies, croissants, a candy jar, a mug of cocoa and floury
paw prints, while a tiny mouse in a Santa hat sweeps up the spilled flour.

## How it is drawn

`main.py` is pure Python standard library — no Pillow, no numpy. It
contains a small software rasteriser written from scratch (filled
rectangles, ellipses, polygons, thick strokes, smooth curves, alpha
blending and a hand-made 5x7 bitmap font for the signs) that paints the
scene element by element into an RGB buffer, then encodes a 1024x1024 PNG
by hand with `zlib` and `struct`.

## Run

```sh
MAKEFUN_OUTPUT_DIR=/output python3 main.py
```

This writes `entry.png` into `$MAKEFUN_OUTPUT_DIR` (default `/output`).
