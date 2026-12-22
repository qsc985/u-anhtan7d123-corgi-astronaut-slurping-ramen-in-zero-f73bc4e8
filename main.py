#!/usr/bin/env python3
"""Corgi Astronaut Slurping Ramen in Zero Gravity.

Pure Python 3.13 standard library only. Draws one 1024x1024 PNG:
a cheerful corgi in a tiny spacesuit floating by a round window over
Earth, slurping instant ramen with chopsticks while noodles, an egg
and broth droplets escape in zero gravity.

Rendered at 2x on a hand-rolled RGB canvas, box-downsampled for
anti-aliasing, encoded with a hand-rolled PNG writer (zlib/struct).
"""
import math
import os
import random
import struct
import zlib

S = 2                 # supersample factor
W = 1024 * S          # canvas size (2048)
OUT = 1024

# ---------------------------------------------------------------- palette
INK    = (29, 39, 56)      # cartoon outline navy
WALL_T = (24, 52, 84)
WALL_B = (13, 30, 55)
PANEL  = (35, 72, 108)
SPACE  = (7, 14, 34)
STAR   = (255, 246, 214)
METAL  = (168, 182, 196)
METAL_D = (105, 122, 140)
METAL_L = (214, 226, 236)
EARTH  = (38, 118, 214)
EARTH_D = (24, 84, 170)
LAND   = (64, 178, 96)
LAND_D = (42, 140, 78)
SAND   = (232, 205, 140)
CLOUD  = (245, 250, 255)
ATMO   = (140, 210, 255)
ORANGE = (238, 145, 52)
ORANGE_D = (205, 105, 30)
CREAM  = (255, 244, 224)
WHITE  = (255, 255, 255)
SUIT   = (240, 244, 248)
SUIT_SH = (196, 208, 220)
PINK   = (247, 140, 160)
PINK_D = (226, 96, 122)
TONGUE = (248, 128, 148)
MOUTH  = (122, 38, 48)
NOSE   = (38, 32, 40)
NOODLE = (252, 205, 92)
NOODLE_D = (232, 168, 52)
BROTH  = (238, 138, 44)
CUP_RED = (214, 48, 49)
CUP_D  = (168, 32, 38)
CHOP   = (146, 92, 48)
CHOP_D = (110, 66, 32)
YOLK   = (252, 176, 40)
GREEN  = (74, 190, 96)
RED    = (232, 64, 64)
BLUE   = (64, 140, 240)
YELLOW = (252, 206, 64)
GLASS  = (170, 222, 250)


