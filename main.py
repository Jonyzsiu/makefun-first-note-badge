#!/usr/bin/env python3
"""Detail Passport page for the FIRST NOTE badge.

Writes /output/entry.png (1024x1024, PNG, deterministic).

Pure standard library: no network, no randomness, no clock, no external
fonts or files.  The bitmap font below was rasterised at build time from
DejaVu Sans Bold (a freely licensed system font) and is embedded as
base64-packed 1-bit rows, so every run on any machine produces
byte-identical output.  The PNG encoder is hand-written on top of zlib
with a fixed compression level and no ancillary chunks.
"""

import base64
import os
import struct
import zlib

# ---------------------------------------------------------------- font data
# FONT maps a character to (width, base64): each CELL_H row packs
# ceil(width/8) bytes, big-endian, bit (width-1-x) set means pixel x is on.
CELL_H = 41
FONT = {
    'A': (26, 'AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAB/gAAAf8AAAP/AAAD/wAAA/+AAAf/gAAH/4AAB+/AAA/PwAAPz8AAH8fgAB+H4AAfh/AAP4PwAD8D8AA/A/gAf//4AH//+AB///wA///8AP///AH8AP4B/AB+AfgAfwP4AD8AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA='),
    'B': (21, 'AAAAAAAAAAAAAAAAAAAAAAAAAAAAH//AH//wH//4H//8H8H8H8D8H8D8H8D8H8D8H8H8H//4H//wH//4H//8H8H+H8B+H8B+H8B/H8B+H8B+H8H+H//+H//8H//4H//AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA'),
    'C': (21, 'AAAAAAAAAAAAAAAAAAAAAAAAAAAAAA/wAH/+Af//A///B///B/wPD/ABD+AAH8AAH8AAH8AAH4AAH4AAH4AAH8AAH8AAH8AAD+AAD/ABB/wPB///A///Af//AH/+AA/wAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA'),
    'D': (23, 'AAAAAAAAAAAAAAAAAAAAAAAAAAAAf/4Af//Af//wf//4f//8fwf+fwH+fwD/fwB/fwB/fwA/fwA/fwA/fwA/fwA/fwB/fwB/fwD/fwH+fwf+f//8f//4f//wf//Af/4AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA'),
    'E': (18, 'AAAAAAAAAAAAAAAAAAAAAAAAAAAAA//+A//+A//+A//+A//+A/gAA/gAA/gAA/gAA//+A//+A//+A//+A//+A/gAA/gAA/gAA/gAA/gAA/gAA///A///A///A///A///AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA'),
    'F': (17, 'AAAAAAAAAAAAAAAAAAAAAAAAAAAAAf//Af//Af//Af//Af//AfwAAfwAAfwAAfwAAf//Af//Af//Af//Af//AfwAAfwAAfwAAfwAAfwAAfwAAfwAAfwAAfwAAfwAAfwAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA'),
    'G': (23, 'AAAAAAAAAAAAAAAAAAAAAAAAAAAAAD/gAf/8A//+D//+H//+H/AeP8ACP4AAfwAAfwAAfwAAfgP/fgP/fgP/fgP/fwA/fwA/P4A/P8A/H/A/H///D///B///Af/8AD/gAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA'),
    'H': (22, 'AAAAAAAAAAAAAAAAAAAAAAAAAAAAP4A/P4A/P4A/P4A/P4A/P4A/P4A/P4A/P4A/P///P///P///P///P///P4A/P4A/P4A/P4A/P4A/P4A/P4A/P4A/P4A/P4A/P4A/AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA'),
    'I': (7, 'AAAAAAAAAH9/f39/f39/f39/f39/f39/f39/f39/f38AAAAAAAAAAAA='),
    'J': (10, 'AAAAAAAAAAAAAAAAAAAAfwB/AH8AfwB/AH8AfwB/AH8AfwB/AH8AfwB/AH8AfwB/AH8AfwB/AH4AfgD+Af4D/gP8A/gD8AOAAAAAAA=='),
    'K': (24, 'AAAAAAAAAAAAAAAAAAAAAAAAAAAA/gH+/gP8/gf4/g/w/h/g/j/A/n+A/v8A//4A//wA//gA//AA//AA//gA//wA//4A/v8A/n+A/j/A/h/g/g/w/gf4/gP8/gH+/gD/AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA'),
    'L': (18, 'AAAAAAAAAAAAAAAAAAAAAAAAAAAAA/gAA/gAA/gAA/gAA/gAA/gAA/gAA/gAA/gAA/gAA/gAA/gAA/gAA/gAA/gAA/gAA/gAA/gAA/gAA/gAA///A///A///A///A///AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA'),
    'M': (28, 'AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA/wAf8P+AH/D/gB/w/8A/8P/AP/D/4H/w/+B/8P/g//D98Pvw/fDz8Pz58/D8+fPw/H/j8Px/4/D8P8Pw/D/D8Pw/g/D8H4Pw/B+D8PwPA/D8AAPw/AAD8PwAA/D8AAPw/AAD8AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA='),
    'N': (22, 'AAAAAAAAAAAAAAAAAAAAAAAAAAAAP8A/P8A/P+A/P+A/P/A/P/A/P/g/P/g/P/w/P3w/Pz4/Pz4/Px8/Px8/Pw+/Pw+/Pwf/Pwf/PwP/PwP/PwH/PwH/PwD/PwD/PwB/AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA'),
    'O': (25, 'AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAB/gAAB//AAB//8AA///gAf//8AP+D/AD+AP4B/gD+AfwAfwH8AH8B+AB/AfgAPwH4AD8B+AA/AfgAfwH8AH8B/AB/Af4A/gD+AP4A/4P8AH///AA///gAH//wAAf/wAAB/gAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA='),
    'P': (20, 'AAAAAAAAAAAAAAAAAAAAAAAAAAAAD//gD//4D//8D//+D///D+D/D+A/D+A/D+A/D+A/D+D/D///D//+D//8D//4D//gD+AAD+AAD+AAD+AAD+AAD+AAD+AAD+AAD+AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA'),
    'Q': (25, 'AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAB/gAAB//AAB//8AA///gAf//8AP+D/AD+AP4B/gD+AfwAfwH8AH8B+AB/AfgAPwH4AD8B+AA/AfgAfwH8AH8B/AB/Af4A/gD+AP4A/4P8AH///AA///gAH//wAAf/wAAB/8AAAAfgAAAH4AAAA/AAAAH4AAAA/AAAAAAAAAAAAAAAAAAAAAA='),
    'R': (22, 'AAAAAAAAAAAAAAAAAAAAAAAAAAAAP/8AP//gP//wP//4P//4P4P4P4H4P4H4P4H4P4P4P//wP//gP/+AP//AP//gP4/wP4P4P4P4P4H4P4H8P4D8P4D+P4B+P4B/P4B/AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA'),
    'S': (20, 'AAAAAAAAAAAAAAAAAAAAAAAAAAAAAD/gAf/8A//8B//8B//8B/A8D8AED8AAB+AAB/gAB//AA//4Af/8AD/+AAP/AAB/AAA/BAA/BgA/B8D/B//+B//+B//8A//4AH/AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA'),
    'T': (23, 'AAAAAAAAAAAAAAAAAAAAAAAAAAAAf///f///f///f///f///AH8AAH8AAH8AAH8AAH8AAH8AAH8AAH8AAH8AAH8AAH8AAH8AAH8AAH8AAH8AAH8AAH8AAH8AAH8AAH8AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA'),
    'U': (21, 'AAAAAAAAAAAAAAAAAAAAAAAAAAAAH8A/H8A/H8A/H8A/H8A/H8A/H8A/H8A/H8A/H8A/H8A/H8A/H8A/H8A/H8A/H8A/H8A/H8A/D8B/D/D/D//+B//+A//8Af/wAD/AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA'),
    'V': (26, 'AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAP4AD8B+AB/AfgAfgH8AP4A/AD8AP4A/AB+AfwAfgH4AH8B+AA/A/gAPwPwAD+D8AAfh/AAH4fgAB/H4AAPz8AAD8/AAAfvwAAH/4AAB/+AAAP/gAAD/wAAA/8AAAH/AAAB/gAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA='),
    'W': (35, 'AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAH4A/APwfgH8A/A/AfwD8D8B/gPwPwH+B+A/A/4H4B+D/gfgH4PfB+Afg98PwB+Hzw/AH8fPD8APx4+PwA/Hj5/AD8eHn4AP74efgAfvh5+AB+8H/4AH/wf/AAf/A/8AA/8D/wAD/gP/AAP+A/4AA/4B/gAB/gH+AAH8Af4AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA=='),
    'X': (24, 'AAAAAAAAAAAAAAAAAAAAAAAAAAAA/gB/fwD+PwD+P4H8H8P4D8PwD+fwB//gA//AA//AAf+AAP8AAP8AAf+AAf+AA//AB//gB+fgD+fwH8P4H4H8P4H8fwD+fgB//gA/AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA'),
    'Y': (25, 'AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAH8AH8A/gD+AP4B/AB/AfwAP4P4AD+H8AAfx/AAD8/gAA//wAAH/8AAA/+AAAP/AAAB/wAAAf4AAAD+AAAA/gAAAP4AAAD+AAAA/gAAAP4AAAD+AAAA/gAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA='),
    'Z': (21, 'AAAAAAAAAAAAAAAAAAAAAAAAAAAAH///H///H///H///H//+AAH8AAH8AAP4AAfwAA/gAB/AAD+AAD+AAD+AAH8AAP4AAfwAA/gAA/gAB/AAD+AAH///H///H///H///H///AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA'),
    'a': (18, 'AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAD/gAf/4Af/8Af/+AcB/AQA/AAA/AD//AP//Af//A///A/g/A/A/A/A/A/D/A///Af//Af+/AH4/AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA'),
    'b': (20, 'AAAAAAAAAAAAAAAAAAAAAAAAD8AAD8AAD8AAD8AAD8AAD8AAD8AAD8fgD9/wD//4D//8D/D+D+B+D8B+D8B/D8A/D8A/D8A/D8B/D8B+D+B+D/D+D//8D//4D9/wD8fgAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA'),
    'c': (17, 'AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAP8AA//AD//AH//AH8HAP4BAPwAAPwAAPwAAfwAAPwAAPwAAPwAAP4BAH8HAH//AD//AA//AAP8AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA'),
    'd': (19, 'AAAAAAAAAAAAAAAAAAAAAAAAAAA/AAA/AAA/AAA/AAA/AAA/AAA/AD4/AP+/Af//A///A/j/B/A/B+A/B+A/B+A/B+A/B+A/B+A/B+A/B+A/B/A/A/j/A///Af//AP+/AD4/AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA'),
    'e': (20, 'AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAB/AAH/wAf/8A//+A/h+B+A/B+A/B///B///D///B///B+AAB+AAB/ACA/gfA///Af//AH//AB/4AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA'),
    'f': (14, 'AAAAAAAAAAAAAAAAAP8D/wf/B/8H4AfgB+A//z//P/8//wfgB+AH4AfgB+AH4AfgB+AH4AfgB+AH4AfgB+AH4AAAAAAAAAAAAAAAAAAAAAAAAA=='),
    'g': (19, 'AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAD4/AP+/Af//A///A/j/B/B/B+A/B+A/B+A/B+A/B+A/B+A/B+A/B+A/B/B/A/j/A///Af//AP+/AD4/AAA/AQB/AcD+Af/+Af/8Af/wAH/AAAAAAAAA'),
    'h': (19, 'AAAAAAAAAAAAAAAAAAAAAAAAB+AAB+AAB+AAB+AAB+AAB+AAB+AAB+PwB+/4B//8B//+B//+B/j+B/B+B+B/B+A/B+A/B+A/B+A/B+A/B+A/B+A/B+A/B+A/B+A/B+A/B+A/AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA'),
    'i': (6, 'AAAAAAAAPz8/Pz8AAD8/Pz8/Pz8/Pz8/Pz8/Pz8/Pz8AAAAAAAAAAAA='),
    'j': (9, 'AAAAAAAAAAAAAAAAAD8APwA/AD8APwAAAAAAPwA/AD8APwA/AD8APwA/AD8APwA/AD8APwA/AD8APwA/AD8APwA/AD8AfgH+AfwB+AHwAAAAAA=='),
    'k': (20, 'AAAAAAAAAAAAAAAAAAAAAAAAD8AAD8AAD8AAD8AAD8AAD8AAD8AAD8D+D8H8D8P4D8fwD8/gD9/AD/+AD/8AD/4AD/4AD/8AD/+AD9/AD8/gD8fwD8P4D8H8D8D+D8B/AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA'),
    'l': (6, 'AAAAAAAAPz8/Pz8/Pz8/Pz8/Pz8/Pz8/Pz8/Pz8/Pz8AAAAAAAAAAAA='),
    'm': (30, 'AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAD8fAfA/f4f4P//P/D////4////+P8f8fj+H+D8/A/A/PwPwPz8D8D8/A/A/PwPwPz8D8D8/A/A/PwPwPz8D8D8/A/A/PwPwPz8D8D8AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA='),
    'n': (19, 'AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAB+PwB+/4B//8B//+B//+B/j+B/B+B+B/B+A/B+A/B+A/B+A/B+A/B+A/B+A/B+A/B+A/B+A/B+A/AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA'),
    'o': (21, 'AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAD+AAP/wA//4B//8B/D+D+B+D8B+D8A/D8A/H8A/D8A/D8A/D8B+D+B+B/D+B//8A//4AP/wAD+AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA'),
    'p': (20, 'AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAD8fgD9/wD//4D//8D/D+D+B+D8B+D8B/D8A/D8A/D8A/D8B/D8B+D+B+D/D+D//8D//4D9/wD8fgD8AAD8AAD8AAD8AAD8AAD8AAAAAAAAAA'),
    'q': (19, 'AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAD4/AP+/Af//A///A/j/B/A/B+A/B+A/B+A/B+A/B+A/B+A/B+A/B/A/A/j/A///Af//AP+/AD4/AAA/AAA/AAA/AAA/AAA/AAA/AAA/AAAAAAAA'),
    'r': (14, 'AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA/Hz8/P38//z//P8E/gD8APwA/AD8APwA/AD8APwA/AD8APwA/AAAAAAAAAAAAAAAAAAAAAAAAAA=='),
    's': (17, 'AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAB/wAH/8AP/8Af/8AfgcAfAEAfAAAf4AAP/wAP/8AD/+AAD+AAA/AQA/AeB+Af/+Af/+Af/8AD/gAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA'),
    't': (15, 'AAAAAAAAAAAAAAAAAAAAAA/AD8APwA/AD8B//3//f/9//w/AD8APwA/AD8APwA/AD8APwA/AB+AH/wf/A/8A/wAAAAAAAAAAAAAAAAAAAAAAAA=='),
    'u': (18, 'AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA/A/A/A/A/A/A/A/A/A/A/A/A/A/A/A/A/A/A/A/A/A/A/A/A/B/A/j/A///Af//Af//AP+/AD4/AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA'),
    'v': (20, 'AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAD8AfD8A/D8A/B+B+B+B+A+B+A/D8A/D8AfD4Afn4APn4AP3wAP/wAH/gAH/gAH/gAD/AAD/AAB/AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA'),
    'w': (29, 'AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAB+B8D8Pgfg/D8H4Pw/D+D4Pw/h+B8P8fgfj/H4H57x8B+e8/APnnPwD5578A/8e+AP/H/gB/w/4Af8P8AH+D/AB/g/wAP4P8AD+B+AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA='),
    'x': (20, 'AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAD8B/B+B+A/D8A/n8Afn4AP/wAH/gAH/gAD/AAD/AAD/AAH/gAP/wAf/wAfn4A/D8B/D+B+B+D8A/AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA'),
    'y': (20, 'AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAD8A/D8A/D8A/B+B+B+B+A+B8A/D8AfD8Afj4Afn4APn4AP3wAH/wAH/gAD/gAD/gAD/AAB/AAB+AAA+AAB+AAD8AA/8AA/4AA/wAA/gAAAAAAAAA'),
    'z': (16, 'AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAD//////////wB/AP4B/AP4B/AP4B/gP8A/gH8A/gD//////////wAAAAAAAAAAAAAAAAAAAAAAAA=='),
    '0': (20, 'AAAAAAAAAAAAAAAAAAAAAAAAAAAAAB+AAP/gAf/4A//8B/D8B+B+B+B+D8B+D8B/D8A/D8A/D8A/D8A/D8A/D8A/D8A/D8B/D8B+B+B+B+D+B/D8A//8Af/4AP/gAB+AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA'),
    '1': (17, 'AAAAAAAAAAAAAAAAAAAAAAAAAAAAAD/gAf/gAf/gAf/gAf/gAcfgAAfgAAfgAAfgAAfgAAfgAAfgAAfgAAfgAAfgAAfgAAfgAAfgAAfgAAfgAAfgAf//Af//Af//Af//Af//AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA'),
    '2': (18, 'AAAAAAAAAAAAAAAAAAAAAAAAAAAAAH/AA//wA//8A//+A8H+AgD+AAB+AAB/AAB+AAB+AAD+AAH8AAP4AAfwAA/gAB/AAD+AAP8AAfwAA/gAA///A///A///A///A///AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA'),
    '3': (19, 'AAAAAAAAAAAAAAAAAAAAAAAAAAAAA//AA//4A//8A//+AwH+AAD+AAB+AAB+AAB+AAD+AAH8AD/4AD/wAD/4AD/+AAD+AAB/AAB/AAB/BAB/B4D+B//+B//8B//4AP/AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA'),
    '4': (20, 'AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAf4AA/4AA/4AB/4AB/4AD/4AH34AHn4APH4AfH4AeH4A8H4B8H4B4H4D4H4DwH4D///D///D///D///D///AAH4AAH4AAH4AAH4AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA'),
    '5': (18, 'AAAAAAAAAAAAAAAAAAAAAAAAAAAAAf/8Af/8Af/8Af/8Af/8AfAAAfAAAfAAAf/AAf/4Af/8Af/+AYH+AAB/AAB/AAA/AAA/AAA/AAB/AgB/A8H+A//+A//8A//wAP/AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA'),
    '6': (20, 'AAAAAAAAAAAAAAAAAAAAAAAAAAAAAA/8AD/8AP/8Af/8A/wMA/AAB+AAB+AAB8/gD//4D//8D//+D/j+D/B+D+B/D+A/D+A/B+A/B+B/B/B+A/j+Af/8Af/4AH/wAB/AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA'),
    '7': (19, 'AAAAAAAAAAAAAAAAAAAAAAAAAAAAB///B///B///B///B///AAB+AAB+AAD8AAD8AAH4AAH4AAPwAAPwAAfgAAfgAA/gAA/AAB/AAB+AAB+AAD8AAD8AAH4AAH4AAP4AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA'),
    '8': (20, 'AAAAAAAAAAAAAAAAAAAAAAAAAAAAAD/AAf/wA//8B//8B/D+B+B+B+B+B+B+B+B+A/D8A//4AP/gAP/wA//8B/D+B+B+D8B+D8B/D8B+D+B+B/D+B//+A//8Af/4AH/AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA'),
    '9': (19, 'AAAAAAAAAAAAAAAAAAAAAAAAAAAAAB/AAH/wAf/4A//8A/D+B/B+B+B/B+A/B+A/B+A/B+A/B+B/B/B/A/D/A///Af//AP//AD8/AAA/AAB+AAB+AwH8A//4A//wA//gA/8AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA'),
    ':': (6, 'AAAAAAAAAAAAAAAAAD8/Pz8/PwAAAAAAAAA/Pz8/Pz8AAAAAAAAAAAA='),
    '.': (6, 'AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA/Pz8/Pz8AAAAAAAAAAAA='),
    '-': (10, 'AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAD/wP/A/8D/wP/AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA=='),
}


