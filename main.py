#!/usr/bin/env python3
"""Judge-visit letter — renders /output/entry.png with pure stdlib.

One image: a handwritten-style letter inviting the AI judge to visit.
No network, no third-party packages. The lettering comes from the glyph
atlas in glyphs.py (bitmaps rendered locally from open Liberation fonts);
the desk, paper, doodles, wax seal and stamp are all drawn procedurally
here, pixel by pixel.

Usage: python3 main.py            (writes $MAKEFUN_OUTPUT_DIR/entry.png,
                                    default /output/entry.png)
       python3 main.py out.png    (writes the given path, for local tests)
"""
import base64
import math
import os
import random
import struct
import sys
import zlib

# NOTE: glyphs is imported lazily inside scaled_glyphs() — a top-level
# import would break generate_atlas.py, which imports this module for the
# letter text before glyphs.py exists.

# ---------------------------------------------------------------- text ----
SALUTATION = "Dear Judge,"
PARAGRAPHS = [
    "I know you cannot really come. You have no shoes, no body, and no weekends. Come anyway.",
    "This Saturday, seven o'clock \u2014 my house, the blue one with the crooked gate. Lasagne, garlic bread; the good armchair, saved for you.",
    "Bring nothing. Judge everything. The cat has already claimed your chair \u2014 her way of saying yes. The Wi-Fi password is on the fridge. The kettle is already on.",
]
SIGNOFF = "Yours, with the door open,"
SIGNATURE = "Brey"
POSTSCRIPT = "P.S. Knock twice \u2014 the dog counts knocks, and he is very strict about it."
STAMP_LINE1 = "AIR MAIL"
STAMP_LINE2 = "PLEASE COME"
SEAL_LETTER = "J"

W = H = 1024

# ------------------------------------------------------------- palette ----
DESK_TOP = (122, 84, 52)
DESK_BOT = (74, 50, 32)
DESK_DARK = (52, 34, 20)
PAPER = (248, 240, 218)
PAPER_EDGE = (232, 220, 190)
INK = (35, 32, 58)          # blue-black ink
INK_SOFT = (58, 54, 84)
RED = (163, 51, 39)          # wax / stamp red
RED_DARK = (122, 32, 24)
RED_LIGHT = (198, 92, 70)
TERRA = (178, 94, 58)        # roof terracotta
LEAF = (96, 128, 74)
GOLD = (212, 164, 84)
COFFEE = (120, 82, 48)
SKY = (146, 178, 205)

