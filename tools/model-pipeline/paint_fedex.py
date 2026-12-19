#!/usr/bin/env python3
"""Paint FedEx Express liveries for the FlightGear 767-300 and 757-200 textures, using artwork from the 777F FDX texture."""
import numpy as np
from PIL import Image

PURPLE = np.array([77, 20, 140], np.float32)
WHITE = np.array([244, 244, 242], np.float32)
BELLY = np.array([170, 174, 180], np.float32)

src777 = Image.open('777/Models/Liveries-F/FDX.png').convert('RGBA')
S7 = 2048 / 900.0
def crop777(x0, y0, x1, y1):
    return src777.crop((int(x0 * S7), int(y0 * S7), int(x1 * S7), int(y1 * S7)))

# Fuselage logo, nose-left orientation (row 1 of the 777 texture) and its mirror image (row 2)
LOGO_L = crop777(125, 145, 282, 216)
LOGO_R = crop777(618, 360, 772, 430)
TAIL_LOGO = crop777(785, 78, 856, 106)

def key_white(im, thresh=200):
    """Make near-white/light-gray background transparent so only the purple/orange logo is pasted."""
    a = np.asarray(im.convert('RGBA')).astype(np.float32)
    bright = a[..., :3].min(-1)
    sat = a[..., :3].max(-1) - a[..., :3].min(-1)
    alpha = np.where((bright > thresh) & (sat < 30), 0, 255).astype(np.uint8)
    out = a.astype(np.uint8); out[..., 3] = alpha
    return Image.fromarray(out)

def key_purple(im):
    """For the tail logo: keep the white 'Fed' and orange 'Ex', drop the purple background."""
    a = np.asarray(im.convert('RGBA')).astype(np.float32)
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    purple = (b > r + 25) & (r < 140)
    out = a.astype(np.uint8); out[..., 3] = np.where(purple, 0, 255).astype(np.uint8)
    return Image.fromarray(out)

def paste_scaled(dst, logo, box):
    x0, y0, x1, y1 = [int(v) for v in box]
    lg = logo.resize((x1 - x0, y1 - y0), Image.LANCZOS)
    dst.alpha_composite(lg, (x0, y0))

def diag_purple(arr, band, nose_left, x_top, x_bottom, bg_test):
    """Paint the aft fuselage purple behind a diagonal line from (x_top at band top) to (x_bottom at band bottom)."""
    y0, y1 = band
    for y in range(y0, y1):
        t = (y - y0) / max(1, (y1 - y0))
        xb = x_top + (x_bottom - x_top) * t
        row = arr[y]
        if nose_left:
            sl = slice(int(xb), row.shape[0])
        else:
            sl = slice(0, int(xb))
        seg = row[sl]
        m = ~bg_test(seg)
        seg[m, :3] = PURPLE

# ---------------- 767-300 (2048x2048) ----------------
def paint_767():
    S = 2048 / 900.0
    im = Image.open('767-300/Models/DAL.png').convert('RGBA')
    a = np.asarray(im).astype(np.float32)
    rgb = a[..., :3]
    black = lambda seg: seg[..., :3].max(-1) < 18
    navy = (rgb[..., 2] > rgb[..., 0] + 15) & (rgb[..., 0] < 90) & (rgb[..., :3].max(-1) > 18)
    red = (rgb[..., 0] > rgb[..., 2] + 50)
    H = a.shape[0]
    yy = np.arange(H)[:, None]
    fus = (yy < int(232 * S))
    tail = (yy >= int(232 * S)) & (yy < int(575 * S))
    eng = (yy >= int(600 * S))
    # fuselage: belly gray, white body, erase logos/registration/windows
    a[fus & navy, :3] = BELLY
    for (x0, y0, x1, y1) in [(110, 15, 250, 45), (615, 30, 670, 46), (655, 138, 795, 168), (230, 152, 280, 168),
                             (120, 38, 760, 52), (230, 160, 790, 175)]:
        X0, Y0, X1, Y1 = [int(v * S) for v in (x0, y0, x1, y1)]
        reg = a[Y0:Y1, X0:X1]
        dark = reg[..., :3].min(-1) < 215
        light = reg[..., :3].max(-1) > 25
        reg[dark & light, :3] = WHITE
    a[fus & red, :3] = WHITE
    # tail halves and stabilizer pieces purple
    m = tail & ~(rgb.max(-1) < 18)
    a[m, :3] = PURPLE
    # engines: light gray nacelles, keep chrome lips (bright, unsaturated)
    a[eng & navy, :3] = np.array([226, 228, 230], np.float32)
    # aft fuselage purple sweep: row 1 nose-left (tail at right), row 2 nose-right (tail at left)
    diag_purple(a, (int(15 * S), int(106 * S)), True, 800 * S, 730 * S, black)
    diag_purple(a, (int(135 * S), int(229 * S)), False, 90 * S, 160 * S, black)
    out = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
    lg = key_white(LOGO_L); lr = key_white(LOGO_R)
    paste_scaled(out, lg, (105 * S, 18 * S, 265 * S, 70 * S))      # row 1 forward fuselage (nose left)
    paste_scaled(out, lr, (640 * S, 142 * S, 800 * S, 194 * S))     # row 2 forward fuselage (nose right)
    tl = key_purple(TAIL_LOGO)
    # tail logos: left half (trailing edge left) and right half, set horizontally mid-fin
    paste_scaled(out, tl, (95 * S, 330 * S, 245 * S, 390 * S))
    paste_scaled(out, tl, (655 * S, 330 * S, 805 * S, 390 * S))
    out.convert('RGB').save('767-300/Models/_FDX.png')
    print('767 FedEx texture written')