def _decode_rows(width, blob):
    raw = base64.b64decode(blob)
    nbytes = (width + 7) // 8
    rows = []
    for i in range(CELL_H):
        rows.append(int.from_bytes(raw[i * nbytes:(i + 1) * nbytes], "big"))
    return rows


# Decoded once at import: char -> (width, [CELL_H bitmask rows]).
ROWS = {ch: (w, _decode_rows(w, blob)) for ch, (w, blob) in FONT.items()}

# ------------------------------------------------------------------- canvas
W = 1024
H = 1024

PAPER = (247, 242, 232)
CREAM = (252, 248, 238)
INK = (22, 22, 22)
NAVY = (18, 49, 78)
GOLD = (176, 122, 0)
WHITE = (255, 255, 255)
GREY = (96, 90, 80)
FAINT = (205, 198, 184)


class Canvas:
    def __init__(self, w, h, bg):
        self.w = w
        self.h = h
        self.px = bytearray(w * h * 3)
        self.fill_rect(0, 0, w, h, bg)

    def set(self, x, y, c):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.px[i] = c[0]
            self.px[i + 1] = c[1]
            self.px[i + 2] = c[2]

    def fill_rect(self, x, y, w, h, c):
        x0 = max(0, x)
        y0 = max(0, y)
        x1 = min(self.w, x + w)
        y1 = min(self.h, y + h)
        for yy in range(y0, y1):
            base = (yy * self.w + x0) * 3
            for xx in range(x0, x1):
                i = base + (xx - x0) * 3
                self.px[i] = c[0]
                self.px[i + 1] = c[1]
                self.px[i + 2] = c[2]

    def hline(self, x0, x1, y, c):
        if x1 < x0:
            x0, x1 = x1, x0
        self.fill_rect(x0, y, x1 - x0 + 1, 1, c)

    def line(self, x0, y0, x1, y1, c, thick=1):
        dx = x1 - x0
        dy = y1 - y0
        steps = max(abs(dx), abs(dy), 1)
        r = thick // 2
        for s in range(steps + 1):
            x = x0 + dx * s // steps
            y = y0 + dy * s // steps
            self.fill_rect(x - r, y - r, thick, thick, c)

    def circle(self, cx, cy, rad, c):
        for dy in range(-rad, rad + 1):
            dx = int((rad * rad - dy * dy) ** 0.5)
            self.hline(cx - dx, cx + dx, cy + dy, c)

    def ring(self, cx, cy, r_out, r_in, c):
        for dy in range(-r_out, r_out + 1):
            dx_o = int((r_out * r_out - dy * dy) ** 0.5)
            if abs(dy) < r_in:
                dx_i = int((r_in * r_in - dy * dy) ** 0.5)
                self.hline(cx - dx_o, cx - dx_i - 1, cy + dy, c)
                self.hline(cx + dx_i + 1, cx + dx_o, cy + dy, c)
            else:
                self.hline(cx - dx_o, cx + dx_o, cy + dy, c)

    def ellipse(self, cx, cy, rx, ry, c):
        for dy in range(-ry, ry + 1):
            dx = int(rx * (1.0 - (dy * dy) / float(ry * ry)) ** 0.5)
            self.hline(cx - dx, cx + dx, cy + dy, c)

    def poly(self, pts, c):
        ys = [p[1] for p in pts]
        for y in range(min(ys), max(ys) + 1):
            xs = []
            n = len(pts)
            for i in range(n):
                x0, y0 = pts[i]
                x1, y1 = pts[(i + 1) % n]
                if (y0 <= y < y1) or (y1 <= y < y0):
                    xs.append(x0 + (y - y0) * (x1 - x0) / float(y1 - y0))
            xs.sort()
            for k in range(0, len(xs) - 1, 2):
                self.hline(int(xs[k]), int(xs[k + 1]), y, c)