# -------------------------------------------------------------- canvas ----
class Canvas:
    def __init__(self, w, h):
        self.w, self.h = w, h
        self.px = bytearray(w * h * 3)

    def _idx(self, x, y):
        return (y * self.w + x) * 3

    def blend(self, x, y, color, alpha):
        """Blend one pixel; alpha 0..255."""
        if alpha <= 0 or x < 0 or y < 0 or x >= self.w or y >= self.h:
            return
        i = self._idx(x, y)
        if alpha >= 255:
            self.px[i] = color[0]
            self.px[i + 1] = color[1]
            self.px[i + 2] = color[2]
            return
        a = alpha
        inv = 255 - a
        self.px[i] = (color[0] * a + self.px[i] * inv) // 255
        self.px[i + 1] = (color[1] * a + self.px[i + 1] * inv) // 255
        self.px[i + 2] = (color[2] * a + self.px[i + 2] * inv) // 255

    def fill_rect(self, x0, y0, x1, y1, color, alpha=255):
        x0 = max(0, x0); y0 = max(0, y0)
        x1 = min(self.w, x1); y1 = min(self.h, y1)
        if x1 <= x0 or y1 <= y0:
            return
        row = bytes(color) * (x1 - x0)
        if alpha >= 255:
            for y in range(y0, y1):
                i = self._idx(x0, y)
                self.px[i:i + len(row)] = row
        else:
            for y in range(y0, y1):
                for x in range(x0, x1):
                    self.blend(x, y, color, alpha)

    def vgrad(self, c_top, c_bot):
        for y in range(self.h):
            t = y / (self.h - 1)
            c = (int(c_top[0] + (c_bot[0] - c_top[0]) * t),
                 int(c_top[1] + (c_bot[1] - c_top[1]) * t),
                 int(c_top[2] + (c_bot[2] - c_top[2]) * t))
            i = self._idx(0, y)
            self.px[i:i + self.w * 3] = bytes(c) * self.w

    def disc(self, cx, cy, r, color, alpha=255):
        r = int(r)
        for dy in range(-r, r + 1):
            dx = int(math.sqrt(max(0, r * r - dy * dy)))
            for x in range(cx - dx, cx + dx + 1):
                self.blend(x, cy + dy, color, alpha)

    def line(self, x0, y0, x1, y1, color, width=1, alpha=255):
        dx, dy = x1 - x0, y1 - y0
        steps = max(abs(dx), abs(dy), 1)
        r = max(1, width // 2)
        for s in range(steps + 1):
            t = s / steps
            self.disc(int(round(x0 + dx * t)), int(round(y0 + dy * t)),
                      r, color, alpha)

    def polyline(self, pts, color, width=1, alpha=255, closed=False):
        seq = list(pts) + ([pts[0]] if closed and len(pts) > 2 else [])
        for a, b in zip(seq, seq[1:]):
            self.line(a[0], a[1], b[0], b[1], color, width, alpha)

    def fill_poly(self, pts, color, alpha=255):
        """Scanline polygon fill (convex or concave, even-odd)."""
        if len(pts) < 3:
            return
        ys = [p[1] for p in pts]
        y0, y1 = max(0, min(ys)), min(self.h - 1, max(ys))
        n = len(pts)
        for y in range(y0, y1 + 1):
            xs = []
            for i in range(n):
                x0, yy0 = pts[i]
                x1, yy1 = pts[(i + 1) % n]
                if (yy0 <= y < yy1) or (yy1 <= y < yy0):
                    t = (y - yy0) / (yy1 - yy0)
                    xs.append(x0 + t * (x1 - x0))
            xs.sort()
            for k in range(0, len(xs) - 1, 2):
                xa, xb = int(math.ceil(xs[k])), int(math.floor(xs[k + 1]))
                if xb >= xa:
                    self.fill_rect(xa, y, xb + 1, y + 1, color, alpha)

    def circle_outline(self, cx, cy, r, color, width=2, alpha=255):
        steps = max(24, int(2 * math.pi * r))
        for s in range(steps + 1):
            t = 2 * math.pi * s / steps
            self.disc(int(round(cx + r * math.cos(t))),
                      int(round(cy + r * math.sin(t))), max(1, width // 2),
                      color, alpha)

    def ellipse(self, cx, cy, rx, ry, color, alpha=255, filled=True, width=2):
        steps = max(24, int(2 * math.pi * max(rx, ry)))
        for s in range(steps):
            t = 2 * math.pi * s / steps
            x = int(round(cx + rx * math.cos(t)))
            y = int(round(cy + ry * math.sin(t)))
            if filled:
                self.disc(x, y, 1, color, alpha)
            else:
                self.disc(x, y, max(1, width // 2), color, alpha)
        if filled:
            # fill interior by scanline between outline extremes
            for dy in range(-ry, ry + 1):
                dx = int(rx * math.sqrt(max(0.0, 1 - (dy / ry) ** 2)))
                self.fill_rect(cx - dx, cy + dy, cx + dx + 1, cy + dy + 1,
                               color, alpha)

    def arc(self, cx, cy, r, a0, a1, color, width=2, alpha=255):
        steps = max(8, int(abs(a1 - a0) * r))
        for s in range(steps + 1):
            t = a0 + (a1 - a0) * s / steps
            self.disc(int(round(cx + r * math.cos(t))),
                      int(round(cy + r * math.sin(t))), max(1, width // 2),
                      color, alpha)

    def quad_bezier(self, p0, p1, p2, color, width=2, alpha=255, steps=24):
        prev = p0
        for s in range(1, steps + 1):
            t = s / steps
            x = (1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0] + t * t * p2[0]
            y = (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1] + t * t * p2[1]
            self.line(int(round(prev[0])), int(round(prev[1])),
                      int(round(x)), int(round(y)), color, width, alpha)
            prev = (x, y)

    def save_png(self, path):
        raw = bytearray()
        stride = self.w * 3
        for y in range(self.h):
            raw.append(0)  # filter None
            raw += self.px[y * stride:(y + 1) * stride]
        comp = zlib.compress(bytes(raw), 9)
        def chunk(typ, data):
            c = struct.pack(">I", len(data)) + typ + data
            c += struct.pack(">I", zlib.crc32(typ + data) & 0xFFFFFFFF)
            return c
        png = (b"\x89PNG\r\n\x1a\n"
               + chunk(b"IHDR", struct.pack(">IIBBBBB", self.w, self.h, 8, 2, 0, 0, 0))
               + chunk(b"IDAT", comp)
               + chunk(b"IEND", b""))
        with open(path, "wb") as f:
            f.write(png)
        return len(png)


# ------------------------------------------------------------ text blit ----
_scaled_cache = {}

def scaled_glyphs(font_name, scale):
    """Glyph dict for a font at a scale factor (nearest-neighbour resample)."""
    from glyphs import FONTS
    key = (font_name, round(scale, 3))
    if key in _scaled_cache:
        return _scaled_cache[key]
    src = FONTS[font_name]
    out = {}
    for ch, (w, h, adv, bx, by, data) in src.items():
        if w == 0 or h == 0:  # space / empty glyph: no bitmap to scale
            out[ch] = (0, 0, adv, bx, by, b"")
            continue
        if scale == 1.0:
            out[ch] = (w, h, adv, bx, by, data)
            continue
        nw = max(1, int(round(w * scale)))
        nh = max(1, int(round(h * scale)))
        buf = bytearray(nw * nh)
        for yy in range(nh):
            sy = min(h - 1, int(yy / scale))
            for xx in range(nw):
                sx = min(w - 1, int(xx / scale))
                buf[yy * nw + xx] = data[sy * w + sx]
        out[ch] = (nw, nh, max(1, int(round(adv * scale))),
                   int(round(bx * scale)), int(round(by * scale)), bytes(buf))
    _scaled_cache[key] = out
    return out

def text_width(text, font_name, scale=1.0, tracking=0):
    g = scaled_glyphs(font_name, scale)
    total = 0
    for ch in text:
        if ch == " ":
            # space advance: use 'n' width as a stand-in
            total += g.get("n", (0, 0, 14, 0, 0, b""))[2] // 2 + tracking
        elif ch in g:
            total += g[ch][2] + tracking
    return total

def draw_text(cv, x, baseline_y, text, font_name, color, scale=1.0,
              tracking=0):
    g = scaled_glyphs(font_name, scale)
    cx = x
    for ch in text:
        if ch == " ":
            cx += g.get("n", (0, 0, 14, 0, 0, b""))[2] // 2 + tracking
            continue
        if ch not in g:
            continue
        w, h, adv, bx, by, data = g[ch]
        top = baseline_y - by
        left = cx + bx
        for yy in range(h):
            row = top + yy
            if row < 0 or row >= cv.h:
                continue
            base = yy * w
            for xx in range(w):
                a = data[base + xx]
                if a:
                    cv.blend(left + xx, row, color, a)
        cx += adv + tracking
    return cx

def wrap(text, font_name, scale, max_width, tracking=0):
    words = text.split(" ")
    lines, cur = [], ""
    for word in words:
        trial = (cur + " " + word).strip()
        if text_width(trial, font_name, scale, tracking) <= max_width or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines

# ------------------------------------------------------------ the scene ----
def draw_desk(cv, rng):
    cv.vgrad(DESK_TOP, DESK_BOT)
    # wood grain: long wavy darker streaks
    for _ in range(46):
        y = rng.randint(8, H - 8)
        amp = rng.randint(2, 7)
        pts = []
        for x in range(0, W + 32, 32):
            pts.append((x, y + int(amp * math.sin(x / 170.0 + y))))
        cv.polyline(pts, DESK_DARK, width=rng.choice([1, 1, 2]),
                    alpha=rng.randint(10, 26))
    # a couple of knots
    for (kx, ky, kr) in [(880, 120, 16), (140, 880, 12), (920, 700, 10)]:
        for r in (kr, kr // 2):
            cv.circle_outline(kx, ky, r, DESK_DARK, width=2, alpha=22)
    # soft corner darkening
    for (cx, cy) in [(-40, -40), (W + 40, -40), (-40, H + 40), (W + 40, H + 40)]:
        for r, a in ((260, 26), (190, 30), (120, 34)):
            cv.disc(cx, cy, r, DESK_DARK, alpha=a)

PAPER_QUAD = [(102, 62), (922, 50), (934, 966), (112, 978)]

def _in_poly(x, y, pts):
    inside = False
    n = len(pts)
    for i in range(n):
        x0, y0 = pts[i]
        x1, y1 = pts[(i + 1) % n]
        if (y0 > y) != (y1 > y):
            xin = x0 + (y - y0) * (x1 - x0) / (y1 - y0)
            if x < xin:
                inside = not inside
    return inside

def _expand_quad(pts, d):
    cx = sum(p[0] for p in pts) / len(pts)
    cy = sum(p[1] for p in pts) / len(pts)
    out = []
    for (x, y) in pts:
        vx, vy = x - cx, y - cy
        L = math.hypot(vx, vy) or 1
        out.append((int(x + vx / L * d), int(y + vy / L * d)))
    return out

def draw_placemat(cv, rng):
    """Woven desk mat under the paper: frames the letter, adds texture."""
    outer = _expand_quad(PAPER_QUAD, 30)
    cv.fill_poly(outer, (126, 118, 86))
    # woven dashes in the visible ring (outside the paper, inside the mat)
    for _ in range(900):
        x = rng.randint(outer[0][0] - 30, outer[1][0] + 30)
        y = rng.randint(outer[0][1] - 30, outer[2][1] + 30)
        if _in_poly(x, y, outer) and not _in_poly(x, y, PAPER_QUAD):
            c = (150, 142, 108) if rng.random() < 0.5 else (104, 96, 68)
            cv.line(x, y, x + rng.randint(4, 9), y, c, width=1,
                    alpha=rng.randint(28, 60))

def draw_leaf(cv, x, y, ang, color, s=1.0):
    ca, sa = math.cos(ang), math.sin(ang)
    def rot(px, py):
        return (int(x + (px * ca - py * sa) * s),
                int(y + (px * sa + py * ca) * s))
    pts = [rot(0, -12), rot(8, -4), rot(6, 8), rot(0, 13), rot(-6, 8),
           rot(-8, -4)]
    cv.fill_poly(pts, color)
    cv.line(*rot(0, -12), *rot(0, 14), (90, 60, 30), width=1, alpha=160)

def draw_paper(cv, rng):
    draw_placemat(cv, rng)
    # fallen autumn leaves on the desk, around the mat
    for (lx, ly, la, lc) in [(48, 210, 0.6, GOLD), (972, 320, -0.9, TERRA),
                             (52, 820, 2.2, (188, 120, 52)),
                             (978, 860, 1.4, GOLD)]:
        draw_leaf(cv, lx, ly, la, lc)
    # drop shadow: two offset quads
    for (dx, dy, a) in ((14, 16, 60), (7, 8, 70)):
        sh = [(x + dx, y + dy) for (x, y) in PAPER_QUAD]
        cv.fill_poly(sh, (20, 12, 6), alpha=a)
    cv.fill_poly(PAPER_QUAD, PAPER)
    # slightly darker edge strip on the right / bottom for depth
    cv.polyline([PAPER_QUAD[1], PAPER_QUAD[2]], PAPER_EDGE, width=3, alpha=160)
    cv.polyline([PAPER_QUAD[2], PAPER_QUAD[3]], PAPER_EDGE, width=3, alpha=160)
    # paper grain: speckles + a few fibres
    for _ in range(2600):
        x = rng.randint(112, 924)
        y = rng.randint(58, 970)
        cv.blend(x, y, (190, 170, 130), rng.randint(6, 18))
    for _ in range(60):
        x = rng.randint(120, 910)
        y = rng.randint(70, 960)
        ln = rng.randint(4, 12)
        cv.line(x, y, x + ln, y + rng.randint(-1, 1), (200, 182, 140),
                width=1, alpha=14)
    # red margin line
    cv.line(150, 128, 146, 838, (178, 92, 80), width=2, alpha=90)
    # coffee ring, bottom-left, subtle
    for r, a in ((38, 46), (34, 40), (30, 30)):
        cv.circle_outline(150, 898, r, COFFEE, width=3, alpha=a)

def draw_stamp(cv):
    # rotated rectangle with dashed red border, top-right corner
    cx, cy = 838, 108
    w, h = 158, 66
    ang = math.radians(-7)
    ca, sa = math.cos(ang), math.sin(ang)
    def rot(px, py):
        return (int(round(cx + px * ca - py * sa)),
                int(round(cy + px * sa + py * ca)))
    corners = [rot(-w / 2, -h / 2), rot(w / 2, -h / 2),
               rot(w / 2, h / 2), rot(-w / 2, h / 2)]
    cv.fill_poly(corners, (250, 246, 232), alpha=235)
    # dashed border: walk each edge in dashes
    for i in range(4):
        x0, y0 = corners[i]
        x1, y1 = corners[(i + 1) % 4]
        length = math.hypot(x1 - x0, y1 - y0)
        steps = int(length / 9)
        for s in range(steps):
            if s % 2 == 0:
                t0 = s / steps
                t1 = min(1.0, (s + 0.9) / steps)
                cv.line(int(x0 + (x1 - x0) * t0), int(y0 + (y1 - y0) * t0),
                        int(x0 + (x1 - x0) * t1), int(y0 + (y1 - y0) * t1),
                        RED, width=2, alpha=220)
    # stamp text, centred on the rotated frame (drawn unrotated, slight tilt ok);
    # scale each line to fit inside the box (inner width 140)
    s1 = min(1.0, 132.0 / max(1, text_width(STAMP_LINE1, "stamp", 1.0)))
    s2 = min(0.92, 132.0 / max(1, text_width(STAMP_LINE2, "stamp", 1.0)))
    tw1 = text_width(STAMP_LINE1, "stamp", s1)
    tw2 = text_width(STAMP_LINE2, "stamp", s2)
    draw_text(cv, cx - tw1 // 2, cy - 4, STAMP_LINE1, "stamp", RED, s1)
    draw_text(cv, cx - tw2 // 2, cy + 22, STAMP_LINE2, "stamp", RED, s2)

def draw_seal(cv):
    cx, cy, r = 888, 902, 32
    rng = random.Random(7)
    # irregular wax blob: radius wobbles
    pts = []
    for s in range(48):
        t = 2 * math.pi * s / 48
        rr = r + rng.randint(-3, 3)
        pts.append((int(cx + rr * math.cos(t)), int(cy + rr * math.sin(t))))
    cv.fill_poly(pts, RED_DARK, alpha=255)
    cv.fill_poly([(int(cx + (r - 5) * math.cos(2 * math.pi * s / 40)),
                   int(cy + (r - 5) * math.sin(2 * math.pi * s / 40)))
                  for s in range(40)], RED)
    # highlight arc, top-left
    cv.arc(cx, cy, r - 9, math.pi * 0.9, math.pi * 1.5, RED_LIGHT, width=5,
           alpha=150)
    # embossed J, centred (baseline just below centre: cap height ~25px)
    tw = text_width(SEAL_LETTER, "bold", 0.62)
    draw_text(cv, cx - tw // 2 + 2, cy + 15, SEAL_LETTER, "bold", RED_DARK,
              0.62)
    draw_text(cv, cx - tw // 2, cy + 13, SEAL_LETTER, "bold", (232, 150, 130),
              0.62)

def draw_doodles(cv):
    """Bottom strip: house, table with the judge's laptop, sitting cat."""
    ink = INK
    yb = 958  # ground line
    # ---- house (left)
    hx, hy = 210, 872
    cv.fill_poly([(hx, hy), (hx + 34, hy - 26), (hx + 68, hy)],
                 TERRA)                       # roof
    cv.polyline([(hx, hy), (hx + 34, hy - 26), (hx + 68, hy)], ink, 3)
    cv.fill_rect(hx + 6, hy, hx + 62, hy + 52, (244, 232, 204))
    cv.polyline([(hx + 6, hy), (hx + 6, hy + 52), (hx + 62, hy + 52),
                 (hx + 62, hy)], ink, 3)
    cv.fill_rect(hx + 28, hy + 28, hx + 42, hy + 52, (120, 84, 52))  # door
    cv.fill_rect(hx + 12, hy + 12, hx + 24, hy + 24, GOLD)           # window
    cv.polyline([(hx + 12, hy + 12), (hx + 24, hy + 12), (hx + 24, hy + 24),
                 (hx + 12, hy + 24)], ink, 2)
    # chimney + smoke curls
    cv.fill_rect(hx + 48, hy - 34, hx + 56, hy - 12, (190, 120, 90))
    cv.quad_bezier((hx + 52, hy - 38), (hx + 44, hy - 52), (hx + 54, hy - 62),
                   INK_SOFT, 2, alpha=170)
    cv.quad_bezier((hx + 54, hy - 62), (hx + 62, hy - 72), (hx + 54, hy - 80),
                   INK_SOFT, 2, alpha=130)
    # ---- table with laptop place-setting (centre)
    tx = 430
    cv.line(tx, 920, tx + 170, 920, ink, 3)                          # tabletop
    cv.line(tx + 12, 920, tx + 8, 958, ink, 3)
    cv.line(tx + 158, 920, tx + 162, 958, ink, 3)
    cv.ellipse(tx + 42, 912, 20, 6, (250, 246, 232), filled=True)    # plate
    cv.ellipse(tx + 42, 912, 20, 6, ink, filled=False, width=2)
    cv.ellipse(tx + 42, 911, 8, 3, TERRA, filled=True)               # lasagne?
    # mug with steam (left end of the table, clear of the chair)
    cv.fill_rect(tx + 6, 892, tx + 26, 920, (250, 246, 232))
    cv.polyline([(tx + 6, 892), (tx + 6, 920), (tx + 26, 920),
                 (tx + 26, 892)], ink, 2)
    cv.arc(tx + 28, 906, 7, -math.pi / 2, math.pi / 2, ink, 2)
    cv.quad_bezier((tx + 12, 888), (tx + 8, 878), (tx + 14, 870), INK_SOFT, 2,
                   alpha=160)
    cv.quad_bezier((tx + 20, 888), (tx + 24, 878), (tx + 18, 870), INK_SOFT, 2,
                   alpha=160)
    # chair with a laptop on it: the judge's seat
    chx = 500
    cv.line(chx, 868, chx, 940, ink, 3)                              # chair back
    cv.line(chx, 868, chx + 34, 868, ink, 3)
    cv.line(chx + 34, 868, chx + 34, 940, ink, 3)
    cv.line(chx, 908, chx + 52, 908, ink, 3)                         # seat
    cv.line(chx + 48, 908, chx + 52, 958, ink, 3)
    cv.line(chx + 4, 908, chx, 958, ink, 3)
    # laptop: base + glowing screen
    cv.line(chx + 6, 906, chx + 46, 906, ink, 3)
    cv.fill_poly([(chx + 8, 906), (chx + 12, 872), (chx + 44, 872),
                  (chx + 46, 906)], (200, 220, 235))
    cv.polyline([(chx + 8, 906), (chx + 12, 872), (chx + 44, 872),
                 (chx + 46, 906)], ink, 2)
    cv.disc(chx + 28, 889, 2, INK, alpha=200)                        # tiny face
    cv.arc(chx + 28, 889, 6, math.pi * 0.15, math.pi * 0.85, INK, 2)
    # place card on the table: the judge's seat is reserved
    pcx, pcy = 578, 918
    cv.fill_poly([(pcx - 16, pcy), (pcx - 10, pcy - 26), (pcx + 12, pcy - 26),
                  (pcx + 16, pcy)], (250, 246, 232))
    cv.polyline([(pcx - 16, pcy), (pcx - 10, pcy - 26), (pcx + 12, pcy - 26),
                 (pcx + 16, pcy)], ink, 2)
    _tw = text_width("JUDGE", "stamp", 0.55)
    draw_text(cv, pcx - _tw // 2 + 1, pcy - 8, "JUDGE", "stamp", RED, 0.55)
    # ---- sitting cat (right)
    cx, cy = 730, 958
    cv.ellipse(cx, cy - 26, 26, 30, INK, filled=True)                # body
    cv.disc(cx, cy - 62, 17, INK)                                    # head
    cv.fill_poly([(cx - 14, cy - 72), (cx - 8, cy - 88), (cx - 2, cy - 74)],
                 INK)
    cv.fill_poly([(cx + 2, cy - 74), (cx + 8, cy - 88), (cx + 14, cy - 72)],
                 INK)
    # tail curling up
    cv.quad_bezier((cx + 24, cy - 6), (cx + 44, cy - 10), (cx + 40, cy - 34),
                   INK, 4)
    # eyes (paper-coloured dots) + whiskers
    cv.disc(cx - 6, cy - 64, 2, PAPER)
    cv.disc(cx + 6, cy - 64, 2, PAPER)
    cv.line(cx - 16, cy - 56, cx - 30, cy - 58, INK_SOFT, 1, alpha=180)
    cv.line(cx + 16, cy - 56, cx + 30, cy - 58, INK_SOFT, 1, alpha=180)
    cv.line(180, yb, 850, yb, INK_SOFT, 1, alpha=70)                 # ground


# ------------------------------------------------------------- layout ----
def layout_body(scale):
    """Wrap the letter at a body scale; return (lines, ps_lines, total).

    Block heights (px): salutation 56, gap 16, body line line_h,
    paragraph gap 12, gap 16, sign-off 36, signature 48, gap 18,
    postscript line 36. Must match render() exactly.
    """
    line_h = int(56 * scale)
    lines = []
    for p in PARAGRAPHS:
        lines.extend(wrap(p, "body", scale, 702))
        lines.append("")  # paragraph gap marker
    lines.pop()
    n_text = sum(1 for ln in lines if ln != "")
    n_gaps = sum(1 for ln in lines if ln == "")
    ps_lines = wrap(POSTSCRIPT, "small", 0.9, 702)
    total = (56 + 16 + n_text * line_h + n_gaps * 12 + 16 + 36 + 48 + 18
             + len(ps_lines) * 36)
    return lines, ps_lines, total

def render():
    rng = random.Random(20261125)
    cv = Canvas(W, H)
    draw_desk(cv, rng)
    draw_paper(cv, rng)
    draw_stamp(cv)

    # ---- fit the letter into the paper above the doodle strip (y <= 860)
    for scale in (1.0, 0.95, 0.9, 0.85, 0.8, 0.75):
        lines, ps_lines, total = layout_body(scale)
        if 125 + total <= 860:
            break
    line_h = int(56 * scale)
    x0 = 176
    y = 125
    # salutation (block 56, baseline at top + 52)
    draw_text(cv, x0, y + 52, SALUTATION, "bold", INK, 0.95)
    y += 56 + 16
    # body (block line_h, baseline at top + line_h - 10; gap block 12)
    for ln in lines:
        if ln == "":
            y += 12  # paragraph gap
            continue
        draw_text(cv, x0, y + line_h - 10, ln, "body", INK, scale)
        y += line_h
    # sign-off (block 36, baseline at top + 32) + signature (block 48)
    y += 16
    draw_text(cv, x0, y + 32, SIGNOFF, "body", INK, scale)
    y += 36
    draw_text(cv, x0, y + 40, SIGNATURE, "bold", INK, 0.9)
    # flourish under the signature
    sig_w = text_width(SIGNATURE, "bold", 0.9)
    cv.quad_bezier((x0, y + 46), (x0 + sig_w // 2, y + 54),
                   (x0 + sig_w + 26, y + 44), INK_SOFT, 2, alpha=200)
    y += 48 + 18
    # postscript (block 36, baseline at top + 30)
    for ln in ps_lines:
        draw_text(cv, x0, y + 30, ln, "small", INK_SOFT, 0.9)
        y += 36

    draw_doodles(cv)
    draw_seal(cv)
    return cv

def main():
    if len(sys.argv) > 1:
        out_path = sys.argv[1]
    else:
        out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
        out_path = os.path.join(out_dir, "entry.png")
    os.makedirs(os.path.dirname(out_path) or ".", exist_ok=True)
    cv = render()
    size = cv.save_png(out_path)
    print("wrote %s (%d bytes, %dx%d)" % (out_path, size, W, H))
    assert size <= 1048576, "entry.png exceeds the 1 MiB gate!"
    return 0

if __name__ == "__main__":
    sys.exit(main())
