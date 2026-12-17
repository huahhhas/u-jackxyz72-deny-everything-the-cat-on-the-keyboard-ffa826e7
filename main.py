#!/usr/bin/env python3
"""Deny Everything: The Cat on the Keyboard.

Procedurally draws one 1024x1024 cartoon frame with the standard
library only: an orange cat caught sitting on a keyboard, one paw
still planted on the glowing ENTER key, the other raised in denial,
a crooked halo overhead, and the screen behind it glowing with the
gibberish it just typed -- already sent to everyone.

The scene is rendered at 2x and box-downscaled for clean edges,
then written as a PNG to /output/entry.png.
"""

import math
import os
import pathlib
import struct
import zlib

SIZE = 1024
SS = 2                      # supersample factor
W = SIZE * SS
OUTPUT = pathlib.Path("/output/entry.png")

# --- palette -------------------------------------------------------------
NAVY_TOP = (24, 38, 74)
NAVY_BOT = (10, 16, 34)
SCREEN_TOP = (196, 248, 226)
SCREEN_BOT = (120, 224, 205)
FRAME = (28, 32, 48)
INK = (24, 34, 52)
TEAL_TEXT = (18, 92, 96)
RED = (214, 48, 49)
ORANGE = (245, 154, 62)
ORANGE_DARK = (214, 110, 38)
CREAM = (255, 238, 210)
PINK = (248, 150, 160)
GOLD = (255, 205, 66)
KEY = (238, 242, 250)
KEY_SHADOW = (176, 188, 210)
BOARD = (52, 62, 92)
WHITE = (255, 255, 255)
SWEAT = (110, 205, 255)

buf = bytearray(W * W * 3)


def _set(x, y, rgb):
    if 0 <= x < W and 0 <= y < W:
        i = (y * W + x) * 3
        buf[i:i + 3] = bytes(rgb)


def _span(y, x0, x1, rgb):
    if y < 0 or y >= W:
        return
    x0 = max(0, x0)
    x1 = min(W - 1, x1)
    if x1 < x0:
        return
    i = (y * W + x0) * 3
    buf[i:i + (x1 - x0 + 1) * 3] = bytes(rgb) * (x1 - x0 + 1)


def S(v):
    return v * SS


def gradient(y0, y1, top, bot, x0=0, x1=SIZE):
    for y in range(int(y0), int(y1)):
        t = (y - y0) / max(1, (y1 - y0))
        rgb = tuple(int(top[i] + (bot[i] - top[i]) * t) for i in range(3))
        for yy in range(S(y), S(y) + SS):
            _span(yy, S(x0), S(x1) - 1, rgb)


def ellipse(cx, cy, rx, ry, rgb, rot=0.0):
    cx, cy, rx, ry = S(cx), S(cy), S(rx), S(ry)
    cr, sr = math.cos(rot), math.sin(rot)
    ext = int(math.hypot(rx, ry)) + 2
    for y in range(int(cy - ext), int(cy + ext) + 1):
        lo = hi = None
        for x in range(int(cx - ext), int(cx + ext) + 1):
            dx, dy = x - cx, y - cy
            u = (dx * cr + dy * sr) / rx
            v = (-dx * sr + dy * cr) / ry
            if u * u + v * v <= 1.0:
                if lo is None:
                    lo = x
                hi = x
        if lo is not None:
            _span(y, lo, hi, rgb)


def ring(cx, cy, rx, ry, thick, rgb, rot=0.0):
    cx, cy, rx, ry, thick = S(cx), S(cy), S(rx), S(ry), S(thick)
    cr, sr = math.cos(rot), math.sin(rot)
    ext = int(math.hypot(rx, ry) + thick) + 2
    for y in range(int(cy - ext), int(cy + ext) + 1):
        for x in range(int(cx - ext), int(cx + ext) + 1):
            dx, dy = x - cx, y - cy
            u = (dx * cr + dy * sr) / rx
            v = (-dx * sr + dy * cr) / ry
            d = abs(math.hypot(u, v) - 1.0) * min(rx, ry)
            if d <= thick / 2:
                _set(x, y, rgb)


