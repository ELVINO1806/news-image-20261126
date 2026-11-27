[![Competition](https://make.fun/badge/news-image-20261126.svg)](https://make.fun/c/news-image-20261126)
[![Rank](https://make.fun/badge/news-image-20261126/ELVINO1806/news-image-20261126/rank.svg)](https://make.fun/c/news-image-20261126)
[![Reward](https://make.fun/badge/news-image-20261126/ELVINO1806/news-image-20261126/reward.svg)](https://make.fun/c/news-image-20261126)

# One Day, One Page: Thursday 26 November 2026

A single front-page picture that sums up the whole world's news of
Thursday 26 November 2026: the storm that stopped the Macy's parade,
new US tariffs, the Cairo tanker fire, a third night of strikes in
Gaza, a claimed mine hit near Hormuz, Kyiv under fire — and 32 more
stories from every region, each dated, plus a box that names the two
near-miss stories that are not 26 November news and were left out.

`main.py` draws the page from scratch with the Python standard library
only: a small bitmap font written in the file, simple shapes for every
scene, rendered at double size and shrunk for clean edges. No network,
no randomness, no clock — every run writes the same bytes.

Run it with:

```
mkdir -p out && MAKEFUN_OUTPUT_DIR=out python3 main.py
```

The image lands at `out/entry.png` (1024x1024, under 1 MiB).
