#!/usr/bin/env python3
"""Paint an American Airlines (2013 'silver + flag tail') livery on FlightGear A320 and E175 textures.
Title text uses DejaVu Sans Bold; the tail is a simplified flag (blue field over red/white stripes)."""
from PIL import Image, ImageDraw, ImageFont
import numpy as np
BOLD = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
NAVY, RED, WHITE, TITLE = (32, 64, 140), (200, 16, 46), (238, 240, 242), (54, 73, 90)

def flag(arr, box, cutoff_y=None, exclude_x_lt=None, aft_dir=0, exclude_box=None):
    """Paint the flag on the fin pixels inside box (x0,y0,x1,y1). Texture 'up' is the fin tip."""
    x0, y0, x1, y1 = box
    reg = arr[y0:y1, x0:x1]
    rgb = reg[..., :3].astype(float); a = reg[..., 3] if reg.shape[2] == 4 else np.full(rgb.shape[:2], 255)
    m = (a > 10) & (rgb.mean(2) > 60) & (rgb.mean(2) < 252)
    yy, xx = np.mgrid[0:reg.shape[0], 0:reg.shape[1]]
    if cutoff_y is not None: m &= (yy + y0) < cutoff_y
    if exclude_x_lt is not None: m &= (xx + x0) >= exclude_x_lt
    if exclude_box is not None:
        ex0, ey0, ex1, ey1 = exclude_box; m &= ~(((xx + x0) >= ex0) & ((xx + x0) < ex1) & ((yy + y0) >= ey0) & ((yy + y0) < ey1))
    from scipy import ndimage
    lab, n = ndimage.label(m)
    if n > 1: m = lab == (np.argmax(np.bincount(lab.ravel())[1:]) + 1)     # the fin only (largest piece)
    rows = np.where(m.any(1))[0]
    if not len(rows): return
    top, bot = rows.min(), rows.max(); h = bot - top + 1
    v = (yy - top) / h - aft_dir * 0.12 * (xx / reg.shape[1] - 0.5)       # slant stripes slightly toward the rear
    shade = (rgb.mean(2) / max(1, np.percentile(rgb.mean(2)[m], 90)))[..., None].clip(0.75, 1.05)
    col = np.zeros_like(rgb)
    blue = v < 0.40
    band = ((v - 0.40) / 0.60 * 7).astype(int)
    col[:] = WHITE; col[(~blue) & (band % 2 == 0)] = RED; col[blue] = NAVY
    out = (col * shade).clip(0, 255)
    rgb[m] = out[m]; reg[..., :3] = rgb.astype(np.uint8)

def title(im, xy, text, size, fill=TITLE):
    d = ImageDraw.Draw(im); f = ImageFont.truetype(BOLD, size)
    d.text(xy, text, font=f, fill=fill + ((255,) if im.mode == 'RGBA' else ()))

# ---------------- A320 family (1024 x 1024, A320-Blank base: already polished silver) ----------------
im = Image.open('A320-family/Models/Liveries/A320-Blank.png').convert('RGB'); s = 1024/768
arr = np.array(im)
flag(arr, (int(80*s), int(580*s), int(350*s), int(765*s)))
flag(arr, (int(425*s), int(580*s), int(690*s), int(765*s)))
im = Image.fromarray(arr)
title(im, (int(150*s), int(60*s)), 'American', 34)          # left side: nose at the left of the top strip
title(im, (int(470*s), int(190*s)), 'American', 34)         # right side: nose at the right of the lower strip
im.save('A320-family/Models/Liveries/A320-AAL-web.png'); im.save('A320-family/Models/Wings/Liveries/A320-AAL-web.png')

# ---------------- E175 (2048 x 1024, white base with alpha) ----------------
im = Image.open('E-jet-family/Models/blank175.png').convert('RGBA'); s = 2048/768
arr = np.array(im).astype(float)
silver = np.array([0.80, 0.82, 0.85])
body = (arr[..., 3] > 10)
arr[..., :3][body] = arr[..., :3][body] * silver                  # white paint -> AA silver
arr = arr.clip(0, 255).astype(np.uint8)
flag(arr, (int(10*s), int(15*s), int(160*s), int(150*s)), cutoff_y=int(133*s), aft_dir=-1)    # right side fin (aft = left)
flag(arr, (int(595*s), int(165*s), int(755*s), int(300*s)), cutoff_y=int(283*s), aft_dir=1, exclude_box=(0, 0, int(700*s), int(216*s)))   # left side fin (aft = right)
im = Image.fromarray(arr)
title(im, (int(330*s), int(142*s)), 'American Eagle', 54)   # right side (top strip, nose right)
title(im, (int(222*s), int(284*s)), 'American Eagle', 54)   # left side (lower strip, nose left)
im.save('E-jet-family/Models/AAL175-web.png')
print('painted')