def polygon(points, rgb):
    pts = [(S(x), S(y)) for x, y in points]
    ys = [p[1] for p in pts]
    for y in range(int(min(ys)), int(max(ys)) + 1):
        nodes = []
        n = len(pts)
        for i in range(n):
            x0, y0 = pts[i]
            x1, y1 = pts[(i + 1) % n]
            if (y0 <= y < y1) or (y1 <= y < y0):
                nodes.append(x0 + (y - y0) * (x1 - x0) / (y1 - y0))
        nodes.sort()
        for i in range(0, len(nodes) - 1, 2):
            _span(y, int(math.ceil(nodes[i])), int(math.floor(nodes[i + 1])), rgb)


def capsule(x0, y0, x1, y1, width, rgb):
    x0, y0, x1, y1, r = S(x0), S(y0), S(x1), S(y1), S(width) / 2
    dx, dy = x1 - x0, y1 - y0
    length2 = dx * dx + dy * dy or 1
    for y in range(int(min(y0, y1) - r - 1), int(max(y0, y1) + r + 2)):
        lo = hi = None
        for x in range(int(min(x0, x1) - r - 1), int(max(x0, x1) + r + 2)):
            t = max(0.0, min(1.0, ((x - x0) * dx + (y - y0) * dy) / length2))
            px, py = x0 + t * dx, y0 + t * dy
            if (x - px) ** 2 + (y - py) ** 2 <= r * r:
                if lo is None:
                    lo = x
                hi = x
        if lo is not None:
            _span(y, lo, hi, rgb)


def polyline(points, width, rgb):
    for a, b in zip(points, points[1:]):
        capsule(a[0], a[1], b[0], b[1], width, rgb)


def rounded_rect(x0, y0, x1, y1, r, rgb):
    polygon([(x0 + r, y0), (x1 - r, y0), (x1, y0 + r), (x1, y1 - r),
              (x1 - r, y1), (x0 + r, y1), (x0, y1 - r), (x0, y0 + r)], rgb)
    for cx, cy in [(x0 + r, y0 + r), (x1 - r, y0 + r),
                   (x0 + r, y1 - r), (x1 - r, y1 - r)]:
        ellipse(cx, cy, r, r, rgb)
    polygon([(x0 + r, y0), (x1 - r, y0), (x1 - r, y1), (x0 + r, y1)], rgb)
    polygon([(x0, y0 + r), (x1, y0 + r), (x1, y1 - r), (x0, y1 - r)], rgb)


def arc(cx, cy, rx, ry, a0, a1, width, rgb):
    pts = []
    steps = 28
    for i in range(steps + 1):
        a = a0 + (a1 - a0) * i / steps
        pts.append((cx + rx * math.cos(a), cy + ry * math.sin(a)))
    polyline(pts, width, rgb)


