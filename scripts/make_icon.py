"""Gera installer/coreminer.ico e web/public/favicon.ico, sem dependências."""

import math
import struct
import zlib
from pathlib import Path

SIZES = (16, 32, 48, 64, 128, 256)
SS = 4  # supersampling por eixo, para bordas suaves
BG, TOP, RIGHT, LEFT = (18, 49, 63), (255, 200, 87), (185, 119, 14), (224, 159, 31)


def _hex(r: float) -> list[tuple[float, float]]:
    return [
        (r * math.cos(math.radians(a)), -r * math.sin(math.radians(a)))
        for a in (90, 30, -30, -90, 210, 150)
    ]


def _inside(p: tuple[float, float], poly: list[tuple[float, float]]) -> bool:
    signs = [
        (b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0])
        for a, b in zip(poly, poly[1:] + poly[:1], strict=True)
    ]
    return all(s >= 0 for s in signs) or all(s <= 0 for s in signs)


def _pixel(x: float, y: float) -> tuple[int, int, int, int]:
    """x, y em [-0.5, 0.5]; devolve RGBA."""
    k = 0.5 - 0.22  # quadrado arredondado, raio 22%
    if math.hypot(max(abs(x) - k, 0), max(abs(y) - k, 0)) > 0.22:
        return 0, 0, 0, 0
    v = _hex(0.34)
    c = (0.0, 0.0)
    for face, color in (
        ([c, v[5], v[0], v[1]], TOP),
        ([c, v[1], v[2], v[3]], RIGHT),
        ([c, v[3], v[4], v[5]], LEFT),
    ):
        if _inside((x, y), face):
            return (*color, 255)
    return (*BG, 255)


def _png(n: int) -> bytes:
    rows = b""
    for j in range(n):
        row = b"\0"
        for i in range(n):
            acc = [0, 0, 0, 0]
            for sj in range(SS):
                for si in range(SS):
                    r, g, b, a = _pixel(
                        (i + (si + 0.5) / SS) / n - 0.5, (j + (sj + 0.5) / SS) / n - 0.5
                    )
                    acc[0] += r * a
                    acc[1] += g * a
                    acc[2] += b * a
                    acc[3] += a
            a = acc[3]
            row += (
                bytes([round(acc[0] / a), round(acc[1] / a), round(acc[2] / a), round(a / SS**2)])
                if a
                else b"\0\0\0\0"
            )
        rows += row

    def chunk(tag: bytes, data: bytes) -> bytes:
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data))

    return (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", struct.pack(">IIBBBBB", n, n, 8, 6, 0, 0, 0))
        + chunk(b"IDAT", zlib.compress(rows, 9))
        + chunk(b"IEND", b"")
    )


def main() -> None:
    images = [_png(n) for n in SIZES]
    head = struct.pack("<HHH", 0, 1, len(images))
    offset = 6 + 16 * len(images)
    table = b""
    for n, data in zip(SIZES, images, strict=True):
        table += struct.pack("<BBBBHHII", n % 256, n % 256, 0, 0, 1, 32, len(data), offset)
        offset += len(data)
    ico = head + table + b"".join(images)
    for target in ("installer/coreminer.ico", "web/public/favicon.ico"):
        Path(target).write_bytes(ico)
    print(f"{len(ico)} bytes")


main()
