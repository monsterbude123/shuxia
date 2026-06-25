"""Analyze workbench-unified screenshots for basic visual properties."""
from PIL import Image
import os, hashlib, json, sys

base = r'd:\workspace\ai-dev\shuxia\frontend\debug\screenshots\workbench-unified'
files = sorted(os.listdir(base))

def sha256(fpath):
    with open(fpath, 'rb') as f:
        return hashlib.sha256(f.read()).hexdigest()

def analyze(img_path):
    img = Image.open(img_path).convert('RGB')
    w, h = img.size
    pixels = []
    for y in range(0, h, max(1, h // 10)):
        for x in range(0, w, max(1, w // 10)):
            pixels.append(img.getpixel((x, y)))

    dark = sum(1 for p in pixels if max(p) < 50)
    white = sum(1 for p in pixels if min(p) > 200)
    mid = len(pixels) - dark - white
    avg_bright = sum(sum(p) / 3 for p in pixels) / len(pixels)

    # Region analysis
    # TitleBar: rows 0-36
    tb_pixels = []
    for y in range(0, min(36, h)):
        for x in range(0, w, max(1, w // 10)):
            tb_pixels.append(img.getpixel((x, y)))
    tb_avg = sum(sum(p) / 3 for p in tb_pixels) / len(tb_pixels) if tb_pixels else 0

    # StatusBar: last 24 rows
    sb_pixels = []
    for y in range(max(0, h - 24), h):
        for x in range(0, w, max(1, w // 10)):
            sb_pixels.append(img.getpixel((x, y)))
    sb_avg = sum(sum(p) / 3 for p in sb_pixels) / len(sb_pixels) if sb_pixels else 0

    # Center region: rows 100-700
    ct_pixels = []
    for y in range(100, min(700, h)):
        for x in range(0, w, max(1, w // 10)):
            ct_pixels.append(img.getpixel((x, y)))
    ct_dark = sum(1 for p in ct_pixels if max(p) < 50) / len(ct_pixels) * 100 if ct_pixels else 0

    return {
        'size': f'{w}x{h}',
        'dark_pct': round(dark / len(pixels) * 100, 1),
        'white_pct': round(white / len(pixels) * 100, 1),
        'mid_pct': round(mid / len(pixels) * 100, 1),
        'avg_brightness': round(avg_bright, 1),
        'titlebar_brightness': round(tb_avg, 1),
        'statusbar_brightness': round(sb_avg, 1),
        'center_dark_pct': round(ct_dark, 1),
    }

hashes = {}
results = []
for f in files:
    fpath = os.path.join(base, f)
    h = sha256(fpath)
    size = os.path.getsize(fpath)
    analysis = analyze(fpath)

    dup_of = hashes.get(h)

    results.append({
        'file': f,
        'size_bytes': size,
        'dimensions': analysis['size'],
        'dark_pct': analysis['dark_pct'],
        'white_pct': analysis['white_pct'],
        'mid_pct': analysis['mid_pct'],
        'avg_brightness': analysis['avg_brightness'],
        'titlebar_brightness': analysis['titlebar_brightness'],
        'statusbar_brightness': analysis['statusbar_brightness'],
        'center_dark_pct': analysis['center_dark_pct'],
        'duplicate_of': dup_of,
    })
    if h not in hashes:
        hashes[h] = f

print(json.dumps(results, indent=2, ensure_ascii=False))
