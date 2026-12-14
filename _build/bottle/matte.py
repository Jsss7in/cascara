# The bottle pictures with their see-through glass: render.mjs photographs each bottle on black and on white; where the
# two differ the background shows through (alpha = 1 − (white − black)), and the picture on black is the bottle's own light.
#   ~/ClaudeC/cascara/_dev/venv/bin/python _build/bottle/matte.py   (after node _build/bottle/render.mjs)
# → assets/shop/stand/<kind>-<ml>.webp (large, for the table in the shop's picture) and assets/bottle/<kind>-<ml>.webp (small)
import pathlib, json
import numpy as np
from PIL import Image

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent.parent
NAME = {'original': 'original', 'cozy': 'cozy-spice'}
sizes = {}
for ml in (500, 200):
    for kind in ('original', 'cozy'):
        k = np.asarray(Image.open(HERE / 'out' / f'{kind}-{ml}-k.png').convert('RGB')).astype(np.float32) / 255
        w = np.asarray(Image.open(HERE / 'out' / f'{kind}-{ml}-w.png').convert('RGB')).astype(np.float32) / 255
        a = np.clip(1 - (w - k).mean(2), 0, 1)
        # glass that only bends the light is never quite clear in a picture: keep a breath of it, so the bottle's shape reads
        rgb = np.where(a[..., None] > 1e-3, k / np.maximum(a[..., None], 1e-3), 0).clip(0, 1)
        rgba = np.dstack([rgb, a])
        ys, xs = np.where(a > .02)
        rgba = rgba[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
        im = Image.fromarray((rgba * 255).round().astype(np.uint8), 'RGBA')
        for folder, h in (('shop/stand', 1400), ('bottle', 640)):
            s = im.resize((round(im.width * h / im.height), h), Image.LANCZOS)
            s.save(ROOT / 'assets' / folder / f'{NAME[kind]}-{ml}.webp', quality=90, method=6, exact=False)
            sizes[f'{folder}/{ml}'] = s.size
print(json.dumps(sizes))
