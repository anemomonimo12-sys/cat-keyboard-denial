#!/usr/bin/env python3
"""Deny Everything: The Cat on the Keyboard.

Pure-stdlib cartoon renderer: a huge orange cat sits ON the keyboard,
one paw still planted on the keys, the other raised in denial, while the
monitor behind it glows with the gibberish it just typed -- and the
resignation letter it accidentally sent. Drawn at 2x, box-downscaled to
1024x1024, written as a PNG with a hand-rolled encoder (zlib + struct).
"""
import math
import os
import struct
import zlib

SS = 2                      # supersample factor
W = H = 1024
CW = W * SS                 # canvas size while drawing
buf = bytearray(CW * CW * 3)


def C(hexstr):
    return tuple(int(hexstr[i:i + 2], 16) for i in (0, 2, 4))


# palette
WALL   = C("1d2b53")
WALL2  = C("16213f")
DESK   = C("7a4a2b")
DESK_D = C("5d3820")
MON    = C("22262e")
SCREEN = C("b8f1e8")
SCREEN_D = C("7fd8cf")
INK    = C("14323b")
RED    = C("e63946")
ORANGE = C("f49f45")
ORANGE_D = C("d97b26")
CREAM  = C("fff1d6")
PINK   = C("ff8fab")
WHITE  = C("ffffff")
BLACK  = C("1a1a22")
KEY    = C("e8ecf4")
KEY_D  = C("b9c2d4")
KB     = C("39415a")
KB_D   = C("2a3049")
YELLOW = C("ffd166")


def px(x, y, col):
    if 0 <= x < CW and 0 <= y < CW:
        i = (y * CW + x) * 3
        buf[i:i + 3] = bytes(col)


def span(y, x0, x1, col):
    """Fill a horizontal run on row y (canvas coords)."""
    if y < 0 or y >= CW:
        return
    x0 = max(0, x0); x1 = min(CW - 1, x1)
    if x1 < x0:
        return
    i = (y * CW + x0) * 3
    buf[i:i + (x1 - x0 + 1) * 3] = bytes(col) * (x1 - x0 + 1)


def rect(x, y, w, h, col):
    x, y, w, h = int(x * SS), int(y * SS), int(w * SS), int(h * SS)
    for yy in range(y, y + h):
        span(yy, x, x + w - 1, col)


def ellipse(cx, cy, rx, ry, col):
    cx, cy, rx, ry = cx * SS, cy * SS, rx * SS, ry * SS
    for yy in range(int(cy - ry), int(cy + ry) + 1):
        t = (yy - cy) / ry
        if abs(t) > 1:
            continue
        dx = rx * math.sqrt(1 - t * t)
        span(yy, int(cx - dx), int(cx + dx), col)


def poly(points, col):
    pts = [(x * SS, y * SS) for x, y in points]
    ys = [p[1] for p in pts]
    for yy in range(int(min(ys)), int(max(ys)) + 1):
        xs = []
        n = len(pts)
        for i in range(n):
            x1, y1 = pts[i]
            x2, y2 = pts[(i + 1) % n]
            if (y1 <= yy < y2) or (y2 <= yy < y1):
                xs.append(x1 + (yy - y1) * (x2 - x1) / (y2 - y1))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            span(yy, int(xs[i]), int(xs[i + 1]), col)


def line(x1, y1, x2, y2, w, col):
    """Thick line: quad plus round caps."""
    dx, dy = x2 - x1, y2 - y1
    ln = math.hypot(dx, dy) or 1
    nx, ny = -dy / ln * w / 2, dx / ln * w / 2
    poly([(x1 + nx, y1 + ny), (x2 + nx, y2 + ny),
          (x2 - nx, y2 - ny), (x1 - nx, y1 - ny)], col)
    ellipse(x1, y1, w / 2, w / 2, col)
    ellipse(x2, y2, w / 2, w / 2, col)


def arc(cx, cy, rx, ry, a0, a1, w, col):
    steps = 40
    prev = None
    for i in range(steps + 1):
        a = math.radians(a0 + (a1 - a0) * i / steps)
        p = (cx + rx * math.cos(a), cy + ry * math.sin(a))
        if prev:
            line(prev[0], prev[1], p[0], p[1], w, col)
        prev = p