# --- stroke font (unit box, y down) --------------------------------------
GLYPHS = {
    "A": [[(0, 1), (.5, 0), (1, 1)], [(.22, .62), (.78, .62)]],
    "B": [[(0, 0), (0, 1)], [(0, 0), (.62, 0), (.85, .22), (.62, .48), (0, .48)],
          [(0, .48), (.7, .48), (.92, .72), (.7, 1), (0, 1)]],
    "C": [[(.9, .18), (.55, 0), (.15, .2), (.05, .5), (.15, .82), (.55, 1), (.9, .82)]],
    "D": [[(0, 0), (0, 1)], [(0, 0), (.55, 0), (.95, .3), (.95, .7), (.55, 1), (0, 1)]],
    "E": [[(.9, 0), (0, 0), (0, 1), (.9, 1)], [(0, .5), (.7, .5)]],
    "F": [[(.9, 0), (0, 0), (0, 1)], [(0, .5), (.7, .5)]],
    "G": [[(.9, .2), (.55, 0), (.15, .2), (.05, .5), (.15, .82), (.55, 1),
           (.92, .9), (.92, .55), (.55, .55)]],
    "H": [[(0, 0), (0, 1)], [(1, 0), (1, 1)], [(0, .5), (1, .5)]],
    "I": [[(.5, 0), (.5, 1)], [(.15, 0), (.85, 0)], [(.15, 1), (.85, 1)]],
    "J": [[(.85, 0), (.85, .8), (.55, 1), (.15, .85)]],
    "K": [[(0, 0), (0, 1)], [(.9, 0), (.1, .55)], [(.35, .38), (.92, 1)]],
    "L": [[(0, 0), (0, 1), (.9, 1)]],
    "M": [[(0, 1), (0, 0), (.5, .55), (1, 0), (1, 1)]],
    "N": [[(0, 1), (0, 0), (1, 1), (1, 0)]],
    "O": [[(.5, 0), (.9, .15), (1, .5), (.9, .85), (.5, 1), (.1, .85),
           (0, .5), (.1, .15), (.5, 0)]],
    "P": [[(0, 1), (0, 0), (.68, 0), (.92, .25), (.68, .52), (0, .52)]],
    "Q": [[(.5, 0), (.9, .15), (1, .5), (.9, .85), (.5, 1), (.1, .85),
           (0, .5), (.1, .15), (.5, 0)], [(.62, .72), (1, 1.05)]],
    "R": [[(0, 1), (0, 0), (.68, 0), (.92, .25), (.68, .52), (0, .52)],
          [(.45, .52), (.95, 1)]],
    "S": [[(.88, .18), (.5, 0), (.14, .16), (.12, .4), (.5, .52), (.86, .62),
           (.86, .85), (.48, 1), (.1, .84)]],
    "T": [[(0, 0), (1, 0)], [(.5, 0), (.5, 1)]],
    "U": [[(0, 0), (0, .78), (.25, 1), (.75, 1), (1, .78), (1, 0)]],
    "V": [[(0, 0), (.5, 1), (1, 0)]],
    "W": [[(0, 0), (.22, 1), (.5, .35), (.78, 1), (1, 0)]],
    "X": [[(0, 0), (1, 1)], [(1, 0), (0, 1)]],
    "Y": [[(0, 0), (.5, .45), (1, 0)], [(.5, .45), (.5, 1)]],
    "Z": [[(0, 0), (1, 0), (0, 1), (1, 1)]],
    "0": [[(.5, 0), (.88, .15), (.95, .5), (.88, .85), (.5, 1), (.12, .85),
           (.05, .5), (.12, .15), (.5, 0)]],
    "1": [[(.3, .18), (.58, 0), (.58, 1)]],
    "2": [[(.12, .2), (.45, 0), (.85, .18), (.85, .45), (.05, 1), (.9, 1)]],
    "3": [[(.1, .15), (.5, 0), (.85, .25), (.55, .5), (.88, .72), (.5, 1), (.1, .85)]],
    "4": [[(.68, 1), (.68, 0), (.05, .68), (.95, .68)]],
    "5": [[(.88, 0), (.15, 0), (.12, .45), (.6, .42), (.88, .65), (.7, .95),
           (.15, 1), (.08, .85)]],
    "6": [[(.85, .18), (.45, 0), (.12, .35), (.1, .75), (.42, 1), (.82, .88),
           (.85, .6), (.5, .48), (.14, .6)]],
    "7": [[(0, 0), (.95, 0), (.45, 1)]],
    "8": [[(.5, 0), (.85, .14), (.8, .4), (.5, .52), (.18, .4), (.15, .14),
           (.5, 0)], [(.5, .52), (.88, .64), (.85, .88), (.5, 1), (.15, .88),
           (.12, .64), (.5, .52)]],
    "9": [[(.15, .82), (.55, 1), (.88, .65), (.9, .28), (.58, 0), (.18, .12),
           (.15, .42), (.5, .54), (.86, .4)]],
    ",": [[(.55, .78), (.4, 1.05)]],
    ".": [[(.5, .95), (.5, .97)]],
    "?": [[(.15, .22), (.45, 0), (.82, .16), (.82, .4), (.5, .58), (.5, .74)],
          [(.5, .95), (.5, .97)]],
    "!": [[(.5, 0), (.5, .72)], [(.5, .95), (.5, .97)]],
    ";": [[(.5, .42), (.5, .44)], [(.55, .78), (.4, 1.05)]],
    ":": [[(.5, .3), (.5, .32)], [(.5, .8), (.5, .82)]],
    "'": [[(.55, 0), (.42, .25)]],
    "-": [[(.1, .5), (.9, .5)]],
    " ": [],
}


def text_width(s, size):
    return len(s) * size * 0.72


def draw_text(s, x, y, size, rgb, width=None, align="left"):
    s = s.upper()
    w = text_width(s, size)
    if align == "center":
        x -= w / 2
    elif align == "right":
        x -= w
    lw = width or max(3.0, size * 0.14)
    for i, ch in enumerate(s):
        gx = x + i * size * 0.72
        for stroke in GLYPHS.get(ch, []):
            pts = [(gx + px * size * 0.58, y + py * size) for px, py in stroke]
            if len(pts) == 1:
                ellipse(pts[0][0], pts[0][1], lw / 2, lw / 2, rgb)
            else:
                polyline(pts, lw, rgb)
    return w


