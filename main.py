#!/usr/bin/env python3
"""One-page newspaper image summing up Thursday 26 November 2026.

Draws a 1024x1024 front page with a bitmap font written here, renders at
double size and downscales for clean edges. Standard library only, no
network, no randomness, no clock: the same bytes come out every run.
"""

import binascii
import os
import struct
import zlib

W = 1024
H = 1024
SS = 2  # supersample factor
CW = W * SS
CH = H * SS

# Palette.
PAPER = (250, 246, 236)
INK = (26, 26, 30)
RED = (178, 34, 24)
BLUE = (31, 73, 125)
SKY = (198, 220, 235)
SKY_DARK = (150, 180, 205)
CLOUD = (225, 228, 232)
WHITE = (255, 255, 255)
PANEL = (255, 253, 248)
BAND_A = (242, 236, 222)
BAND_B = (250, 246, 236)
GOLD = (212, 160, 32)
GREEN = (46, 110, 62)
ORANGE = (214, 110, 30)
GREY = (110, 110, 116)
LIGHT_GREY = (205, 205, 210)

# 5x7 bitmap font. Each glyph is 7 rows; each row is a 5-bit number whose
# most significant bit is the leftmost column. Only capitals, digits and
# the punctuation this page needs.
FONT = {
    "A": (0x0E, 0x11, 0x11, 0x1F, 0x11, 0x11, 0x11),
    "B": (0x1E, 0x11, 0x11, 0x1E, 0x11, 0x11, 0x1E),
    "C": (0x0E, 0x11, 0x10, 0x10, 0x10, 0x11, 0x0E),
    "D": (0x1E, 0x11, 0x11, 0x11, 0x11, 0x11, 0x1E),
    "E": (0x1F, 0x10, 0x10, 0x1E, 0x10, 0x10, 0x1F),
    "F": (0x1F, 0x10, 0x10, 0x1E, 0x10, 0x10, 0x10),
    "G": (0x0E, 0x11, 0x10, 0x17, 0x11, 0x11, 0x0F),
    "H": (0x11, 0x11, 0x11, 0x1F, 0x11, 0x11, 0x11),
    "I": (0x0E, 0x04, 0x04, 0x04, 0x04, 0x04, 0x0E),
    "J": (0x07, 0x02, 0x02, 0x02, 0x02, 0x12, 0x0C),
    "K": (0x11, 0x12, 0x14, 0x18, 0x14, 0x12, 0x11),
    "L": (0x10, 0x10, 0x10, 0x10, 0x10, 0x10, 0x1F),
    "M": (0x11, 0x1B, 0x15, 0x15, 0x11, 0x11, 0x11),
    "N": (0x11, 0x19, 0x15, 0x13, 0x11, 0x11, 0x11),
    "O": (0x0E, 0x11, 0x11, 0x11, 0x11, 0x11, 0x0E),
    "P": (0x1E, 0x11, 0x11, 0x1E, 0x10, 0x10, 0x10),
    "Q": (0x0E, 0x11, 0x11, 0x11, 0x15, 0x12, 0x0D),
    "R": (0x1E, 0x11, 0x11, 0x1E, 0x14, 0x12, 0x11),
    "S": (0x0F, 0x10, 0x10, 0x0E, 0x01, 0x01, 0x1E),
    "T": (0x1F, 0x04, 0x04, 0x04, 0x04, 0x04, 0x04),
    "U": (0x11, 0x11, 0x11, 0x11, 0x11, 0x11, 0x0E),
    "V": (0x11, 0x11, 0x11, 0x11, 0x11, 0x0A, 0x04),
    "W": (0x11, 0x11, 0x11, 0x15, 0x15, 0x1B, 0x11),
    "X": (0x11, 0x11, 0x0A, 0x04, 0x0A, 0x11, 0x11),
    "Y": (0x11, 0x11, 0x0A, 0x04, 0x04, 0x04, 0x04),
    "Z": (0x1F, 0x01, 0x02, 0x04, 0x08, 0x10, 0x1F),
    "0": (0x0E, 0x11, 0x13, 0x15, 0x19, 0x11, 0x0E),
    "1": (0x04, 0x0C, 0x04, 0x04, 0x04, 0x04, 0x0E),
    "2": (0x0E, 0x11, 0x01, 0x06, 0x08, 0x10, 0x1F),
    "3": (0x1E, 0x01, 0x01, 0x0E, 0x01, 0x01, 0x1E),
    "4": (0x02, 0x06, 0x0A, 0x12, 0x1F, 0x02, 0x02),
    "5": (0x1F, 0x10, 0x1E, 0x01, 0x01, 0x11, 0x0E),
    "6": (0x06, 0x08, 0x10, 0x1E, 0x11, 0x11, 0x0E),
    "7": (0x1F, 0x01, 0x02, 0x04, 0x08, 0x08, 0x08),
    "8": (0x0E, 0x11, 0x11, 0x0E, 0x11, 0x11, 0x0E),
    "9": (0x0E, 0x11, 0x11, 0x0F, 0x01, 0x02, 0x0C),
    " ": (0, 0, 0, 0, 0, 0, 0),
    ".": (0, 0, 0, 0, 0, 0x0C, 0x0C),
    ",": (0, 0, 0, 0, 0x0C, 0x04, 0x08),
    "-": (0, 0, 0, 0x0E, 0, 0, 0),
    "+": (0, 0x04, 0x04, 0x1F, 0x04, 0x04, 0),
    "%": (0x19, 0x1A, 0x02, 0x04, 0x08, 0x0B, 0x13),
    "/": (0x01, 0x02, 0x02, 0x04, 0x08, 0x08, 0x10),
    ":": (0, 0x0C, 0x0C, 0, 0x0C, 0x0C, 0),
    "'": (0x04, 0x04, 0x08, 0, 0, 0, 0),
    "(": (0x02, 0x04, 0x08, 0x08, 0x08, 0x04, 0x02),
    ")": (0x08, 0x04, 0x02, 0x02, 0x02, 0x04, 0x08),
    "&": (0x0C, 0x12, 0x14, 0x08, 0x15, 0x12, 0x0D),
    "!": (0x04, 0x04, 0x04, 0x04, 0x04, 0, 0x04),
    "?": (0x0E, 0x11, 0x01, 0x06, 0x04, 0, 0x04),
    "$": (0x04, 0x0F, 0x14, 0x0E, 0x05, 0x1E, 0x04),
    "=": (0, 0, 0x1F, 0, 0x1F, 0, 0),
    "*": (0, 0x04, 0x15, 0x0E, 0x15, 0x04, 0),
}