class Canvas:
    def __init__(self):
        self.buf = bytearray(W * W * 3)

    # -- low level -----------------------------------------------------
    def span(self, y, x0, x1, col):
        """Fill horizontal span on canvas row y (canvas pixels)."""
        if y < 0 or y >= W:
            return
        x0 = max(0, x0)
        x1 = min(W - 1, x1)
        if x1 < x0:
            return
        i = (y * W + x0) * 3
        n = x1 - x0 + 1
        self.buf[i:i + n * 3] = bytes(col) * n

    def px(self, x, y, col):
        if 0 <= x < W and 0 <= y < W:
            i = (y * W + x) * 3
            self.buf[i:i + 3] = bytes(col)

    # -- shapes (all coords in 1024-space) -----------------------------
    def rect(self, x0, y0, x1, y1, col):
        for y in range(int(y0 * S), int(y1 * S)):
            self.span(y, int(x0 * S), int(x1 * S) - 1, col)

    def rrect(self, x0, y0, x1, y1, r, col):
        self.rect(x0 + r, y0, x1 - r, y1, col)
        self.rect(x0, y0 + r, x1, y1 - r, col)
        for cx, cy in ((x0 + r, y0 + r), (x1 - r, y0 + r),
                       (x0 + r, y1 - r), (x1 - r, y1 - r)):
            self.ellipse(cx, cy, r, r, col)

    def ellipse(self, cx, cy, rx, ry, col, rot=0.0, clip=None):
        """Filled ellipse, optionally rotated (deg) and clipped to a
        circle (ccx, ccy, cr) in 1024-space."""
        a = math.radians(rot)
        ca, sa = math.cos(a), math.sin(a)
        # conic coefficients for ((x')/rx)^2 + ((y')/ry)^2 <= 1
        A = (ca / rx) ** 2 + (sa / ry) ** 2
        B = 2 * ca * sa * (1 / rx ** 2 - 1 / ry ** 2)
        C = (sa / rx) ** 2 + (ca / ry) ** 2
        ext = math.sqrt((rx * ca) ** 2 + (ry * sa) ** 2)
        exty = math.sqrt((rx * sa) ** 2 + (ry * ca) ** 2)
        y_lo = int((cy - exty) * S)
        y_hi = int((cy + exty) * S)
        for Y in range(y_lo, y_hi + 1):
            dy = Y / S - cy
            # A dx^2 + B dy dx + (C dy^2 - 1) <= 0
            disc = (B * dy) ** 2 - 4 * A * (C * dy * dy - 1)
            if disc < 0:
                continue
            sq = math.sqrt(disc)
            dx0 = (-B * dy - sq) / (2 * A)
            dx1 = (-B * dy + sq) / (2 * A)
            x0, x1 = cx + dx0, cx + dx1
            if clip is not None:
                ccx, ccy, cr = clip
                ddy = Y / S - ccy
                if abs(ddy) >= cr:
                    continue
                half = math.sqrt(cr * cr - ddy * ddy)
                x0 = max(x0, ccx - half)
                x1 = min(x1, ccx + half)
            self.span(Y, int(x0 * S), int(x1 * S), col)

    def circle(self, cx, cy, r, col, clip=None):
        self.ellipse(cx, cy, r, r, col, clip=clip)

    def ring(self, cx, cy, r, thick, col, a0=0.0, a1=360.0):
        steps = max(24, int(abs(a1 - a0) * r / 28))
        for i in range(steps + 1):
            t = math.radians(a0 + (a1 - a0) * i / steps)
            self.circle(cx + r * math.cos(t), cy + r * math.sin(t),
                        thick / 2, col)

    def polygon(self, pts, col, clip=None):
        ys = [p[1] for p in pts]
        y_lo, y_hi = int(min(ys) * S), int(max(ys) * S)
        n = len(pts)
        for Y in range(y_lo, y_hi + 1):
            y = Y / S
            xs = []
            for i in range(n):
                x1, y1 = pts[i]
                x2, y2 = pts[(i + 1) % n]
                if (y1 <= y < y2) or (y2 <= y < y1):
                    xs.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
            xs.sort()
            for j in range(0, len(xs) - 1, 2):
                x0, x1 = xs[j], xs[j + 1]
                if clip is not None:
                    ccx, ccy, cr = clip
                    ddy = y - ccy
                    if abs(ddy) >= cr:
                        continue
                    half = math.sqrt(cr * cr - ddy * ddy)
                    x0 = max(x0, ccx - half)
                    x1 = min(x1, ccx + half)
                self.span(Y, int(x0 * S), int(x1 * S), col)

    def line(self, x0, y0, x1, y1, thick, col):
        dist = math.hypot(x1 - x0, y1 - y0)
        steps = max(2, int(dist * 2))
        for i in range(steps + 1):
            t = i / steps
            self.circle(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t,
                        thick / 2, col)

    def curve(self, p0, p1, p2, thick, col, p3=None):
        """Quadratic (or cubic with p3) bezier, stamped."""
        steps = 90
        for i in range(steps + 1):
            t = i / steps
            u = 1 - t
            if p3 is None:
                x = u * u * p0[0] + 2 * u * t * p1[0] + t * t * p2[0]
                y = u * u * p0[1] + 2 * u * t * p1[1] + t * t * p2[1]
            else:
                x = (u**3 * p0[0] + 3 * u * u * t * p1[0]
                     + 3 * u * t * t * p2[0] + t**3 * p3[0])
                y = (u**3 * p0[1] + 3 * u * u * t * p1[1]
                     + 3 * u * t * t * p2[1] + t**3 * p3[1])
            self.circle(x, y, thick / 2, col)

    def wavy(self, x0, y0, x1, y1, thick, col, amp=10, waves=4, phase=0.0):
        """A noodle strand: sine wave along the segment."""
        dx, dy = x1 - x0, y1 - y0
        dist = math.hypot(dx, dy) or 1
        nx, ny = -dy / dist, dx / dist
        steps = max(10, int(dist * 1.6))
        for i in range(steps + 1):
            t = i / steps
            off = amp * math.sin(phase + t * waves * 2 * math.pi) \
                * math.sin(math.pi * min(1.0, t * 1.15))
            self.circle(x0 + dx * t + nx * off, y0 + dy * t + ny * off,
                        thick / 2, col)


