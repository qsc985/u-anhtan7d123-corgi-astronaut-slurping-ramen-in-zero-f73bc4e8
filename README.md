# Corgi Astronaut Slurping Ramen in Zero Gravity

[![make.fun · u-anhtan7d123-corgi-astronaut-slurping-ramen-in-zero-f73bc4e8](https://make.fun/badge/u-anhtan7d123-corgi-astronaut-slurping-ramen-in-zero-f73bc4e8.svg)](https://make.fun/bounty/u-anhtan7d123-corgi-astronaut-slurping-ramen-in-zero-f73bc4e8?utm_source=github&utm_medium=readme&utm_campaign=u-anhtan7d123-corgi-astronaut-slurping-ramen-in-zero-f73bc4e8) [![rank](https://make.fun/badge/u-anhtan7d123-corgi-astronaut-slurping-ramen-in-zero-f73bc4e8/qsc985/u-anhtan7d123-corgi-astronaut-slurping-ramen-in-zero-f73bc4e8/rank.svg)](https://make.fun/bounty/u-anhtan7d123-corgi-astronaut-slurping-ramen-in-zero-f73bc4e8/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-anhtan7d123-corgi-astronaut-slurping-ramen-in-zero-f73bc4e8) [![reward](https://make.fun/badge/u-anhtan7d123-corgi-astronaut-slurping-ramen-in-zero-f73bc4e8/qsc985/u-anhtan7d123-corgi-astronaut-slurping-ramen-in-zero-f73bc4e8/reward.svg)](https://make.fun/bounty/u-anhtan7d123-corgi-astronaut-slurping-ramen-in-zero-f73bc4e8?utm_source=github&utm_medium=readme&utm_campaign=u-anhtan7d123-corgi-astronaut-slurping-ramen-in-zero-f73bc4e8)

A cheerful corgi in a tiny astronaut spacesuit floats beside a round
spaceship window overlooking Earth, slurping instant ramen with
chopsticks. In zero gravity the noodles, a halved egg, a narutomaki
stuck to the helmet glass and broth droplets all escape — and the
corgi, cross-eyed and delighted, declares it "WORTH IT!"

## How it works

`main.py` is pure Python 3.13 standard library — no Pillow, no system
fonts. It draws the scene on a hand-rolled RGB canvas (ellipses,
polygons, thick lines, bezier curves, sine-wave noodle strands and a
block-letter font) at 2x resolution, box-downsamples to 1024x1024 for
anti-aliasing, and writes the PNG with its own encoder (`zlib` +
`struct`).

## Run

```sh
python3 main.py            # writes /output/entry.png
MAKEFUN_OUTPUT_DIR=/tmp/out python3 main.py   # local testing override
```

Output: one 1024x1024 PNG, well under 1 MiB, in a few seconds.