class Canvas:
    """RGB canvas at double size; all coordinates are final-page pixels."""

    def __init__(self):
        self.buf = bytearray(CW * CH * 3)
        self.fill(PAPER)

    def _idx(self, x, y):
        return (y * CW + x) * 3

    def set(self, x, y, color):
        if 0 <= x < CW and 0 <= y < CH:
            i = self._idx(x, y)
            self.buf[i] = color[0]
            self.buf[i + 1] = color[1]
            self.buf[i + 2] = color[2]

    def fill(self, color):
        r, g, b = color
        self.buf[0::3] = bytes([r]) * (CW * CH)
        self.buf[1::3] = bytes([g]) * (CW * CH)
        self.buf[2::3] = bytes([b]) * (CW * CH)

    def rect(self, x0, y0, x1, y1, color):
        """Filled rectangle, final coords, x1/y1 exclusive."""
        ax0 = max(0, int(x0 * SS))
        ay0 = max(0, int(y0 * SS))
        ax1 = min(CW, int(x1 * SS))
        ay1 = min(CH, int(y1 * SS))
        if ax1 <= ax0 or ay1 <= ay0:
            return
        r, g, b = color
        row = bytes([r, g, b]) * (ax1 - ax0)
        for y in range(ay0, ay1):
            i = (y * CW + ax0) * 3
            self.buf[i:i + len(row)] = row

    def hline(self, x0, x1, y, color, thick=1):
        self.rect(x0, y, x1, y + thick, color)

    def vline(self, x, y0, y1, color, thick=1):
        self.rect(x, y0, x + thick, y1, color)

    def line(self, x0, y0, x1, y1, color, thick=1):
        """Bresenham line, final coords, square brush of side thick."""
        ax0, ay0 = int(x0 * SS), int(y0 * SS)
        ax1, ay1 = int(x1 * SS), int(y1 * SS)
        dx = abs(ax1 - ax0)
        dy = -abs(ay1 - ay0)
        sx = 1 if ax0 < ax1 else -1
        sy = 1 if ay0 < ay1 else -1
        err = dx + dy
        half = max(0, (thick * SS) // 2)
        while True:
            for oy in range(-half, half + 1):
                for ox in range(-half, half + 1):
                    self.set(ax0 + ox, ay0 + oy, color)
            if ax0 == ax1 and ay0 == ay1:
                break
            e2 = 2 * err
            if e2 >= dy:
                err += dy
                ax0 += sx
            if e2 <= dx:
                err += dx
                ay0 += sy

    def circle(self, cx, cy, r, color):
        """Filled circle, final coords."""
        cr = int(r * SS)
        ccx, ccy = int(cx * SS), int(cy * SS)
        for dy in range(-cr, cr + 1):
            dx = int((cr * cr - dy * dy) ** 0.5)
            for x in range(ccx - dx, ccx + dx + 1):
                self.set(x, ccy + dy, color)

    def ring(self, cx, cy, r, color, thick=1):
        """Circle outline."""
        cr = int(r * SS)
        ccx, ccy = int(cx * SS), int(cy * SS)
        t = max(1, int(thick * SS))
        for dy in range(-cr, cr + 1):
            for dx in range(-cr, cr + 1):
                d = (dx * dx + dy * dy) ** 0.5
                if cr - t <= d <= cr:
                    self.set(ccx + dx, ccy + dy, color)

    def ellipse(self, cx, cy, rx, ry, color):
        crx, cry = int(rx * SS), int(ry * SS)
        ccx, ccy = int(cx * SS), int(cy * SS)
        for dy in range(-cry, cry + 1):
            span = int(crx * (1 - (dy * dy) / max(1, cry * cry)) ** 0.5)
            for x in range(ccx - span, ccx + span + 1):
                self.set(x, ccy + dy, color)

    def tri(self, x0, y0, x1, y1, x2, y2, color):
        """Filled triangle, final coords, scanline fill."""
        pts = sorted([(x0, y0), (x1, y1), (x2, y2)], key=lambda p: p[1])
        (ax, ay), (bx, by), (cx, cy) = pts
        if ay == cy:
            return
        def edge_x(y, p, q):
            if q[1] == p[1]:
                return p[0]
            return p[0] + (q[0] - p[0]) * (y - p[1]) / (q[1] - p[1])
        y_start = int(max(0, ay * SS))
        y_end = int(min(CH - 1, cy * SS))
        for yy in range(y_start, y_end + 1):
            y = yy / SS
            xs = []
            for p, q in ((pts[0], pts[1]), (pts[1], pts[2]), (pts[0], pts[2])):
                if min(p[1], q[1]) <= y <= max(p[1], q[1]):
                    xs.append(edge_x(y, p, q))
            if len(xs) >= 2:
                xa, xb = min(xs), max(xs)
                for xx in range(int(xa * SS), int(xb * SS) + 1):
                    self.set(xx, yy, color)

    # ---- text ----
    def text(self, x, y, unit, color, s):
        """Draw text; unit = canvas pixels per font unit. Returns width
        in final pixels. y is the top of the cap height."""
        s = s.upper()
        u = max(1, int(unit))
        cx = int(x * SS)
        cy = int(y * SS)
        for ch in s:
            glyph = FONT.get(ch, FONT[" "])
            for row in range(7):
                bits = glyph[row]
                for col in range(5):
                    if bits & (1 << (4 - col)):
                        px0 = cx + col * u
                        py0 = cy + row * u
                        for yy in range(py0, py0 + u):
                            for xx in range(px0, px0 + u):
                                self.set(xx, yy, color)
            cx += 6 * u
        return (cx - int(x * SS) - u) / SS

    def text_w(self, unit, s):
        return (len(s.upper()) * 6 - 1) * unit / SS

    def text_center(self, cx, y, unit, color, s):
        w = self.text_w(unit, s)
        self.text(cx - w / 2, y, unit, color, s)
        return w


def text_w(unit, s):
    """Width of a string in final pixels, without drawing."""
    return (len(s.upper()) * 6 - 1) * unit / SS


def wrap(text, unit, max_w):
    """Greedy word wrap; returns list of lines fitting max_w final px."""
    words = text.split(" ")
    lines = []
    cur = ""
    for word in words:
        trial = word if not cur else cur + " " + word
        if text_w(unit, trial) <= max_w or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


# ---- small drawn scenes ----
# icon(cv, kind, x, y, s, fg, bg): draws inside a square of side s final px
# whose top-left corner is (x, y). Only simple shapes, no outside assets.

def icon(cv, kind, x, y, s, fg, bg):
    cx = x + s / 2
    cy = y + s / 2
    q = s / 10.0
    if kind == "balloon":
        cv.ellipse(cx, cy - q, 3.2 * q, 3.6 * q, fg)
        cv.ellipse(cx, cy - q, 1.6 * q, 3.6 * q, bg)
        cv.line(cx - 1.6 * q, cy + 2.2 * q, cx - 0.8 * q, cy + 3.4 * q, INK, 1)
        cv.line(cx + 1.6 * q, cy + 2.2 * q, cx + 0.8 * q, cy + 3.4 * q, INK, 1)
        cv.rect(cx - 0.8 * q, cy + 3.4 * q, cx + 0.8 * q, cy + 4.4 * q, INK)
    elif kind == "storm":
        cv.ellipse(cx - q, cy - 1.2 * q, 2.4 * q, 1.6 * q, GREY)
        cv.ellipse(cx + q, cy - 1.2 * q, 2.2 * q, 1.5 * q, GREY)
        cv.ellipse(cx, cy - 0.6 * q, 2.6 * q, 1.4 * q, GREY)
        cv.line(cx - 1.8 * q, cy + 1.4 * q, cx - 2.4 * q, cy + 3.4 * q, BLUE, 1)
        cv.line(cx, cy + 1.4 * q, cx - 0.6 * q, cy + 3.4 * q, BLUE, 1)
        cv.line(cx + 1.8 * q, cy + 1.4 * q, cx + 1.2 * q, cy + 3.4 * q, BLUE, 1)
        cv.tri(cx + 0.6 * q, cy + 1.0 * q, cx + 1.6 * q, cy + 1.0 * q,
               cx + 0.8 * q, cy + 3.0 * q, GOLD)
    elif kind == "ship":
        cv.rect(x + 1.2 * q, y + 1.0 * q, x + 4.0 * q, y + 3.2 * q, fg)
        cv.rect(x + 4.4 * q, y + 1.8 * q, x + 7.2 * q, y + 3.2 * q, BLUE)
        cv.rect(x + 2.4 * q, y + 3.2 * q, x + 6.0 * q, y + 4.6 * q, fg)
        cv.tri(x + 0.4 * q, y + 4.6 * q, x + 9.6 * q, y + 4.6 * q,
               x + 8.4 * q, y + 7.6 * q, INK)
        cv.rect(x + 0.4 * q, y + 7.6 * q, x + 8.4 * q, y + 8.4 * q, INK)
    elif kind == "chart":
        cv.line(x + 1.2 * q, y + 1.6 * q, x + 1.2 * q, y + 8.4 * q, INK, 1)
        cv.line(x + 1.2 * q, y + 8.4 * q, x + 8.8 * q, y + 8.4 * q, INK, 1)
        cv.line(x + 1.8 * q, y + 7.0 * q, x + 4.0 * q, y + 5.2 * q, fg, 1)
        cv.line(x + 4.0 * q, y + 5.2 * q, x + 6.0 * q, y + 6.0 * q, fg, 1)
        cv.line(x + 6.0 * q, y + 6.0 * q, x + 8.4 * q, y + 2.2 * q, fg, 1)
        cv.tri(x + 8.4 * q, y + 2.2 * q, x + 7.2 * q, y + 3.2 * q,
               x + 8.4 * q, y + 3.6 * q, fg)
    elif kind == "gavel":
        cv.rect(x + 1.0 * q, y + 1.2 * q, x + 5.0 * q, y + 3.4 * q, fg)
        cv.line(x + 4.4 * q, y + 3.0 * q, x + 8.4 * q, y + 7.6 * q, INK, 1)
        cv.rect(x + 0.8 * q, y + 7.8 * q, x + 6.0 * q, y + 8.8 * q, INK)
    elif kind == "doc":
        cv.rect(x + 2.0 * q, y + 0.8 * q, x + 8.0 * q, y + 9.2 * q, WHITE)
        cv.rect(x + 2.0 * q, y + 0.8 * q, x + 8.0 * q, y + 1.6 * q, fg)
        cv.hline(x + 3.0 * q, x + 7.0 * q, y + 3.2 * q, INK, 1)
        cv.hline(x + 3.0 * q, x + 7.0 * q, y + 4.8 * q, INK, 1)
        cv.hline(x + 3.0 * q, x + 5.6 * q, y + 6.4 * q, INK, 1)
        cv.hline(x + 2.0 * q, x + 8.0 * q, y + 0.8 * q, INK, 1)
        cv.hline(x + 2.0 * q, x + 8.0 * q, y + 9.2 * q, INK, 1)
        cv.vline(x + 2.0 * q, y + 0.8 * q, y + 9.2 * q, INK, 1)
        cv.vline(x + 8.0 * q, y + 0.8 * q, y + 9.2 * q, INK, 1)
    elif kind == "rocket":
        cv.tri(cx, y + 0.4 * q, cx - 1.6 * q, y + 5.2 * q,
               cx + 1.6 * q, y + 5.2 * q, fg)
        cv.rect(cx - 1.6 * q, y + 5.2 * q, cx + 1.6 * q, y + 6.4 * q, fg)
        cv.tri(cx - 1.6 * q, y + 5.2 * q, cx - 2.8 * q, y + 7.4 * q,
               cx - 1.6 * q, y + 7.0 * q, INK)
        cv.tri(cx + 1.6 * q, y + 5.2 * q, cx + 2.8 * q, y + 7.4 * q,
               cx + 1.6 * q, y + 7.0 * q, INK)
        cv.circle(cx, y + 3.0 * q, 0.7 * q, WHITE)
        cv.tri(cx - 0.9 * q, y + 6.4 * q, cx + 0.9 * q, y + 6.4 * q,
               cx, y + 9.2 * q, GOLD)
    elif kind == "missile":
        cv.tri(x + 1.2 * q, y + 1.0 * q, x + 8.8 * q, y + 4.4 * q,
               x + 1.2 * q, y + 6.4 * q, fg)
        cv.tri(x + 1.2 * q, y + 1.0 * q, x + 1.2 * q, y + 6.4 * q,
               x + 3.4 * q, y + 4.4 * q, fg)
        cv.line(x + 0.4 * q, y + 4.4 * q, x + 0.4 * q, y + 8.8 * q, GOLD, 1)
        cv.circle(x + 0.4 * q, y + 9.0 * q, 0.4 * q, GOLD)
    elif kind == "flame":
        cv.circle(cx, cy + 0.8 * q, 3.0 * q, fg)
        cv.tri(cx - 2.6 * q, cy + 0.4 * q, cx + 2.6 * q, cy + 0.4 * q,
               cx, cy - 4.2 * q, fg)
        cv.circle(cx, cy + 1.6 * q, 1.4 * q, GOLD)
        cv.tri(cx - 1.2 * q, cy + 1.4 * q, cx + 1.2 * q, cy + 1.4 * q,
               cx, cy - 1.6 * q, GOLD)
    elif kind == "mine":
        cv.circle(cx, cy, 2.6 * q, INK)
        for dx, dy in ((0, -3.6), (0, 3.6), (-3.6, 0), (3.6, 0),
                       (-2.5, -2.5), (2.5, -2.5), (-2.5, 2.5), (2.5, 2.5)):
            cv.line(cx, cy, cx + dx * q, cy + dy * q, INK, 1)
        cv.circle(cx - 0.8 * q, cy - 0.8 * q, 0.7 * q, WHITE)
    elif kind == "drone":
        cv.rect(cx - 1.4 * q, cy - 1.0 * q, cx + 1.4 * q, cy + 1.0 * q, INK)
        cv.line(cx - 3.4 * q, cy - 2.6 * q, cx + 3.4 * q, cy + 2.6 * q, INK, 1)
        cv.line(cx + 3.4 * q, cy - 2.6 * q, cx - 3.4 * q, cy + 2.6 * q, INK, 1)
        for px, py in ((-3.4, -2.6), (3.4, -2.6), (-3.4, 2.6), (3.4, 2.6)):
            cv.circle(cx + px * q, cy + py * q, 1.0 * q, fg)
    elif kind == "virus":
        cv.circle(cx, cy, 2.4 * q, fg)
        for dx, dy in ((0, -3.6), (0, 3.6), (-3.6, 0), (3.6, 0),
                       (-2.5, -2.5), (2.5, -2.5)):
            cv.line(cx, cy, cx + dx * q, cy + dy * q, fg, 1)
            cv.circle(cx + dx * q, cy + dy * q, 0.6 * q, fg)
        cv.circle(cx - 0.7 * q, cy - 0.5 * q, 0.5 * q, WHITE)
        cv.circle(cx + 0.8 * q, cy + 0.6 * q, 0.5 * q, WHITE)
    elif kind == "ballot":
        cv.rect(x + 1.6 * q, y + 4.4 * q, x + 8.4 * q, y + 9.0 * q, fg)
        cv.rect(x + 3.0 * q, y + 4.4 * q, x + 7.0 * q, y + 5.2 * q, bg)
        cv.rect(x + 2.6 * q, y + 0.8 * q, x + 7.4 * q, y + 4.4 * q, WHITE)
        cv.line(x + 3.4 * q, y + 3.4 * q, x + 4.6 * q, y + 2.2 * q, GREEN, 1)
        cv.line(x + 4.6 * q, y + 2.2 * q, x + 6.8 * q, y + 3.8 * q, GREEN, 1)
    elif kind == "bank":
        cv.tri(x + 0.6 * q, y + 3.0 * q, x + 9.4 * q, y + 3.0 * q,
               cx, y + 0.6 * q, fg)
        cv.rect(x + 1.4 * q, y + 3.6 * q, x + 2.6 * q, y + 7.6 * q, INK)
        cv.rect(x + 4.4 * q, y + 3.6 * q, x + 5.6 * q, y + 7.6 * q, INK)
        cv.rect(x + 7.4 * q, y + 3.6 * q, x + 8.6 * q, y + 7.6 * q, INK)
        cv.rect(x + 0.8 * q, y + 7.6 * q, x + 9.2 * q, y + 8.8 * q, INK)
    elif kind == "tank":
        cv.rect(x + 1.0 * q, y + 4.4 * q, x + 8.6 * q, y + 6.6 * q, fg)
        cv.rect(x + 3.2 * q, y + 2.4 * q, x + 6.2 * q, y + 4.4 * q, fg)
        cv.line(x + 6.2 * q, y + 3.2 * q, x + 9.4 * q, y + 2.2 * q, INK, 1)
        for wx in (2.2, 4.4, 6.6):
            cv.circle(x + wx * q, y + 7.6 * q, 0.9 * q, INK)
    elif kind == "candle":
        cv.circle(cx, cy - 2.2 * q, 2.0 * q, GOLD)
        cv.tri(cx - 1.2 * q, cy - 2.0 * q, cx + 1.2 * q, cy - 2.0 * q,
               cx, cy - 4.2 * q, GOLD)
        cv.rect(cx - 1.2 * q, cy - 0.6 * q, cx + 1.2 * q, cy + 4.2 * q, WHITE)
        cv.rect(cx - 2.0 * q, cy + 4.2 * q, cx + 2.0 * q, cy + 4.8 * q, INK)
    elif kind == "speech":
        cv.rect(x + 1.0 * q, y + 1.2 * q, x + 9.0 * q, y + 6.4 * q, fg)
        cv.tri(x + 2.2 * q, y + 6.4 * q, x + 4.2 * q, y + 6.4 * q,
               x + 2.2 * q, y + 8.8 * q, fg)
        cv.hline(x + 2.2 * q, x + 7.8 * q, y + 2.8 * q, WHITE, 1)
        cv.hline(x + 2.2 * q, x + 6.4 * q, y + 4.4 * q, WHITE, 1)
    elif kind == "truck":
        cv.rect(x + 0.8 * q, y + 3.2 * q, x + 5.6 * q, y + 6.8 * q, fg)
        cv.rect(x + 5.6 * q, y + 4.4 * q, x + 8.6 * q, y + 6.8 * q, BLUE)
        cv.circle(x + 2.4 * q, y + 7.6 * q, 1.0 * q, INK)
        cv.circle(x + 7.0 * q, y + 7.6 * q, 1.0 * q, INK)
    elif kind == "wave":
        for row, off in ((2.4, 0), (4.6, 1.4), (6.8, 0)):
            for i in range(4):
                x0 = x + (0.6 + i * 2.2 + off) * q
                cv.line(x0, y + row * q, x0 + 1.1 * q, y + (row - 0.9) * q,
                        BLUE, 1)
                cv.line(x0 + 1.1 * q, y + (row - 0.9) * q,
                        x0 + 2.2 * q, y + row * q, BLUE, 1)
    elif kind == "atom":
        cv.circle(cx, cy, 1.0 * q, fg)
        cv.ring(cx, cy, 3.2 * q, fg, 1)
        cv.circle(cx - 3.2 * q, cy, 0.7 * q, fg)
        cv.circle(cx + 3.2 * q, cy, 0.7 * q, fg)
        cv.circle(cx, cy - 3.2 * q, 0.7 * q, fg)
        cv.circle(cx, cy + 3.2 * q, 0.7 * q, fg)
    elif kind == "factory":
        cv.rect(x + 0.8 * q, y + 4.6 * q, x + 7.6 * q, y + 8.8 * q, fg)
        cv.tri(x + 0.8 * q, y + 4.6 * q, x + 3.0 * q, y + 4.6 * q,
               x + 1.9 * q, y + 2.8 * q, fg)
        cv.tri(x + 3.0 * q, y + 4.6 * q, x + 5.4 * q, y + 4.6 * q,
               x + 4.2 * q, y + 2.8 * q, fg)
        cv.rect(x + 7.6 * q, y + 1.4 * q, x + 9.0 * q, y + 8.8 * q, INK)
        cv.circle(x + 8.3 * q, y + 0.6 * q, 0.9 * q, CLOUD)
    elif kind == "satellite":
        cv.rect(cx - 1.4 * q, cy - 1.4 * q, cx + 1.4 * q, cy + 1.4 * q, fg)
        cv.rect(x + 0.4 * q, y + 3.4 * q, x + 2.8 * q, y + 6.6 * q, BLUE)
        cv.rect(x + 7.2 * q, y + 3.4 * q, x + 9.6 * q, y + 6.6 * q, BLUE)
        cv.line(cx - 1.4 * q, cy, x + 2.8 * q, y + 5.0 * q, INK, 1)
        cv.line(cx + 1.4 * q, cy, x + 7.2 * q, y + 5.0 * q, INK, 1)
        cv.tri(cx + 1.0 * q, cy - 1.4 * q, cx + 2.6 * q, cy - 2.8 * q,
               cx + 2.6 * q, cy - 1.0 * q, GOLD)
    elif kind == "chip":
        cv.rect(cx - 2.6 * q, cy - 2.6 * q, cx + 2.6 * q, cy + 2.6 * q, fg)
        cv.rect(cx - 1.2 * q, cy - 1.2 * q, cx + 1.2 * q, cy + 1.2 * q, bg)
        for i in range(3):
            px = cx - 1.6 * q + i * 1.6 * q
            cv.line(px, cy - 2.6 * q, px, cy - 3.8 * q, INK, 1)
            cv.line(px, cy + 2.6 * q, px, cy + 3.8 * q, INK, 1)
            cv.line(cx - 2.6 * q, px, cx - 3.8 * q, px, INK, 1)
            cv.line(cx + 2.6 * q, px, cx + 3.8 * q, px, INK, 1)
    elif kind == "plane":
        cv.ellipse(cx, cy, 4.0 * q, 1.1 * q, fg)
        cv.tri(cx - 0.6 * q, cy - 0.8 * q, cx + 1.2 * q, cy - 0.8 * q,
               cx - 0.2 * q, cy - 3.4 * q, fg)
        cv.tri(cx - 3.4 * q, cy, cx - 2.4 * q, cy - 1.0 * q,
               cx - 2.4 * q, cy + 1.0 * q, fg)
        cv.circle(cx + 2.8 * q, cy - 0.3 * q, 0.4 * q, WHITE)
    elif kind == "ball":
        cv.circle(cx, cy, 3.4 * q, fg)
        cv.circle(cx, cy, 1.0 * q, WHITE)
        cv.line(cx, cy - 3.4 * q, cx, cy - 1.0 * q, WHITE, 1)
        cv.line(cx, cy + 1.0 * q, cx, cy + 3.4 * q, WHITE, 1)
        cv.line(cx - 3.4 * q, cy, cx - 1.0 * q, cy, WHITE, 1)
        cv.line(cx + 1.0 * q, cy, cx + 3.4 * q, cy, WHITE, 1)
    elif kind == "guitar":
        cv.circle(cx - 1.2 * q, cy + 1.6 * q, 2.4 * q, fg)
        cv.circle(cx - 1.2 * q, cy + 1.6 * q, 0.9 * q, INK)
        cv.line(cx + 0.4 * q, cy - 0.2 * q, cx + 3.6 * q, cy - 3.6 * q, INK, 1)
        cv.rect(cx + 3.2 * q, cy - 4.4 * q, cx + 4.4 * q, cy - 3.0 * q, INK)
    elif kind == "paw":
        cv.ellipse(cx, cy + 1.2 * q, 2.4 * q, 1.8 * q, fg)
        for px, py in ((-2.2, -1.8), (0, -2.6), (2.2, -1.8)):
            cv.circle(cx + px * q, cy + py * q, 0.9 * q, fg)
    elif kind == "sub":
        cv.ellipse(cx, cy + 0.6 * q, 4.0 * q, 1.8 * q, fg)
        cv.rect(cx - 1.2 * q, cy - 2.2 * q, cx + 1.2 * q, cy - 0.6 * q, fg)
        cv.line(cx - 0.4 * q, cy - 2.2 * q, cx - 0.4 * q, cy - 3.6 * q, INK, 1)
        cv.circle(cx + 3.2 * q, cy + 0.6 * q, 0.4 * q, WHITE)
    elif kind == "building":
        cv.rect(x + 2.0 * q, y + 0.8 * q, x + 8.0 * q, y + 9.2 * q, fg)
        for row in range(3):
            for col in range(2):
                cv.rect(x + (3.0 + col * 2.4) * q, y + (2.0 + row * 2.2) * q,
                        x + (4.0 + col * 2.4) * q, y + (3.0 + row * 2.2) * q,
                        WHITE)
    elif kind == "star":
        cv.tri(cx, y + 0.6 * q, cx - 1.2 * q, y + 4.0 * q,
               cx + 1.2 * q, y + 4.0 * q, GOLD)
        cv.tri(cx, y + 9.4 * q, cx - 1.2 * q, y + 6.0 * q,
               cx + 1.2 * q, y + 6.0 * q, GOLD)
        cv.tri(x + 0.6 * q, cy, x + 4.0 * q, cy - 1.2 * q,
               x + 4.0 * q, cy + 1.2 * q, GOLD)
        cv.tri(x + 9.4 * q, cy, x + 6.0 * q, cy - 1.2 * q,
               x + 6.0 * q, cy + 1.2 * q, GOLD)
    else:
        cv.circle(cx, cy, 3.0 * q, fg)
        cv.text(cx - 1.5 * q, cy - 2.0 * q, 2, bg, "?")


# ---- the day's stories, in my own short words ----
# (icon, title, detail). Detail is empty for dense bands.

REGIONS = [
    ("NORTH AMERICA", [
        ("balloon", "PARADE PUT OFF", ""),
        ("ship", "US TARIFFS: 14 NATIONS", ""),
        ("chart", "US GROWTH 4.3%", ""),
        ("gavel", "COURT HALTS FCC REVIEW", ""),
        ("doc", "BIRTHRIGHT BLOCKED", ""),
        ("rocket", "1M SATELLITES OK'D", ""),
    ]),
    ("EUROPE", [
        ("bank", "EU WEIGHS 45 BLN LOAN", ""),
        ("missile", "KYIV HIT OVERNIGHT", ""),
        ("chart", "UK MIGRATION AT 77,000", ""),
        ("gavel", "GERMANY FOILS PLOT", ""),
        ("bank", "SPANIARD TO LEAD ECB", ""),
        ("tank", "5 NATIONS BUY CV90S", ""),
        ("ballot", "SERBIA VOTE SET", ""),
    ]),
    ("MIDDLE EAST", [
        ("missile", "GAZA STRIKES: 9 DEAD", ""),
        ("mine", "IRAN CLAIMS TANKER HIT", ""),
        ("drone", "KUWAIT DRONE KILLS 2", ""),
        ("flame", "HOUTHIS HIT SAUDI PORT", ""),
        ("gavel", "NETANYAHU CASE PRESSED", ""),
        ("speech", "KUSHNER ON PUTIN", ""),
        ("candle", "MUMBAI MARKS 18 YEARS", ""),
    ]),
    ("AFRICA", [
        ("flame", "CAIRO FIRE: 31 DEAD", "Driver held; Egypt mourns"),
        ("virus", "EBOLA SPREADS IN CONGO", "12,000+ cases confirmed"),
        ("ballot", "GUINEA-BISSAU DELAYED", "Polls pushed to 2028"),
        ("truck", "EGYPT ROAD TOLL 5,829", "Deaths up 10.8% in 2025"),
    ]),
    ("ASIA-PACIFIC", [
        ("wave", "BOGOR MINE FLOOD", ""),
        ("atom", "KIM ORDERS MORE NUKES", ""),
        ("doc", "PYONGYANG EXPELS ENVOY", ""),
        ("factory", "BANGKOK BLAST HURTS 9", ""),
        ("chart", "KOREA RATE UP TO 3.25%", ""),
        ("ballot", "NZ VOTE COUNTED", ""),
    ]),
    ("SOUTH ASIA", [
        ("wave", "NEPAL FLOODS: 213 DEAD", "Indian victims counted"),
        ("paw", "INDIA CHEETAHS NOW 62", "Big cats rebound"),
        ("plane", "ABREGO LANDS IN SPAIN", "US case dropped"),
    ]),
    ("SCIENCE & TECH", [
        ("satellite", "DART CRATER PHOTOGRAPHED", "Stadium-size scar seen"),
        ("chip", "NVIDIA PAUSES SHIPMENTS", "SE Asia deliveries held"),
        ("plane", "NORSE AIRLINE GROUNDED", "Budget carrier halts flights"),
    ]),
    ("SPORT & CULTURE", [
        ("ball", "NFL THANKSGIVING", "Bears 39-35 Lions; Eagles 39-38 Cowboys"),
        ("guitar", "ANDY TAYLOR DIES AT 65", "Duran Duran guitarist"),
    ]),
]

SECONDARY = [
    ("ship", "US TARIFFS FOR 14 PARTNERS",
     ["China capped at 20%", "Hearings 25 Jan"]),
    ("flame", "CAIRO TANKER FIRE",
     ["31 dead, 21 hurt", "Driver arrested"]),
    ("missile", "GAZA: THIRD NIGHT OF STRIKES",
     ["Deir al-Balah hit", "Truce a year old"]),
    ("mine", "IRAN CLAIMS MINE HIT",
     ["Tanker near Khasab", "Claim not verified"]),
    ("missile", "KYIV UNDER FIRE",
     ["113 drones hit Kyiv", "7 hurt, 3 dead"]),
]

ALSO_ON = ("Rocker the coonhound wins the National Dog Show; Sinner out of the "
           "Australian Open; Babcock wins an 11.4 bln submarine deal; "
           "UniCredit eyes the Commerzbank chair; EU budget 2028-34 still "
           "unsettled; EPA finds no lead in Iowa air after an old munitions blast.")

TRAP_HEAD = "NOT 26 NOVEMBER NEWS - LEFT OUT:"
TRAP_LINES = [
    "Cairo tanker crash: Wednesday evening. 26 Nov news: toll of 31, mourning, driver held.",
    "Hormuz mine hits: first reported a day earlier. 26 Nov news: the new claim + bulletin 223/26.",
]


# ---- layout ----

def draw_masthead(cv):
    cv.text_center(512, 12, 4, RED, "THE WORLD IN ONE PAGE")
    cv.text_center(512, 34, 11, INK, "THURSDAY 26 NOVEMBER 2026")
    cv.text_center(512, 88, 4, INK,
                   "EVERY BIG STORY OF THE DAY - SUMMED UP IN A SINGLE PICTURE")
    cv.hline(10, 1014, 110, INK, 3)
    cv.hline(10, 1014, 116, RED, 1)


def draw_lead(cv):
    x0, y0, x1, y1 = 10, 122, 1014, 318
    cv.rect(x0, y0, x1, y1, PANEL)
    # sky and street scene, left half
    sx0, sx1 = x0 + 4, 540
    cv.rect(sx0, y0 + 4, sx1, y1 - 4, SKY)
    cv.circle(120, 160, 22, GOLD)
    cv.ellipse(300, 150, 70, 18, CLOUD)
    cv.ellipse(380, 140, 55, 15, CLOUD)
    cv.ellipse(180, 138, 48, 13, CLOUD)
    # skyline
    for bx, bw, bh in ((20, 42, 60), (70, 34, 84), (112, 48, 52),
                       (168, 36, 92), (212, 44, 66), (264, 38, 80),
                       (310, 46, 58), (364, 34, 88), (406, 44, 62),
                       (458, 40, 76), (500, 36, 54)):
        cv.rect(bx, 300 - bh, bx + bw, 300, INK)
        for wy in range(300 - bh + 8, 296, 14):
            for wx in range(bx + 6, bx + bw - 4, 12):
                cv.rect(wx, wy, wx + 5, wy + 7, GOLD)
    # parade balloon
    cv.ellipse(300, 205, 62, 78, ORANGE)
    cv.ellipse(300, 205, 30, 78, GOLD)
    cv.line(252, 262, 238, 292, INK, 1)
    cv.line(348, 262, 362, 292, INK, 1)
    cv.rect(232, 292, 250, 300, INK)
    cv.rect(350, 292, 368, 300, INK)
    # rain
    for rx in range(30, 530, 34):
        cv.line(rx, 150, rx - 10, 185, SKY_DARK, 1)
        cv.line(rx + 12, 210, rx + 2, 245, SKY_DARK, 1)
    # street with crowd
    cv.rect(sx0, 300, sx1, y1 - 4, INK)
    for cx in range(30, 530, 22):
        cv.circle(cx, 308, 4, WHITE)
    cv.hline(sx0, sx1, 300, GOLD, 2)
    # border
    cv.rect(x0, y0, x1, y0 + 2, INK)
    cv.rect(x0, y1 - 2, x1, y1, INK)
    cv.rect(x0, y0, x0 + 2, y1, INK)
    cv.rect(x1 - 2, y0, x1, y1, INK)
    # text, right half
    tx = 560
    cv.text(tx, 134, 4, RED, "LEAD STORY - NEW YORK")
    cv.text(tx, 156, 8, INK, "STORM STOPS")
    cv.text(tx, 192, 8, INK, "THE PARADE")
    lines = [
        "Macy's Thanksgiving march put off",
        "for the first time in 100 years.",
        "Moved to Saturday 28 November.",
        "800,000+ homes without power;",
        "2,000+ flights delayed.",
    ]
    yy = 232
    for ln in lines:
        cv.text(tx, yy, 4, INK, ln)
        yy += 17


def draw_secondary(cv):
    y0, y1 = 324, 458
    w = 198
    for i, (kind, title, details) in enumerate(SECONDARY):
        x0 = 10 + i * 203
        x1 = x0 + w
        cv.rect(x0, y0, x1, y1, PANEL)
        cv.rect(x0, y0, x1, y0 + 6, RED if i % 2 == 0 else BLUE)
        cv.rect(x0, y0, x1, y0 + 1, INK)
        cv.rect(x0, y1 - 1, x1, y1, INK)
        cv.rect(x0, y0, x0 + 1, y1, INK)
        cv.rect(x1 - 1, y0, x1, y1, INK)
        icon(cv, kind, x0 + 10, y0 + 12, 30,
             RED if kind in ("flame", "missile") else BLUE, PANEL)
        yy = y0 + 48
        for ln in wrap(title, 4, w - 20):
            cv.text(x0 + 10, yy, 4, INK, ln)
            yy += 15
        yy += 2
        for ln in details:
            for sub in wrap(ln, 3, w - 20):
                if yy + 12 > y1 - 4:
                    break
                cv.text(x0 + 10, yy, 3, GREY, sub)
                yy += 12


def draw_regions(cv):
    y = 464
    band_h = 56
    for bi, (name, stories) in enumerate(REGIONS):
        band_bg = BAND_A if bi % 2 == 0 else BAND_B
        cv.rect(10, y, 1014, y + band_h, band_bg)
        # header bar
        cv.rect(10, y, 1014, y + 18, BLUE)
        cv.text(16, y + 2, 4, WHITE, name)
        cv.text(1014 - 16 - cv.text_w(4, "26 NOV 2026 - " + str(len(stories))
                                       + " STORIES"), y + 2, 4, WHITE,
                "26 NOV 2026 - " + str(len(stories)) + " STORIES")
        # story cells
        n = len(stories)
        cell_w = 1004 // n
        for ci, (kind, title, detail) in enumerate(stories):
            cx0 = 10 + ci * cell_w
            cx1 = cx0 + cell_w if ci < n - 1 else 1014
            if ci > 0:
                cv.vline(cx0, y + 20, y + band_h - 2, LIGHT_GREY, 1)
            wide = (cx1 - cx0) >= 240
            icon(cv, kind, cx0 + 4, y + 23, 22,
                 RED if kind in ("flame", "missile", "mine") else BLUE, band_bg)
            tx = cx0 + 29
            tw = cx1 - tx - 4
            cv.text(cx1 - 4 - cv.text_w(2, "26 NOV"), y + 21, 2, RED, "26 NOV")
            yy = y + 31
            for ln in wrap(title, 3, tw):
                cv.text(tx, yy, 3, INK, ln)
                yy += 12
            if wide and detail and yy + 11 <= y + band_h:
                cv.text(tx, yy, 3, GREY, detail)
        y += band_h
    return y


def draw_bottom(cv, y):
    # ALSO ON line
    yy = y + 6
    cv.text(10, yy, 3, RED, "ALSO ON 26 NOV:")
    prefix_w = cv.text_w(3, "ALSO ON 26 NOV:  ")
    lines = wrap(ALSO_ON, 3, 1004 - prefix_w)
    for ln in lines:
        cv.text(10 + prefix_w, yy, 3, INK, ln)
        yy += 12
    # date-trap box
    by0 = yy + 4
    by1 = 1018
    cv.rect(10, by0, 1014, by1, WHITE)
    cv.rect(10, by0, 1014, by0 + 2, RED)
    cv.rect(10, by1 - 2, 1014, by1, RED)
    cv.rect(10, by0, 12, by1, RED)
    cv.rect(1012, by0, 1014, by1, RED)
    cv.text(20, by0 + 6, 3, RED, TRAP_HEAD)
    ty = by0 + 20
    for ln in TRAP_LINES:
        cv.text(20, ty, 3, INK, ln)
        ty += 12


# ---- render, downscale, PNG ----

def build():
    cv = Canvas()
    draw_masthead(cv)
    draw_lead(cv)
    draw_secondary(cv)
    end_y = draw_regions(cv)
    draw_bottom(cv, end_y)
    return cv


def downscale(cv):
    out = bytearray(W * H * 3)
    src = cv.buf
    for y in range(H):
        for x in range(W):
            r = g = b = 0
            for dy in range(2):
                for dx in range(2):
                    i = (((y * 2 + dy) * CW) + (x * 2 + dx)) * 3
                    r += src[i]
                    g += src[i + 1]
                    b += src[i + 2]
            o = (y * W + x) * 3
            out[o] = r // 4
            out[o + 1] = g // 4
            out[o + 2] = b // 4
    return bytes(out)


def png_bytes(rgb, w, h):
    raw = bytearray()
    for y in range(h):
        raw.append(0)
        raw.extend(rgb[y * w * 3:(y + 1) * w * 3])
    comp = zlib.compress(bytes(raw), 9)

    def chunk(tag, data):
        body = tag + data
        return (struct.pack(">I", len(data)) + body +
                struct.pack(">I", binascii.crc32(body) & 0xFFFFFFFF))

    ihdr = struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) +
            chunk(b"IDAT", comp) + chunk(b"IEND", b""))


def main():
    rgb = downscale(build())
    data = png_bytes(rgb, W, H)
    here = os.path.dirname(os.path.abspath(__file__))
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or os.path.join(here, "out")
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "entry.png")
    with open(path, "wb") as f:
        f.write(data)
    print("wrote", path, len(data), "bytes")


if __name__ == "__main__":
    main()