# ------------------------------------------------------------------- font
FONT = {
    'Z': ["11111", "00010", "00100", "01000", "10000", "10000", "11111"],
    'E': ["11111", "10000", "10000", "11110", "10000", "10000", "11111"],
    'R': ["11110", "10001", "10001", "11110", "10100", "10010", "10001"],
    'O': ["01110", "10001", "10001", "10001", "10001", "10001", "01110"],
    '-': ["00000", "00000", "00000", "01110", "00000", "00000", "00000"],
    'G': ["01110", "10001", "10000", "10111", "10001", "10001", "01111"],
    'A': ["01110", "10001", "10001", "11111", "10001", "10001", "10001"],
    'M': ["10001", "11011", "10101", "10101", "10001", "10001", "10001"],
    'N': ["10001", "11001", "10101", "10011", "10001", "10001", "10001"],
    'W': ["10001", "10001", "10001", "10101", "10101", "11011", "10001"],
    'T': ["11111", "00100", "00100", "00100", "00100", "00100", "00100"],
    'H': ["10001", "10001", "10001", "11111", "10001", "10001", "10001"],
    'I': ["01110", "00100", "00100", "00100", "00100", "00100", "01110"],
    '!': ["00100", "00100", "00100", "00100", "00100", "00000", "00100"],
    ' ': ["00000"] * 7,
}


def draw_text(cv, text, cx, cy, px, col):
    """Block-letter text centred at (cx, cy); px = pixel block size."""
    w = len(text) * 6 * px - px
    x = cx - w / 2
    y = cy - 3.5 * px
    for ch in text:
        glyph = FONT[ch]
        for row in range(7):
            for c in range(5):
                if glyph[row][c] == '1':
                    cv.rect(x + c * px, y + row * px,
                            x + (c + 1) * px - px * 0.08,
                            y + (row + 1) * px - px * 0.08, col)
        x += 6 * px