# --------------------------------------------------------------------- text
def text_width(text, scale, tracking=2):
    total = 0.0
    for ch in text:
        if ch == " ":
            total += 12 * scale + tracking
        elif ch in ROWS:
            total += ROWS[ch][0] * scale + tracking
    return total - tracking if total else 0.0


def draw_text(cv, x, y, text, scale, color, tracking=2):
    cx = float(x)
    out_h = int(CELL_H * scale)
    for ch in text:
        if ch == " ":
            cx += 12 * scale + tracking
            continue
        entry = ROWS.get(ch)
        if entry is None:
            cx += 12 * scale + tracking
            continue
        gw, rows = entry
        out_w = int(gw * scale)
        for oy in range(out_h):
            sy = int(oy / scale)
            if sy >= CELL_H:
                continue
            bits = rows[sy]
            if not bits:
                continue
            for ox in range(out_w):
                sx = int(ox / scale)
                if bits & (1 << (gw - 1 - sx)):
                    cv.set(int(cx) + ox, y + oy, color)
        cx += gw * scale + tracking
    return cx


def draw_centered(cv, y, text, scale, color, tracking=2, max_w=None):
    if max_w is not None:
        w = text_width(text, scale, tracking)
        if w > max_w:
            scale = scale * max_w / w
            w = max_w
    else:
        w = text_width(text, scale, tracking)
    draw_text(cv, int((W - w) / 2), y, text, scale, color, tracking)