# ---------------- 757-200 (1024x1024) ----------------
def paint_757():
    S = 1024 / 900.0
    im = Image.open('757-200/Models/Liveries/UAL.png').convert('RGBA')
    a = np.asarray(im).astype(np.float32)
    rgb = a[..., :3]
    bgc = np.array([88, 88, 88], np.float32)
    isbg = lambda seg: np.abs(seg[..., :3] - bgc).max(-1) < 10
    H = a.shape[0]
    yy = np.arange(H)[:, None]; xx = np.arange(H)[None, :]
    # tails (blue/gold globe) -> purple
    t1 = (yy < int(140 * S)) & (xx > int(720 * S))
    t2 = (yy > int(612 * S)) & (yy < int(765 * S)) & (xx < int(195 * S))
    fins = (yy < int(115 * S)) & (((xx > int(400 * S)) & (xx < int(490 * S))) | ((xx > int(640 * S)) & (xx < int(715 * S))))
    for m in (t1, t2):
        mm = m & ~(np.abs(rgb - bgc).max(-1) < 10)
        a[mm, :3] = PURPLE
    mm = fins & ~(np.abs(rgb - bgc).max(-1) < 10)
    a[mm, :3] = PURPLE
    # erase UNITED titles, registration, flag and the orange cheatline
    for (x0, y0, x1, y1) in [(115, 138, 250, 160), (680, 145, 705, 158), (670, 175, 725, 190),
                             (650, 760, 780, 780), (195, 765, 215, 775), (195, 805, 235, 820)]:
        X0, Y0, X1, Y1 = [int(v * S) for v in (x0, y0, x1, y1)]
        reg = a[Y0:Y1, X0:X1]; m = ~(np.abs(reg[..., :3] - bgc).max(-1) < 10)
        reg[m, :3] = WHITE
    orange = (rgb[..., 0] > 180) & (rgb[..., 1] > 90) & (rgb[..., 1] < 180) & (rgb[..., 2] < 90)
    band = ((yy > int(170 * S)) & (yy < int(195 * S))) | ((yy > int(795 * S)) & (yy < int(812 * S)))
    a[orange & band, :3] = WHITE
    # aft fuselage purple sweep
    diag_purple(a, (int(128 * S), int(218 * S)), True, 760 * S, 690 * S, isbg)
    diag_purple(a, (int(740 * S), int(842 * S)), False, 150 * S, 215 * S, isbg)
    out = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
    paste_scaled(out, key_white(LOGO_L), (110 * S, 132 * S, 250 * S, 180 * S))
    paste_scaled(out, key_white(LOGO_R), (650 * S, 752 * S, 790 * S, 800 * S))
    tl = key_purple(TAIL_LOGO)
    paste_scaled(out, tl, (790 * S, 55 * S, 880 * S, 85 * S))
    paste_scaled(out, tl, (25 * S, 680 * S, 115 * S, 710 * S))
    out.convert('RGB').save('757-200/Models/_FDX.png')
    print('757 FedEx texture written')

paint_767(); paint_757()
