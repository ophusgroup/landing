"""Simplified black COLab logo for the CV PDF header.

Like the site logo, "C" and "O" are spots on one hexagonal lattice (alternate rows shifted by half
a spacing, as in an electron diffraction pattern). Spot size follows the letter: large on the ring,
small away from it, a bright centre spot in the O, and the C fading out on its right side. The
lattice is coarser than the original so it stays legible at CV size. "Lab" is kept from the site logo.

Usage: python make_colab_logo_simple.py SPACING OUT.png   (SPACING = lattice spacing in px, e.g. 66)
Needs light.png in the working directory: the site's header logo
(https://pub.curvenote.com/static/site/ophusgroup/8d1eebbe3d0a30d9e674a94e538df626/colab_website_light.png).
"""
import sys, numpy as np
from PIL import Image, ImageDraw

hx = float(sys.argv[1]); OUT = sys.argv[2]
hy = hx * np.sqrt(3) / 2
S = 4                                    # supersample
src = Image.open('light.png').convert('L')
H = src.size[1]
cy, top, bot = 240, 58, 422              # "Lab" spans y = 58..422 in the source
half = (bot - top) / 2
R_FRAC = 1.0                             # big spots' outer edge reaches the top and bottom of "Lab"
sig_r = 0.17 * half                      # ring width
sig_c = 0.13 * half                      # centre spot of the O
r_max, r_min = 0.44 * hx, 0.10 * hx      # spot radii
r_small = 0.17 * hx                      # faint spots (may extend past "Lab", like aliasing)
R = R_FRAC * half - r_max                # ring radius
E_BIG, E_ZERO = 0.45, 0.06               # intensity thresholds for big spots and for no spot
n_c = int(round(2 * half / hx)) + 1          # C centre sits n_c lattice spacings left of the O centre
c2 = (23 + half + hx + n_c * hx, cy)
c1 = (c2[0] - n_c * hx, cy)
GAP_OL = 95
dx = int(round(c2[0] + half + GAP_OL - 730))
W = 1500 + dx
img = Image.new('L', (W * S, H * S), 0); d = ImageDraw.Draw(img)

def ring(dist): return np.exp(-(dist - R) ** 2 / (2 * sig_r ** 2))
for j in range(-12, 13):
    y = cy + j * hy
    for i in range(-40, 40):
        x = c2[0] + (i + 0.5 * (j % 2)) * hx
        d1, d2 = np.hypot(x - c1[0], y - cy), np.hypot(x - c2[0], y - cy)
        if min(d1, d2) > half + hx:
            continue
        th = abs(np.arctan2(y - cy, x - c1[0]))          # 0 = right side of the C
        open_c = np.clip((th - np.deg2rad(50)) / np.deg2rad(20), 0, 1)
        e = max(ring(d1) * open_c, ring(d2),
                np.exp(-d2 ** 2 / (2 * sig_c ** 2)))
        # Two spot sizes, so the faint spots inside and outside each ring match;
        # spots whose intensity drops to ~zero are left out.
        if e < E_ZERO:
            continue
        rad = r_max * min(1, 0.55 + 0.45 * e) if e >= E_BIG else r_small
        d.ellipse([(x - rad) * S, (y - rad) * S, (x + rad) * S, (y + rad) * S], fill=255)

img = img.resize((W, H), Image.LANCZOS)
lab_x0 = 720
lab = 255 - np.array(src).astype(float); lab = np.clip(lab * 255 / (255 - 83), 0, 255)[:, lab_x0:]
alpha = np.array(img).astype(float)
alpha[:, lab_x0 + dx:lab_x0 + dx + lab.shape[1]] = np.maximum(alpha[:, lab_x0 + dx:lab_x0 + dx + lab.shape[1]], lab)
out = Image.new('RGBA', (W, H), (0, 0, 0, 0)); out.putalpha(Image.fromarray(alpha.astype(np.uint8)))
bb = out.getchannel('A').getbbox(); out = out.crop(bb); out.save(OUT)
lab_bb = out.getchannel('A').crop((lab_x0 + dx - bb[0], 0, out.width, out.height)).getbbox()
print(out.size, 'Lab rows', lab_bb[1], lab_bb[3])
