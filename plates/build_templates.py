"""Prepare clean, editable game-marketplace plates from the existing reference images.

Run only when changing the artwork; the web app serves the resulting PNGs.
Original photos and old PNGs are intentionally left untouched.
Requires Pillow and numpy (already present in the asset preparation environment).
"""
from pathlib import Path
import numpy as np
from PIL import Image, ImageFilter

ROOT = Path(__file__).parent
WIDTH, HEIGHT = 1670, 360
rng = np.random.default_rng(42)


def load(name):
    return Image.open(ROOT / name).convert('RGB').resize((WIDTH, HEIGHT), Image.Resampling.LANCZOS)


def blank(im, bounds):
    """Restore the original light plate material in a defined lettering zone.

    Estimate the color separately for each row from real unprinted pixels.
    Preserve border, flag and country markings, and blend only inside the zone.
    """
    x0, y0, x1, y1 = [round(v * s) for v, s in zip(bounds, (WIDTH, HEIGHT, WIDTH, HEIGHT))]
    arr = np.asarray(im).astype(np.float32)
    patch = arr[y0:y1, x0:x1]
    gray = patch.mean(axis=2)
    # The upper quartile is unprinted reflective material, not embossed glyphs.
    rows = []
    for row, lum in zip(patch, gray):
        light = row[lum >= np.percentile(lum, 72)]
        rows.append(np.median(light, axis=0))
    colors = np.array(rows)
    for channel in range(3):
        values = np.pad(colors[:, channel], (10, 10), mode='edge')
        colors[:, channel] = np.convolve(values, np.ones(21) / 21, mode='valid')
    noise = rng.normal(0, .8, size=(y1-y0, x1-x0, 1))
    fill = np.clip(colors[:, None, :] + noise, 0, 255)
    mask = Image.new('L', (WIDTH, HEIGHT))
    # The narrow margin makes the transition seamless while old characters stay fully masked.
    mask.paste(255, (x0+7,y0+7,x1-7,y1-7))
    alpha = np.asarray(mask.filter(ImageFilter.GaussianBlur(3))).astype(np.float32)[y0:y1,x0:x1,None]/255
    arr[y0:y1,x0:x1] = patch*(1-alpha)+fill*alpha
    return Image.fromarray(arr.clip(0,255).astype('uint8'))


def material(im):
    arr = np.array(im).astype(np.float32)
    light = (arr.min(axis=2) > 160) & ((arr.max(axis=2)-arr.min(axis=2)) < 45)
    y = np.linspace(0, np.pi, HEIGHT)[:, None]
    light_change = -3.2 + 3.2*np.sin(y) + rng.normal(0, .35, (HEIGHT,WIDTH))
    arr[light] += light_change[light,None]
    return Image.fromarray(arr.clip(0,255).astype('uint8'))


def main():
    # Source: the project's genuine photographic reference files and original blank Russian plate.
    sources = {
        'ru': ('pt_ru.png', [(0.782,0.12,0.975,0.68)]),
        'by': ('raw/by_1.img', [(0.155,0.055,0.977,0.91)]),
        'ua': ('raw/ua_ak.img', [(0.103,0.065,0.986,0.92)]),
        'kz': ('raw/kz_2.img', [(0.155,0.083,0.758,0.907),(0.770,0.083,0.985,0.907)]),
    }
    for key,(source,zones) in sources.items():
        im=load(source)
        for zone in zones: im=blank(im,zone)
        material(im).save(ROOT/f'plate_{key}_v2.png', optimize=True)


if __name__ == '__main__':
    main()