# ---- tiny 5x7 bitmap font (only what the screen needs) ----
FONT = {
    'A': "01110 10001 10001 11111 10001 10001 10001",
    'B': "11110 10001 10001 11110 10001 10001 11110",
    'C': "01110 10001 10000 10000 10000 10001 01110",
    'D': "11100 10010 10001 10001 10001 10010 11100",
    'E': "11111 10000 10000 11110 10000 10000 11111",
    'F': "11111 10000 10000 11110 10000 10000 10000",
    'G': "01110 10001 10000 10111 10001 10001 01111",
    'H': "10001 10001 10001 11111 10001 10001 10001",
    'I': "01110 00100 00100 00100 00100 00100 01110",
    'J': "00111 00010 00010 00010 00010 10010 01100",
    'K': "10001 10010 10100 11000 10100 10010 10001",
    'L': "10000 10000 10000 10000 10000 10000 11111",
    'M': "10001 11011 10101 10101 10001 10001 10001",
    'N': "10001 11001 10101 10011 10001 10001 10001",
    'O': "01110 10001 10001 10001 10001 10001 01110",
    'P': "11110 10001 10001 11110 10000 10000 10000",
    'Q': "01110 10001 10001 10001 10101 10010 01101",
    'R': "11110 10001 10001 11110 10100 10010 10001",
    'S': "01111 10000 10000 01110 00001 00001 11110",
    'T': "11111 00100 00100 00100 00100 00100 00100",
    'U': "10001 10001 10001 10001 10001 10001 01110",
    'V': "10001 10001 10001 10001 10001 01010 00100",
    'W': "10001 10001 10001 10101 10101 10101 01010",
    'X': "10001 01010 00100 00100 00100 01010 10001",
    'Y': "10001 01010 00100 00100 00100 00100 00100",
    'Z': "11111 00001 00010 00100 01000 10000 11111",
    ':': "00000 00100 00100 00000 00100 00100 00000",
    ';': "00000 00100 00100 00000 00100 00100 01000",
    '!': "00100 00100 00100 00100 00100 00000 00100",
    '.': "00000 00000 00000 00000 00000 00000 00100",
    "'": "00100 00100 01000 00000 00000 00000 00000",
    ' ': "00000 00000 00000 00000 00000 00000 00000",
}


def text(x, y, s, scale, col):
    cx = x
    for ch in s.upper():
        glyph = FONT.get(ch, FONT[' ']).split()
        for gy, row in enumerate(glyph):
            for gx, bit in enumerate(row):
                if bit == '1':
                    rect(cx + gx * scale, y + gy * scale, scale, scale, col)
        cx += 6 * scale
    return cx


def text_w(s, scale):
    return len(s) * 6 * scale - scale


