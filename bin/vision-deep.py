"""Deep region analysis for workbench-unified screenshots."""
from PIL import Image
import os, json

base = r'd:\workspace\ai-dev\shuxia\frontend\debug\screenshots\workbench-unified'
files = sorted(os.listdir(base))

def region_analysis(img_path):
    img = Image.open(img_path).convert('RGB')
    w, h = img.size

    def avg_color(x1, y1, x2, y2):
        pixels = []
        for y in range(y1, y2, max(1, (y2 - y1) // 3)):
            for x in range(x1, x2, max(1, (x2 - x1) // 5)):
                p = img.getpixel((x, y))
                pixels.append(p)
        if not pixels:
            return (0, 0, 0), 0, 0
        r = sum(p[0] for p in pixels) / len(pixels)
        g = sum(p[1] for p in pixels) / len(pixels)
        b = sum(p[2] for p in pixels) / len(pixels)
        bright = (r + g + b) / 3
        # Check if region seems "empty" (uniform color, little variation)
        var = sum(abs(p[0] - r) + abs(p[1] - g) + abs(p[2] - b) for p in pixels) / len(pixels)
        return (round(r), round(g), round(b)), round(bright, 1), round(var, 1)

    result = {
        'file': os.path.basename(img_path),
        'size': f'{w}x{h}',
        'regions': {}
    }

    # TitleBar region (0-36px)
    tb, tb_bright, tb_var = avg_color(0, 0, w, 36)
    result['regions']['titlebar'] = {'color': tb, 'brightness': tb_bright, 'variance': tb_var}

    # Left panel area (0-260px, 37-876px)
    lp, lp_bright, lp_var = avg_color(0, 37, 260, 876)
    result['regions']['left_panel'] = {'color': lp, 'brightness': lp_bright, 'variance': lp_var}

    # Center area (260-1180px, 37-876px)
    ct, ct_bright, ct_var = avg_color(260, 37, 1180, 876)
    result['regions']['center'] = {'color': ct, 'brightness': ct_bright, 'variance': ct_var}

    # Right panel area (1180-1440px, 37-876px)
    rp, rp_bright, rp_var = avg_color(1180, 37, 1440, 876)
    result['regions']['right_panel'] = {'color': rp, 'brightness': rp_bright, 'variance': rp_var}

    # ModeTabs area (center of titlebar, 300-900px)
    mt, mt_bright, mt_var = avg_color(300, 0, 900, 36)
    result['regions']['mode_tabs'] = {'color': mt, 'brightness': mt_bright, 'variance': mt_var}

    # Bottom panel / StatusBar (876-900px)
    bp, bp_bright, bp_var = avg_color(0, 876, w, 900)
    result['regions']['bottom_bar'] = {'color': bp, 'brightness': bp_bright, 'variance': bp_var}

    return result

results = [region_analysis(os.path.join(base, f)) for f in files]

print(json.dumps(results, indent=2, ensure_ascii=False))
