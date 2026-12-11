"""Simplified black COLab logo for the CV PDF header.

"C" and "O" are spots on one hexagonal lattice (alternate rows shifted by half a spacing, like an
electron diffraction pattern). Each spot's area is proportional to a blurred C or O glyph drawn
with the same stroke width as "L", so seen from a distance (blurred) the letters read like "Lab".
The O keeps a central spot. "Lab" is copied from the site logo.

Usage: python make_colab_logo_simple.py K OUT.png   (K = 3 gives 7 rows of dots per letter, used in the CV; K = 4 gives 9)
Needs light.png in the working directory: the site's header logo
(https://pub.curvenote.com/static/site/ophusgroup/8d1eebbe3d0a30d9e674a94e538df626/colab_website_light.png).
"""
import sys, numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage

K = int(sys.argv[1]); OUT = sys.argv[2]
S = 4                                    # supersample for drawing
src = Image.open('light.png').convert('L')
H = src.size[1]
cy, top, bot = 240, 58, 422              # "Lab" spans y = 58..422 in the source
half = (bot - top) / 2                   # letter radius: C and O as tall as "Lab"
STROKE = 64                              # stroke width of "L" in the source
# Rows are spaced so the middle of the stroke lands exactly on a row at the top and bottom of
# each letter (K rows from centre to stroke): the stroke reads as one line of large dots.
hy = (half - STROKE / 2) / K
hx = 2 * hy / np.sqrt(3)
GROW = 0.2 * hy                          # glyphs pushed outward so spots outside and inside the ring balance
BLUR = 0.22 * hx                         # blur of the glyphs before sampling
OPEN = 48                                # C opening, degrees either side of the right
CENTRE = 0.8                             # relative strength of the O's centre spot
r_cap, r_drop = 0.47 * hx, 0.075 * hx    # largest spot; smaller spots are left out
n_c = int(round(2 * half / hx))     # C centre sits n_c spacings left of the O centre
c2 = (23 + half + hx + n_c * hx, cy)
c1 = (c2[0] - n_c * hx, cy)
GAP_OL = 95
dx = int(round(c2[0] + half + GAP_OL - 730))
W = 1500 + dx

# glyph intensity map (1 = ink), on a pixel grid
yy, xx = np.mgrid[0:H, 0:W].astype(float)
def annulus(c): d = np.hypot(xx - c[0], yy - c[1]); return (d <= half + GROW) & (d >= half + GROW - STROKE)
th1 = np.degrees(np.abs(np.arctan2(yy - cy, xx - c1[0])))
C = annulus(c1) & (th1 > OPEN)
O = annulus(c2)
glyph = ndimage.gaussian_filter(np.maximum(C, O).astype(float), BLUR)
centre = CENTRE * np.exp(-((xx - c2[0]) ** 2 + (yy - cy) ** 2) / (2 * (0.40 * hx) ** 2))
inten = np.maximum(glyph, centre)

img = Image.new('L', (W * S, H * S), 0); d = ImageDraw.Draw(img)
circles = []
for j in range(-20, 21):
    y = cy + j * hy
    for i in range(-60, 60):
        x = c2[0] + (i + 0.5 * (j % 2)) * hx
        if not (0 <= x < W and 0 <= y < H):
            continue
        I = ndimage.map_coordinates(inten, [[y], [x]], order=1)[0]
        rad = min(np.sqrt(I * hx * hy / np.pi), r_cap)   # spot area ~ local ink coverage
        if rad < r_drop:
            continue
        d.ellipse([(x - rad) * S, (y - rad) * S, (x + rad) * S, (y + rad) * S], fill=255)
        circles.append((x, y, rad))

img = img.resize((W, H), Image.LANCZOS)
lab_x0 = 720
lab = 255 - np.array(src).astype(float); lab = np.clip(lab * 255 / (255 - 83), 0, 255)[:, lab_x0:]
alpha = np.array(img).astype(float)
alpha[:, lab_x0 + dx:lab_x0 + dx + lab.shape[1]] = np.maximum(alpha[:, lab_x0 + dx:lab_x0 + dx + lab.shape[1]], lab)
out = Image.new('RGBA', (W, H), (0, 0, 0, 0)); out.putalpha(Image.fromarray(alpha.astype(np.uint8)))
bb = out.getchannel('A').getbbox(); out = out.crop(bb); out.save(OUT)
lab_bb = out.getchannel('A').crop((lab_x0 + dx - bb[0], 0, out.width, out.height)).getbbox()
print(out.size, 'Lab rows', lab_bb[1], lab_bb[3])


# ---- vector version -------------------------------------------------------------------------
# With a third argument (the Illustrator logo PDF, e.g. ~/repos/site/logos/colab_logo_11_website.pdf),
# also write OUT with .svg: the spots as circles plus the "Lab" outlines copied from that PDF.
if len(sys.argv) > 3:
    import re, subprocess, tempfile, os
    tmp = os.path.join(tempfile.mkdtemp(), 'src.svg')
    subprocess.run(['pdftocairo', '-svg', os.path.expanduser(sys.argv[3]), tmp], check=True)
    src_svg = open(tmp).read()
    PT = 1500 / 360                       # the 1500 px source PNG is the 360 pt PDF page
    lab_el = []
    for m in re.finditer(r'<path[^>]*>', src_svg):
        el = m.group(0)
        dm = re.search(r' d="([^"]+)"', el)
        if not dm or 'clip-rule' in el or 'fill="rgb(100%' in el:
            continue
        nums = list(map(float, re.findall(r'-?\d+\.?\d*(?:e-?\d+)?', dm.group(1))))
        tm = re.search(r'transform="matrix\(([^)]*)\)"', el)
        a, b, c, dd, e, f = map(float, re.split(r'[ ,]+', tm.group(1).strip())) if tm else (1, 0, 0, 1, 0, 0)
        xs = [a * x + c * y + e for x, y in zip(nums[0::2], nums[1::2])]
        if xs and min(xs) > 170:          # right of the spots: the "Lab" glyphs
            lab_el.append(re.sub(r'rgb\([^)]*\)', '{COLOR}', el))
    lab_x = (175.0 * PT + dx, 355.5 * PT + dx); lab_y = (14.0 * PT, 100.5 * PT)
    x0 = min(min(x - r for x, y, r in circles), lab_x[0]); x1 = max(max(x + r for x, y, r in circles), lab_x[1])
    y0 = min(min(y - r for x, y, r in circles), lab_y[0]); y1 = max(max(y + r for x, y, r in circles), lab_y[1])
    def svg(color):
        body = "\n".join('<circle cx="%.2f" cy="%.2f" r="%.2f"/>' % (x, y, r) for x, y, r in circles)
        return ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="%.2f %.2f %.2f %.2f" width="%.2fpt" height="%.2fpt" '
                'fill="%s">\n%s\n<g transform="translate(%.3f 0) scale(%.6f)">\n%s\n</g>\n</svg>\n'
                % (x0, y0, x1 - x0, y1 - y0, (x1 - x0) / PT, (y1 - y0) / PT, color, body, dx, PT, "\n".join(lab_el).replace("{COLOR}", color)))
    base = os.path.splitext(OUT)[0]
    for name, color in (('', '#000000'), ('_light', '#53565a'), ('_dark', '#ffffff')):
        open(base + name + '.svg', 'w').write(svg(color))
    print('svg', len(circles), 'spots,', len(lab_el), 'Lab paths; Lab rows %.1f-%.1f of %.1f' % (lab_y[0] - y0, lab_y[1] - y0, y1 - y0))