# ================= scene =================
def draw():
    # wall + desk
    rect(0, 0, W, H, WALL)
    for i in range(9):  # soft wall stripes
        rect(i * 128, 0, 64, 760, WALL2)
    rect(0, 748, W, H - 748, DESK)
    rect(0, 748, W, 14, DESK_D)

    # ---- monitor (behind cat, top) ----
    rect(56, 44, 912, 512, MON)                    # bezel
    rect(84, 72, 856, 440, SCREEN)                 # screen glow
    rect(84, 72, 856, 52, SCREEN_D)                # title bar
    ellipse(122, 98, 13, 13, RED)
    ellipse(162, 98, 13, 13, YELLOW)
    ellipse(202, 98, 13, 13, C("2ec4b6"))
    text(250, 84, "MAIL", 4, INK)
    # the crime, in big type (kept clear of the cat's head, right side)
    text(120, 150, "TO: BOSS", 7, INK)
    text(120, 222, "I QUIT!!", 11, RED)
    text(118, 330, "ASDFGHJK;;", 7, INK)
    text(118, 396, "QWERTYUIOP", 6, INK)
    text(118, 456, "ZZZZZZZZZ", 7, INK)
    # SENT stamp, tilted, top-right of screen; text sized to fit inside
    poly([(692, 148), (930, 114), (942, 200), (704, 234)], WHITE)
    poly([(700, 156), (922, 124), (932, 192), (712, 224)], RED)
    text(754, 156, "SENT!", 6, WHITE)
    # monitor stand, tucked behind the cat (no stray bar by the cheek)
    rect(470, 556, 90, 60, MON)

    # ---- keyboard (bottom, cat sits on it) ----
    poly([(70, 800), (954, 800), (1006, 1006), (18, 1006)], KB_D)
    poly([(70, 800), (954, 800), (1006, 1006), (18, 1006)], KB)
    # key rows in fake perspective
    rows = [(816, 34, 58), (862, 40, 64), (916, 48, 72)]
    letters = ["QWERTYUIOP", "ASDFGHJKL;", "ZXCVBNM,.!"]
    for r, (ry, kh, kw) in enumerate(rows):
        x = 512 - (len(letters[r]) * (kw + 10)) / 2 + r * 26
        for ch in letters[r]:
            rect(x, ry, kw, kh, KEY_D)
            rect(x, ry, kw, kh - 7, KEY)
            text(x + kw / 2 - 10, ry + kh / 2 - 14, ch, 4, INK)
            x += kw + 10
    # spacebar
    rect(330, 972, 364, 30, KEY_D)
    rect(330, 972, 364, 24, KEY)

    # ---- cat body sitting on the keyboard ----
    ellipse(640, 800, 235, 215, ORANGE)            # haunches/body
    ellipse(640, 838, 150, 150, CREAM)             # belly
    # tail curling out low-left along the desk edge, ending behind the
    # body (never poking a stray cap onto the belly)
    arc(400, 920, 205, 80, 150, 282, 50, ORANGE)
    for a in (185, 225, 262):
        t = math.radians(a)
        ellipse(400 + 205 * math.cos(t), 920 + 80 * math.sin(t), 16, 28, ORANGE_D)
    ellipse(232, 862, 32, 28, CREAM)               # tail tip

    # the big red ENTER key the paw is mashing -- that is what sent it;
    # label sits on the key's front strip, below the paw, so it reads
    rect(296, 848, 216, 118, C("8f1d2c"))
    rect(296, 848, 216, 104, RED)
    text(338, 924, "ENTER", 5, WHITE)

    # planted front leg -> paw pressed flat on ENTER (left)
    line(530, 714, 420, 848, 96, ORANGE)
    ellipse(404, 868, 86, 48, ORANGE)              # paw on the key
    for dx in (-58, -20, 20, 58):                  # toe beans squished out
        ellipse(404 + dx, 906, 18, 14, PINK)
    # motion lines + flying keycaps around the planted paw
    for (x1, y1, x2, y2) in [(286, 800, 234, 772), (300, 762, 262, 726)]:
        line(x1, y1, x2, y2, 12, YELLOW)
    for (kx, ky, ch, ang) in [(238, 742, 'Q', -18), (150, 700, '!', 14),
                              (140, 826, 'Z', 10)]:
        rect(kx - 30, ky - 30, 60, 60, KEY_D)
        rect(kx - 30, ky - 30, 60, 52, KEY)
        text(kx - 10, ky - 14, ch, 4, INK)

    # raised denial paw (right, palm out by the face); dark rim so the
    # orange paw reads against the orange head behind it
    line(788, 726, 892, 560, 100, ORANGE_D)
    line(788, 726, 892, 560, 84, ORANGE)
    ellipse(902, 512, 74, 84, ORANGE_D)
    ellipse(902, 512, 66, 76, ORANGE)
    ellipse(902, 528, 34, 40, PINK)                # main pad
    for dx, dy in [(-44, -52), (-15, -66), (15, -66), (44, -52)]:
        ellipse(902 + dx, 512 + dy, 15, 19, PINK)  # toe beans

    # ---- head: huge, turned to camera, innocent denial ----
    # ears (one flattened in guilt)
    poly([(470, 470), (452, 300), (612, 392)], ORANGE)       # left ear up
    poly([(492, 440), (482, 348), (578, 402)], PINK)
    poly([(806, 470), (880, 372), (676, 392)], ORANGE)       # right ear flattened
    poly([(786, 442), (838, 396), (706, 404)], PINK)
    ellipse(640, 520, 218, 196, ORANGE)            # head
    # forehead stripes
    for dx in (-72, 0, 72):
        line(640 + dx, 340, 640 + dx * 0.8, 402, 20, ORANGE_D)
    ellipse(640, 612, 128, 92, CREAM)              # muzzle
    # wide innocent eyes, pupils side-glancing at the screen (left)
    for ex in (556, 724):
        ellipse(ex, 512, 52, 62, WHITE)
        ellipse(ex - 22, 522, 24, 34, BLACK)       # pupil glancing left
        ellipse(ex - 30, 506, 9, 12, WHITE)        # sparkle
    # raised worried brows
    arc(556, 470, 58, 34, 200, 335, 13, ORANGE_D)
    arc(724, 470, 58, 34, 205, 340, 13, ORANGE_D)
    # nose + tiny "o" mouth of denial
    poly([(618, 584), (662, 584), (640, 608)], PINK)
    ellipse(640, 650, 21, 27, BLACK)
    ellipse(640, 660, 12, 13, C("b23a48"))
    # blush + whiskers
    ellipse(478, 600, 36, 20, PINK)
    ellipse(802, 600, 36, 20, PINK)
    for (x1, y1, x2, y2) in [(520, 596, 396, 572), (520, 622, 400, 628),
                             (760, 596, 884, 572), (760, 622, 880, 628)]:
        line(x1, y1, x2, y2, 7, WHITE)
    # sweat drop of the caught
    poly([(452, 372), (424, 432), (480, 432)], C("6ecbff"))
    ellipse(452, 432, 28, 26, C("6ecbff"))


def write_png(path):
    # box-downscale 2x -> 1024
    raw = bytearray()
    for y in range(H):
        raw.append(0)  # filter: none
        row0 = (2 * y) * CW * 3
        row1 = (2 * y + 1) * CW * 3
        for x in range(W):
            i0 = row0 + 2 * x * 3
            i1 = row1 + 2 * x * 3
            for ch in range(3):
                raw.append((buf[i0 + ch] + buf[i0 + 3 + ch] +
                            buf[i1 + ch] + buf[i1 + 3 + ch]) // 4)

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


def main():
    draw()
    try:
        os.makedirs("/output", exist_ok=True)
        out = "/output/entry.png"
        n = write_png(out)
    except OSError:
        out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "entry.png")
        n = write_png(out)
    print(f"wrote {out}: {W}x{H}, {n} bytes")


if __name__ == "__main__":
    main()