# ------------------------------------------------------------------ scene
def draw(cv):
    rnd = random.Random(20261223)

    # cabin wall: vertical gradient
    for Y in range(W):
        t = Y / W
        col = tuple(int(WALL_T[i] + (WALL_B[i] - WALL_T[i]) * t)
                    for i in range(3))
        cv.span(Y, 0, W - 1, col)
    # wall panels + rivets
    for x in (64, 960):
        cv.rect(x, 0, x + 4, 1024, PANEL)
    cv.rect(0, 880, 1024, 884, PANEL)
    for x in range(40, 1024, 92):
        for y in (36, 852):
            cv.circle(x, y, 5, METAL_D)
            cv.circle(x - 1.5, y - 1.5, 2, METAL_L)
    # little wall lights
    for x, y, c in ((96, 150, RED), (96, 196, GREEN), (928, 760, YELLOW),
                    (928, 806, GREEN)):
        cv.circle(x, y, 11, INK)
        cv.circle(x, y, 8, c)
        cv.circle(x - 3, y - 3, 3, WHITE)

    # ------------------------------------------------------ round window
    wx, wy, wr = 420, 405, 338
    cv.circle(wx, wy, wr + 34, INK)
    cv.circle(wx, wy, wr + 26, METAL_D)
    cv.circle(wx, wy, wr + 14, METAL)
    cv.circle(wx, wy, wr + 4, METAL_L)
    cv.circle(wx, wy, wr, SPACE)
    clip_win = (wx, wy, wr)
    # stars inside the window
    for _ in range(150):
        ang = rnd.uniform(0, 2 * math.pi)
        rad = wr * math.sqrt(rnd.uniform(0, 1)) * 0.97
        x, y = wx + rad * math.cos(ang), wy + rad * math.sin(ang)
        r = rnd.choice((1.6, 2.2, 3.0, 4.2))
        cv.circle(x, y, r, STAR if rnd.random() < 0.8 else ATMO)
        if r > 3.5:
            cv.line(x - 9, y, x + 9, y, 2, STAR)
            cv.line(x, y - 9, x, y + 9, 2, STAR)
    # a distant tiny moon
    cv.circle(196, 196, 26, (222, 228, 238), clip=clip_win)
    cv.circle(186, 188, 6, (188, 198, 214), clip=clip_win)
    cv.circle(206, 208, 4.5, (188, 198, 214), clip=clip_win)

    # Earth, low in the window, clipped by the glass
    ex, ey, er = 385, 585, 252
    cv.circle(ex, ey, er + 10, ATMO, clip=clip_win)
    cv.circle(ex, ey, er, EARTH, clip=clip_win)
    cv.ellipse(ex + 90, ey + 70, er * 0.92, er * 0.92, EARTH_D,
               clip=(ex, ey, er))
    cv.circle(ex, ey, er, EARTH, clip=(ex - 60, ey - 55, er * 0.94))
    clip_e = (ex, ey, er)
    # continents: irregular clusters of overlapping blobs
    continents = [
        [(292, 462, 62, 40, -25), (338, 488, 44, 34, 10),
         (262, 500, 36, 30, 30), (318, 528, 40, 52, 15),
         (282, 566, 30, 42, -12), (348, 566, 26, 30, 20)],
        [(468, 452, 58, 36, 10), (522, 478, 40, 30, -18),
         (498, 528, 38, 54, -8), (452, 556, 30, 34, 22)],
        [(408, 642, 62, 34, 5), (468, 664, 42, 26, -10),
         (292, 662, 44, 28, -10), (238, 622, 28, 36, 18)],
    ]
    for cluster in continents:
        for cx, cy, rx, ry, rot in cluster:
            cv.ellipse(cx, cy, rx + 5, ry + 5, LAND_D, rot=rot, clip=clip_e)
        for cx, cy, rx, ry, rot in cluster:
            cv.ellipse(cx - 4, cy - 5, rx * 0.88, ry * 0.86, LAND,
                       rot=rot, clip=clip_e)
    cv.ellipse(330, 500, 34, 20, SAND, rot=-20, clip=clip_e)
    cv.ellipse(500, 500, 26, 15, SAND, rot=12, clip=clip_e)
    cv.ellipse(258, 528, 22, 13, SAND, rot=24, clip=clip_e)
    # land texture speckles
    for sx, sy, sr in ((272, 478, 9), (316, 506, 7), (292, 552, 8),
                       (340, 552, 6), (246, 584, 7), (486, 478, 8),
                       (508, 540, 7), (430, 650, 8), (300, 676, 6)):
        cv.ellipse(sx, sy, sr, sr * 0.62, LAND_D, rot=18, clip=clip_e)
    # polar cap + clouds
    cv.ellipse(ex, ey - er + 16, 120, 34, CLOUD, clip=clip_e)
    for cx, cy, rx in ((290, 440, 70), (430, 420, 88), (540, 480, 60),
                       (350, 585, 95), (490, 615, 74), (270, 620, 55),
                       (420, 705, 90)):
        cv.ellipse(cx, cy, rx, rx * 0.24, CLOUD, clip=clip_e)
        cv.ellipse(cx - rx * 0.3, cy - rx * 0.12, rx * 0.5, rx * 0.2,
                   CLOUD, clip=clip_e)
    # atmosphere rim light, upper-left
    cv.ring(ex, ey, er - 3, 7, ATMO, a0=150, a1=300)
    # window bolts + glass sheen
    for i in range(12):
        t = math.radians(i * 30 + 15)
        bx, by = wx + (wr + 19) * math.cos(t), wy + (wr + 19) * math.sin(t)
        cv.circle(bx, by, 9, INK)
        cv.circle(bx, by, 6.5, METAL_L)
        cv.circle(bx - 2, by - 2, 2.2, WHITE)
    cv.ring(wx, wy, wr - 16, 10, (90, 140, 190), a0=195, a1=262)

    # ------------------------------------------- floating bits, far side
    # a fork drifting on the left
    cv.line(120, 640, 168, 700, 7, METAL_L)
    cv.line(120, 640, 168, 700, 3, METAL_D)
    for dx in (-12, 0, 12):
        cv.line(120 + dx * 0.6, 640 - abs(dx) * 0.4,
                104 + dx, 606, 5, METAL_L)
    # stray green-onion rings
    for x, y in ((150, 470), (905, 470), (880, 880), (210, 800)):
        cv.ring(x, y, 9, 6, GREEN)

    # ------------------------------------------------------------- corgi
    # backpack (behind, poking out on the left)
    cv.rrect(300, 545, 408, 745, 26, INK)
    cv.rrect(308, 553, 400, 737, 20, (206, 216, 228))
    cv.rrect(318, 570, 352, 668, 15, INK)
    cv.rrect(323, 575, 347, 663, 11, METAL_L)
    cv.rrect(358, 570, 392, 668, 15, INK)
    cv.rrect(363, 575, 387, 663, 11, BLUE)
    cv.rect(323, 606, 347, 618, CUP_RED)
    cv.rect(363, 606, 387, 618, YELLOW)
    cv.circle(354, 696, 17, INK)
    cv.circle(354, 696, 13, RED)
    # air hose looping from the pack toward the chest
    cv.curve((392, 600), (452, 566), (492, 612), 15, INK)
    cv.curve((392, 600), (452, 566), (492, 612), 9, METAL_D)
    cv.line(360, 560, 330, 470, 9, METAL_D)     # antenna
    cv.circle(328, 462, 10, INK)
    cv.circle(328, 462, 7, YELLOW)

    # waving left arm (behind head a little, up in the air)
    cv.line(455, 600, 352, 470, 62, INK)
    cv.line(455, 600, 352, 470, 50, SUIT)
    cv.circle(348, 458, 34, INK)
    cv.circle(348, 458, 28, ORANGE)
    for dx, dy in ((-24, -22), (0, -32), (24, -22)):
        cv.circle(348 + dx, 458 + dy, 13, INK)
        cv.circle(348 + dx, 458 + dy, 10, ORANGE)
    cv.ellipse(348, 466, 15, 11, PINK)          # paw pad

    # legs: short, splayed, kicking in zero-G (drawn before torso)
    cv.line(500, 740, 428, 838, 66, INK)
    cv.line(500, 740, 428, 838, 54, SUIT)
    cv.line(640, 745, 726, 822, 66, INK)
    cv.line(640, 745, 726, 822, 54, SUIT)
    for fx, fy, rot in ((414, 852, -30), (744, 834, 28)):
        cv.ellipse(fx, fy, 44, 30, INK, rot=rot)
        cv.ellipse(fx, fy, 37, 24, ORANGE, rot=rot)
        cv.ellipse(fx, fy + 4, 20, 12, CREAM, rot=rot)
    # suit cuffs
    cv.line(452, 800, 492, 764, 14, CUP_RED)
    cv.line(688, 788, 656, 748, 14, CUP_RED)

    # torso: round white suit, tilted
    cv.ellipse(565, 648, 178, 152, INK, rot=-14)
    cv.ellipse(565, 648, 166, 140, SUIT, rot=-14)
    cv.ellipse(600, 700, 130, 96, SUIT_SH, rot=-14)
    cv.ellipse(545, 622, 140, 112, SUIT, rot=-14)
    # belly patch + belt
    cv.ellipse(565, 690, 96, 74, CREAM, rot=-14)
    cv.curve((420, 700), (565, 762), (712, 672), 20, METAL_D)
    cv.rrect(540, 706, 592, 740, 8, INK)
    cv.rrect(547, 712, 585, 734, 6, YELLOW)
    # stubby tail puff escaping the suit on the right
    cv.circle(728, 700, 40, INK)
    cv.circle(728, 700, 34, ORANGE)
    cv.circle(740, 688, 20, CREAM)

    # chest control pack
    cv.rrect(492, 594, 636, 690, 18, INK)
    cv.rrect(500, 602, 628, 682, 13, (222, 231, 240))
    cv.rrect(514, 612, 578, 648, 7, (18, 60, 66))
    cv.line(520, 636, 536, 620, 4, GREEN)
    cv.line(536, 620, 548, 630, 4, GREEN)
    cv.line(548, 630, 566, 616, 4, GREEN)
    cv.circle(600, 620, 11, INK); cv.circle(600, 620, 8, RED)
    cv.circle(600, 646, 11, INK); cv.circle(600, 646, 8, BLUE)
    cv.circle(534, 666, 10, INK); cv.circle(534, 666, 7, YELLOW)
    cv.circle(566, 666, 10, INK); cv.circle(566, 666, 7, GREEN)
    cv.circle(600, 668, 10, INK); cv.circle(600, 668, 7, PINK_D)
    # mission patch: tiny corgi flag
    cv.circle(668, 596, 30, INK)
    cv.circle(668, 596, 25, BLUE)
    cv.ellipse(668, 602, 15, 11, ORANGE)
    cv.polygon([(656, 596), (652, 582), (664, 590)], ORANGE)
    cv.polygon([(680, 596), (684, 582), (672, 590)], ORANGE)
    cv.circle(668, 604, 5, CREAM)

    # right arm reaching out with the chopsticks
    cv.line(668, 620, 742, 548, 62, INK)
    cv.line(668, 620, 742, 548, 50, SUIT)
    cv.line(706, 588, 736, 556, 13, CUP_RED)    # cuff stripe

    # -------------------------------------------------------------- head
    hx, hy = 528, 372
    # ears: big corgi triangles
    for sgn in (-1, 1):
        exx = hx + sgn * 108
        cv.polygon([(exx - 62, hy - 78), (exx + sgn * 26, hy - 218),
                    (exx + 66, hy - 66)], INK)
        cv.polygon([(exx - 50, hy - 82), (exx + sgn * 22, hy - 202),
                    (exx + 54, hy - 72)], ORANGE)
        cv.polygon([(exx - 26, hy - 92), (exx + sgn * 16, hy - 172),
                    (exx + 30, hy - 84)], PINK)
    # face
    cv.ellipse(hx, hy, 168, 150, INK)
    cv.ellipse(hx, hy, 157, 139, ORANGE)
    # white blaze up the forehead
    cv.ellipse(hx, hy - 66, 44, 82, CREAM)
    cv.ellipse(hx, hy + 62, 112, 82, CREAM)     # muzzle / cheeks
    cv.ellipse(hx - 108, hy + 30, 46, 58, ORANGE)   # cheek fluff sides
    cv.ellipse(hx + 108, hy + 30, 46, 58, ORANGE)
    cv.ellipse(hx, hy + 66, 104, 76, CREAM)
    # blush
    cv.ellipse(hx - 104, hy + 52, 26, 15, PINK)
    cv.ellipse(hx + 104, hy + 52, 26, 15, PINK)
    # raised happy eyebrows
    cv.curve((hx - 92, hy - 74), (hx - 62, hy - 96), (hx - 30, hy - 78),
             9, ORANGE_D)
    cv.curve((hx + 30, hy - 78), (hx + 62, hy - 96), (hx + 92, hy - 74),
             9, ORANGE_D)
    # eyes: cross-eyed, both pupils diving toward the noodle at centre
    for sgn in (-1, 1):
        exx = hx + sgn * 62
        cv.ellipse(exx, hy - 28, 27, 33, INK)
        cv.ellipse(exx, hy - 28, 22, 28, WHITE)
        px_ = exx - sgn * 13                    # pupil toward nose: cross-eyed
        cv.circle(px_, hy - 10, 13, NOSE)
        cv.circle(px_ - 4, hy - 16, 4.5, WHITE)
        cv.circle(px_ + 5, hy - 4, 2.4, WHITE)
    # nose
    cv.ellipse(hx, hy + 34, 30, 22, INK)
    cv.ellipse(hx, hy + 32, 25, 17, NOSE)
    cv.ellipse(hx - 9, hy + 25, 9, 5, (120, 112, 128))
    # open slurping mouth + tongue
    cv.ellipse(hx, hy + 92, 46, 38, INK)
    cv.ellipse(hx, hy + 92, 39, 31, MOUTH)
    cv.ellipse(hx + 4, hy + 112, 26, 20, TONGUE)
    cv.line(hx + 4, hy + 98, hx + 4, hy + 124, 4, PINK_D)
    cv.ellipse(hx - 20, hy + 74, 13, 9, WHITE)  # top teeth hint

    # helmet bubble over the head
    cv.ring(hx, hy - 6, 216, 13, INK)
    cv.ring(hx, hy - 6, 216, 8, GLASS)
    cv.ring(hx, hy - 6, 204, 5, (210, 240, 255), a0=180, a1=300)
    # glass highlights
    cv.curve((hx - 168, hy - 120), (hx - 196, hy - 40), (hx - 172, hy + 44),
             13, (225, 246, 255))
    cv.curve((hx - 140, hy - 152), (hx - 168, hy - 92), (hx - 156, hy - 30),
             7, WHITE)
    cv.circle(hx + 158, hy - 128, 9, WHITE)
    # helmet collar: an open arc band under the chin, not a disc
    cv.curve((hx - 128, hy + 168), (hx, hy + 238), (hx + 128, hy + 168),
             26, INK)
    cv.curve((hx - 128, hy + 168), (hx, hy + 238), (hx + 128, hy + 168),
             17, METAL)
    cv.curve((hx - 112, hy + 176), (hx, hy + 232), (hx + 112, hy + 176),
             6, METAL_L)
    cv.circle(hx - 128, hy + 168, 15, INK)
    cv.circle(hx - 128, hy + 168, 10, CUP_RED)
    cv.circle(hx + 128, hy + 168, 15, INK)
    cv.circle(hx + 128, hy + 168, 10, BLUE)
    cv.circle(hx + 196, hy + 96, 20, INK)
    cv.circle(hx + 196, hy + 96, 15, YELLOW)
    cv.circle(hx + 191, hy + 90, 5, WHITE)

    # ------------------------------------------------------ ramen cup
    cx, cy = 812, 712
    # peeled foil lid drifting beside the cup
    cv.polygon([(676, 596), (742, 560), (768, 612), (700, 644)], INK)
    cv.polygon([(682, 596), (738, 568), (758, 608), (702, 634)], METAL_L)
    cv.line(700, 600, 740, 586, 4, METAL_D)
    # cup body (slightly tilted trapezoid)
    cv.polygon([(cx - 112, cy - 62), (cx + 112, cy - 78),
                (cx + 82, cy + 118), (cx - 78, cy + 128)], INK)
    cv.polygon([(cx - 102, cy - 58), (cx + 102, cy - 73),
                (cx + 74, cy + 110), (cx - 70, cy + 119)], WHITE)
    # red label band + stripes
    cv.polygon([(cx - 96, cy - 6), (cx + 97, cy - 20),
                (cx + 88, cy + 52), (cx - 88, cy + 64)], CUP_RED)
    cv.polygon([(cx - 92, cy + 66), (cx + 86, cy + 54),
                (cx + 82, cy + 78), (cx - 86, cy + 90)], YELLOW)
    draw_text(cv, "RAMEN", cx, cy + 22, 6.2, WHITE)
    # broth surface + noodle mound
    cv.ellipse(cx, cy - 66, 112, 34, INK)
    cv.ellipse(cx, cy - 66, 104, 28, BROTH)
    for i in range(9):
        ang = i * 2.4
        nx = cx + 62 * math.cos(ang)
        ny = cy - 70 + 15 * math.sin(ang)
        cv.ring(nx, ny, 17, 8, NOODLE if i % 2 else NOODLE_D)
    cv.ellipse(cx, cy - 76, 52, 20, NOODLE)
    for i in range(6):
        cv.ring(cx - 38 + i * 15, cy - 78 + (i % 2) * 8, 11, 6, NOODLE_D)
    # toppings in the cup: narutomaki + greens
    cv.circle(cx - 66, cy - 62, 19, INK)
    cv.circle(cx - 66, cy - 62, 16, WHITE)
    cv.ring(cx - 66, cy - 62, 8, 5, PINK_D)
    for gx, gy in ((cx + 58, cy - 58), (cx + 78, cy - 70), (cx + 40, cy - 48)):
        cv.ring(gx, gy, 8, 5, GREEN)

    # lifted noodle bundle + chopsticks + paw
    bx, by = 756, 508
    # strands draping from bundle down into the cup
    for i, (ox, ph) in enumerate(((-34, 0.0), (-14, 1.6), (6, 3.1),
                                  (26, 4.4), (44, 2.2))):
        cv.wavy(bx + ox * 0.4, by + 6, cx + ox, cy - 74, 9,
                NOODLE_D if i % 2 else NOODLE, amp=13, waves=3, phase=ph)
    # the slurp strand: bundle straight to the mouth
    cv.wavy(bx - 8, by - 4, hx + 16, hy + 88, 10, NOODLE_D,
            amp=6, waves=3, phase=0.7)
    cv.wavy(bx - 4, by + 8, hx + 26, hy + 96, 8, NOODLE,
            amp=7, waves=3, phase=2.6)
    # bundle blob where chopsticks grip
    cv.ellipse(bx, by, 44, 30, NOODLE, rot=-18)
    for i in range(5):
        cv.ring(bx - 30 + i * 15, by - 8 + (i % 2) * 14, 12, 6, NOODLE_D)
    # chopsticks from paw to bundle
    cv.line(742, 532, bx + 66, by - 66, 11, INK)
    cv.line(742, 532, bx + 66, by - 66, 7, CHOP)
    cv.line(758, 552, bx + 84, by - 34, 11, INK)
    cv.line(758, 552, bx + 84, by - 34, 7, CHOP_D)
    # paw gripping them
    cv.circle(750, 544, 36, INK)
    cv.circle(750, 544, 30, ORANGE)
    cv.ellipse(742, 552, 16, 12, PINK)
    for dx, dy in ((-22, -18), (2, -28), (24, -14)):
        cv.circle(750 + dx, 544 + dy, 12, INK)
        cv.circle(750 + dx, 544 + dy, 9, ORANGE)

    # ------------------------------------------- zero-G escapees (funny)
    # one noodle strand stuck across the lower-left helmet glass
    cv.wavy(hx - 196, hy + 96, hx - 58, hy + 178, 9, NOODLE,
            amp=13, waves=3, phase=1.2)
    cv.circle(hx - 198, hy + 92, 18, INK)       # narutomaki stuck to glass
    cv.circle(hx - 198, hy + 92, 15, WHITE)
    cv.ring(hx - 198, hy + 92, 8, 5, PINK_D)
    cv.circle(hx - 198, hy + 92, 3, PINK_D)
    # half egg floating past the helmet, top right
    cv.ellipse(796, 300, 46, 36, INK, rot=24)
    cv.ellipse(796, 300, 40, 30, WHITE, rot=24)
    cv.circle(802, 298, 18, YOLK)
    cv.circle(795, 291, 6, (255, 216, 120))
    # loose noodle curl + droplets + onion bits drifting
    cv.ring(238, 318, 26, 10, NOODLE)
    cv.ring(238, 318, 13, 8, NOODLE_D)
    cv.wavy(238, 344, 282, 392, 8, NOODLE, amp=10, waves=2)
    for x, y, r in ((700, 640, 13), (664, 700, 9), (918, 560, 11),
                    (946, 640, 8), (640, 420, 9), (872, 392, 10),
                    (300, 830, 9), (120, 560, 8)):
        cv.circle(x, y, r, INK)
        cv.circle(x, y, r - 2.5, BROTH)
        cv.circle(x - r * 0.35, y - r * 0.35, r * 0.3, (255, 205, 140))
    for x, y in ((726, 428), (902, 300), (648, 790), (180, 720)):
        cv.ring(x, y, 9, 6, GREEN)
    # motion / float sparkles around the corgi
    for x, y in ((286, 430), (806, 168), (936, 452), (356, 872)):
        cv.line(x - 14, y, x + 14, y, 5, YELLOW)
        cv.line(x, y - 14, x, y + 14, 5, YELLOW)
        cv.circle(x, y, 5, WHITE)

    # ------------------------------------------------------- speech bubble
    cv.rrect(656, 70, 964, 166, 34, INK)
    cv.rrect(663, 77, 957, 159, 28, WHITE)
    cv.polygon([(700, 156), (734, 156), (688, 218)], INK)
    cv.polygon([(706, 154), (728, 154), (694, 204)], WHITE)
    draw_text(cv, "WORTH IT!", 810, 118, 5.4, CUP_D)

    # ------------------------------------------------------------ caption
    cv.rrect(178, 914, 846, 992, 24, INK)
    cv.rrect(186, 922, 838, 984, 18, (16, 34, 58))
    cv.rrect(186, 922, 838, 984, 18, (20, 44, 74))
    draw_text(cv, "ZERO-G RAMEN", 512, 953, 8.2, YELLOW)