# --- scene ---------------------------------------------------------------
def draw():
    gradient(0, SIZE, NAVY_TOP, NAVY_BOT)
    # soft spotlight behind the culprit
    ellipse(660, 470, 430, 430, (38, 58, 102))
    ellipse(660, 470, 330, 330, (48, 72, 122))

    # monitor, glowing with the evidence
    rounded_rect(48, 78, 688, 548, 34, FRAME)
    gradient(108, 518, SCREEN_TOP, SCREEN_BOT, 78, 658)
    rounded_rect(78, 108, 658, 150, 18, SCREEN_TOP)
    ellipse(118, 129, 11, 11, RED)
    ellipse(152, 129, 11, 11, GOLD)
    ellipse(186, 129, 11, 11, (70, 200, 130))
    draw_text("asdfghjkl;", 108, 168, 56, TEAL_TEXT, 8)
    draw_text("qwertyuiop", 108, 240, 56, TEAL_TEXT, 8)
    draw_text("zxcvbnm,,,", 108, 312, 56, TEAL_TEXT, 8)
    # the twist: it already sent
    rounded_rect(92, 394, 384, 506, 14, WHITE)
    for i in range(4):
        rounded_rect(92 + i * 3, 394 + i * 3, 384 - i * 3, 506 - i * 3,
                     14, RED if i == 0 else WHITE)
    rounded_rect(104, 406, 372, 494, 10, WHITE)
    draw_text("EMAIL SENT", 238, 416, 38, RED, 7, align="center")
    draw_text("TO ALL!", 238, 458, 38, RED, 7, align="center")
    # monitor stand (mostly hidden by the suspect)
    polygon([(300, 548), (430, 548), (470, 640), (260, 640)], FRAME)

    # keyboard the cat is sitting on
    polygon([(30, 792), (994, 792), (1024, 1024), (0, 1024)], BOARD)
    polygon([(30, 792), (994, 792), (1002, 830), (22, 830)], (70, 84, 120))
    rows = [(842, 884, 66), (892, 938, 74), (946, 1002, 84)]
    letters = ["QWERTYUIOP", "ASDFGHJKL;", "ZXCVBNM,."]
    for r, (y0, y1, kw) in enumerate(rows):
        x = 52 + r * 26
        for ch in letters[r]:
            rounded_rect(x, y0 + 5, x + kw - 10, y1, 9, KEY_SHADOW)
            rounded_rect(x, y0, x + kw - 10, y1 - 5, 9, KEY)
            draw_text(ch, x + (kw - 10) / 2, y0 + 7, 26, INK, 4, align="center")
            x += kw
    # spacebar
    rounded_rect(300, 952, 640, 1006, 12, KEY_SHADOW)
    rounded_rect(300, 946, 640, 1000, 12, KEY)
    # the ENTER key, still being pressed
    rounded_rect(806, 838, 972, 962, 14, (150, 30, 34))
    rounded_rect(806, 830, 972, 954, 14, RED)
    draw_text("ENTER", 889, 912, 32, WHITE, 6, align="center")

    # tail curling over the keys, also guilty
    polyline([(520, 880), (400, 930), (280, 920), (210, 870)], 58, ORANGE)
    polyline([(300, 922), (272, 908)], 60, ORANGE_DARK)
    polyline([(392, 932), (366, 922)], 60, ORANGE_DARK)
    ellipse(205, 862, 40, 34, CREAM)

    # body, parked squarely on the keyboard
    ellipse(688, 742, 238, 222, ORANGE)
    ellipse(688, 790, 140, 150, CREAM)
    for sx, sy in [(478, 680), (470, 750), (898, 680), (906, 750)]:
        capsule(sx, sy, sx + (26 if sx < 688 else -26), sy + 44, 20, ORANGE_DARK)
    # feet on the keys
    ellipse(540, 936, 86, 44, ORANGE)
    ellipse(742, 966, 80, 40, ORANGE)
    for fx in (500, 540, 580, 706, 742, 778):
        capsule(fx, 918 if fx < 700 else 934, fx, 946 if fx < 700 else 962,
                7, ORANGE_DARK)

    # raised paw: the universal sign for "not me"
    capsule(520, 640, 452, 468, 74, ORANGE)
    ellipse(444, 432, 62, 70, ORANGE)
    ellipse(444, 452, 30, 26, PINK)
    for tx, ty in [(404, 392), (444, 378), (484, 392)]:
        ellipse(tx, ty, 15, 18, PINK)

    # other foreleg, paw still planted on ENTER
    capsule(824, 700, 884, 842, 78, ORANGE)
    ellipse(889, 866, 66, 46, ORANGE)
    for tx in (848, 889, 930):
        capsule(tx, 838, tx, 868, 7, ORANGE_DARK)
    ellipse(889, 884, 30, 18, PINK)

    # head
    # ears (one folded in embarrassment)
    polygon([(512, 372), (528, 196), (648, 292)], ORANGE)
    polygon([(536, 340), (546, 244), (612, 300)], PINK)
    polygon([(862, 372), (902, 238), (760, 272)], ORANGE)
    polygon([(838, 338), (862, 272), (788, 292)], PINK)
    ellipse(688, 448, 216, 192, ORANGE)
    ellipse(688, 548, 128, 92, CREAM)          # muzzle
    for sx in (620, 688, 756):                  # forehead stripes
        capsule(sx, 272, sx, 330, 20, ORANGE_DARK)
    capsule(492, 452, 548, 470, 18, ORANGE_DARK)
    capsule(884, 452, 828, 470, 18, ORANGE_DARK)

    # crooked halo of innocence
    ring(688, 196, 118, 34, 17, GOLD, rot=-0.16)
    ring(688, 196, 118, 34, 7, (255, 230, 150), rot=-0.16)

    # huge innocent eyes, looking anywhere but at the evidence
    ellipse(606, 448, 62, 76, WHITE)
    ellipse(772, 448, 62, 76, WHITE)
    ellipse(580, 424, 27, 38, INK)
    ellipse(746, 424, 27, 38, INK)
    ellipse(570, 410, 10, 13, WHITE)
    ellipse(736, 410, 10, 13, WHITE)
    # raised brows
    arc(606, 386, 56, 34, math.radians(195), math.radians(345), 11, ORANGE_DARK)
    arc(772, 386, 56, 34, math.radians(195), math.radians(345), 11, ORANGE_DARK)
    # nose and tiny shocked mouth
    polygon([(664, 528), (712, 528), (688, 556)], (232, 96, 120))
    ellipse(688, 592, 20, 26, (140, 52, 62))
    ellipse(688, 602, 12, 12, PINK)
    # blush and whiskers
    ellipse(540, 548, 42, 24, (250, 170, 150))
    ellipse(836, 548, 42, 24, (250, 170, 150))
    for wy, tilt in [(532, -16), (560, 0), (588, 16)]:
        capsule(560, wy, 442, wy + tilt, 6, WHITE)
        capsule(816, wy, 934, wy + tilt, 6, WHITE)
    # sweat drops: the denial is not holding
    for dx, dy in [(928, 330), (958, 430)]:
        polygon([(dx, dy - 34), (dx - 20, dy + 14), (dx + 20, dy + 14)], SWEAT)
        ellipse(dx, dy + 14, 20, 20, SWEAT)

    # speech bubble
    ellipse(830, 128, 182, 84, WHITE)
    polygon([(760, 182), (716, 252), (816, 196)], WHITE)
    draw_text("WHO, ME?", 830, 102, 50, INK, 8, align="center")


def encode_png():
    raw = bytearray()
    for y in range(SIZE):
        raw.append(0)
        for x in range(SIZE):
            r = g = b = 0
            for dy in range(SS):
                base = ((y * SS + dy) * W + x * SS) * 3
                for dx in range(SS):
                    i = base + dx * 3
                    r += buf[i]
                    g += buf[i + 1]
                    b += buf[i + 2]
            n = SS * SS
            raw += bytes((r // n, g // n, b // n))

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data
                + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    ihdr = struct.pack(">IIBBBBB", SIZE, SIZE, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
            + chunk(b"IEND", b""))


def main():
    draw()
    png = encode_png()
    if len(png) > 1_048_576:
        raise ValueError(f"entry.png too large: {len(png)} bytes")
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    staging = OUTPUT.with_suffix(".tmp")
    staging.write_bytes(png)
    os.replace(staging, OUTPUT)
    print(f"wrote {OUTPUT} ({len(png)} bytes, {SIZE}x{SIZE})")


if __name__ == "__main__":
    main()
