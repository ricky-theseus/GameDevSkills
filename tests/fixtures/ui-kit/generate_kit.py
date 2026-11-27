"""从原创几何规则重建无文字 PNG；只使用 Python 标准库。"""
from pathlib import Path
import struct
import zlib

ROOT = Path(__file__).resolve().parent / "kit"
PALETTE = {
    "void": (0, 0, 0, 0), "ink": (24, 28, 39, 255),
    "edge": (83, 96, 112, 255), "light": (161, 176, 181, 255),
    "panel": (35, 43, 57, 255), "face": (48, 63, 76, 255),
    "hover": (62, 81, 92, 255), "gold": (232, 184, 94, 255),
    "amber": (183, 101, 57, 255), "muted": (59, 65, 77, 255),
}


def png(pixels):
    height, width = len(pixels), len(pixels[0])
    def chunk(tag, body):
        return struct.pack(">I", len(body)) + tag + body + struct.pack(">I", zlib.crc32(tag + body))
    raw = b"".join(b"\0" + bytes(c for pixel in row for c in pixel) for row in pixels)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b""))


def build():
    result = {}
    for name, face, edge in [("panel", "panel", "edge"), ("normal", "face", "light"),
                             ("hover", "hover", "gold"), ("pressed", "ink", "gold"),
                             ("disabled", "panel", "muted"), ("focus", "void", "gold")]:
        pixels = [[PALETTE[face] for _ in range(16)] for _ in range(16)]
        for y in range(16):
            for x in range(16):
                distance = min(x, y, 15-x, 15-y)
                if distance == 0:
                    pixels[y][x] = PALETTE["void" if (x in (0, 15) and y in (0, 15)) else "ink"]
                elif distance == 1:
                    pixels[y][x] = PALETTE[edge]
        result[name + ".png"] = png(pixels)
    pixels = [[PALETTE["void"] for _ in range(24)] for _ in range(24)]
    for y in range(3, 18):
        for x in range(24):
            if abs(x-(22-y)) <= 1:
                pixels[y][x] = PALETTE["gold" if x > 22-y else "light"]
    for x, y in [(6, 17), (7, 18), (8, 19), (5, 18), (4, 19), (3, 20), (2, 21)]:
        pixels[y][x] = PALETTE["amber"]
    result["blade.png"] = png(pixels)
    return result


if __name__ == "__main__":
    ROOT.mkdir(exist_ok=True)
    for name, content in build().items():
        (ROOT / name).write_bytes(content)