# ------------------------------------------------------------------- output
def downsample(cv):
    """2x box downsample 2048 -> 1024, returns raw RGB rows."""
    src = cv.buf
    rows = []
    stride = W * 3
    for y in range(OUT):
        row = bytearray(OUT * 3)
        base0 = (2 * y) * stride
        base1 = base0 + stride
        for x in range(OUT):
            i0 = base0 + x * 6
            i1 = base1 + x * 6
            o = x * 3
            row[o] = (src[i0] + src[i0 + 3] + src[i1] + src[i1 + 3]) >> 2
            row[o + 1] = (src[i0 + 1] + src[i0 + 4]
                          + src[i1 + 1] + src[i1 + 4]) >> 2
            row[o + 2] = (src[i0 + 2] + src[i0 + 5]
                          + src[i1 + 2] + src[i1 + 5]) >> 2
        rows.append(bytes(row))
    return rows


def write_png(path, rows):
    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    raw = b"".join(b"\x00" + r for r in rows)
    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", OUT, OUT, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(raw, 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


def main():
    cv = Canvas()
    draw(cv)
    rows = downsample(cv)
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "entry.png")
    size = write_png(path, rows)
    print(f"wrote {path}: {OUT}x{OUT}, {size} bytes")


if __name__ == "__main__":
    main()