def draw_field(cv, x, y, label, value, scale, max_w):
    """One detail row: navy label, ink value, shrunk to fit max_w."""
    lw = text_width(label, scale)
    gap = 14
    vw = text_width(value, scale)
    sc = scale
    if lw + gap + vw > max_w:
        sc = scale * (max_w - lw - gap) / vw
    draw_text(cv, x, y, label, scale, NAVY, tracking=2)
    draw_text(cv, int(x + lw + gap), y, value, sc, INK, tracking=2)


# --------------------------------------------------------------------- note
def draw_eighth_note(cv, hx, hy, color, flag_color):
    """One large eighth note: tilted head, tall stem, gold flag.

    Head centre (hx, hy); stem rises from the head's right edge.
    """
    cv.ellipse(hx, hy, 36, 25, color)
    cv.fill_rect(hx + 24, hy - 118, 10, 122, color)
    cv.poly([(hx + 34, hy - 118), (hx + 108, hy - 64),
             (hx + 94, hy - 40), (hx + 34, hy - 92)], flag_color)


# ------------------------------------------------------------------- layout
def build_image():
    cv = Canvas(W, H, PAPER)
    # Outer frame: navy band + thin gold inner line.
    cv.fill_rect(0, 0, W, 10, NAVY)
    cv.fill_rect(0, H - 10, W, 10, NAVY)
    cv.fill_rect(0, 0, 10, H, NAVY)
    cv.fill_rect(W - 10, 0, 10, H, NAVY)
    cv.fill_rect(18, 18, W - 36, 2, GOLD)
    cv.fill_rect(18, H - 20, W - 36, 2, GOLD)
    cv.fill_rect(18, 18, 2, H - 36, GOLD)
    cv.fill_rect(W - 20, 18, 2, H - 36, GOLD)

    # Title block.
    draw_centered(cv, 52, "SYMPHONY", 0.62, NAVY, tracking=12)
    draw_centered(cv, 106, "Prelude - Detail Passport", 0.95, INK,
                  tracking=2, max_w=920)
    cv.fill_rect(112, 176, 800, 4, GOLD)
    cv.fill_rect(112, 186, 800, 1, NAVY)

    # Central badge: the FIRST NOTE seal, the unmistakable subject.
    cx, cy, r = 512, 448, 228
    cv.circle(cx, cy, r, NAVY)
    cv.circle(cx, cy, 216, GOLD)
    cv.circle(cx, cy, 206, CREAM)
    cv.ring(cx, cy, 206, 200, NAVY)
    draw_eighth_note(cv, 482, 348, NAVY, GOLD)
    draw_centered(cv, 402, "FIRST", 1.45, NAVY, tracking=4)
    draw_centered(cv, 470, "NOTE", 1.45, NAVY, tracking=4)
    cv.fill_rect(452, 548, 120, 3, GOLD)
    draw_centered(cv, 566, "SYMPHONY PRELUDE", 0.42, NAVY, tracking=2)

    # Detail card: the three facts, large and legible.
    x0, x1, y0, y1 = 84, 940, 712, 948
    cv.fill_rect(x0, y0, x1 - x0, y1 - y0, NAVY)
    cv.fill_rect(x0 + 4, y0 + 4, x1 - x0 - 8, y1 - y0 - 8, WHITE)
    cv.hline(x0 + 32, x1 - 32, 792, FAINT)
    cv.hline(x0 + 32, x1 - 32, 872, FAINT)
    draw_field(cv, 116, 736, "Name: ", "Hall", 0.9, x1 - 116 - 32)
    draw_field(cv, 116, 816, "Prelude Pass No. ", "0042", 0.9,
               x1 - 116 - 32)
    draw_field(cv, 116, 896, "Melody: ", "C - E - G - A - G - E - D - C",
               0.9, x1 - 116 - 32)

    draw_centered(cv, 972, "DETAIL PASSPORT", 0.42, GREY, tracking=4)
    return cv


# ---------------------------------------------------------------------- png
def chunk(kind, data):
    out = struct.pack(">I", len(data)) + kind + data
    return out + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)


def encode_png(cv):
    raw = bytearray()
    for yy in range(cv.h):
        raw.append(0)  # filter: none
        base = yy * cv.w * 3
        raw += cv.px[base:base + cv.w * 3]
    ihdr = struct.pack(">IIBBBBB", cv.w, cv.h, 8, 2, 0, 0, 0)
    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", ihdr)
    png += chunk(b"IDAT", zlib.compress(bytes(raw), 6))
    png += chunk(b"IEND", b"")
    return png


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "entry.png")
    data = encode_png(build_image())
    with open(path, "wb") as f:
        f.write(data)
    os.chmod(path, 0o644)


if __name__ == "__main__":
    main()
