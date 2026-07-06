from __future__ import annotations

import math
import struct
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "assets" / "HMFrameLoadKit.ico"


def blend(dst: tuple[int, int, int, int], src: tuple[int, int, int, int]) -> tuple[int, int, int, int]:
    sr, sg, sb, sa = src
    dr, dg, db, da = dst
    alpha = sa / 255
    inv = 1 - alpha
    return (
        int(sr * alpha + dr * inv),
        int(sg * alpha + dg * inv),
        int(sb * alpha + db * inv),
        int(255 * alpha + da * inv),
    )


def put(img: list[list[tuple[int, int, int, int]]], x: int, y: int, color: tuple[int, int, int, int]) -> None:
    size = len(img)
    if 0 <= x < size and 0 <= y < size:
        img[y][x] = blend(img[y][x], color)


def disk(img: list[list[tuple[int, int, int, int]]], cx: float, cy: float, radius: float, color: tuple[int, int, int, int]) -> None:
    min_x = math.floor(cx - radius)
    max_x = math.ceil(cx + radius)
    min_y = math.floor(cy - radius)
    max_y = math.ceil(cy + radius)
    rr = radius * radius
    for y in range(min_y, max_y + 1):
        for x in range(min_x, max_x + 1):
            if (x - cx) ** 2 + (y - cy) ** 2 <= rr:
                put(img, x, y, color)


def line(img: list[list[tuple[int, int, int, int]]], p1: tuple[float, float], p2: tuple[float, float], width: float, color: tuple[int, int, int, int]) -> None:
    x1, y1 = p1
    x2, y2 = p2
    steps = max(1, int(math.hypot(x2 - x1, y2 - y1) * 1.5))
    for idx in range(steps + 1):
        t = idx / steps
        disk(img, x1 + (x2 - x1) * t, y1 + (y2 - y1) * t, width / 2, color)


def make_image(size: int) -> list[list[tuple[int, int, int, int]]]:
    img: list[list[tuple[int, int, int, int]]] = []
    for y in range(size):
        row = []
        for x in range(size):
            t = (x + y) / (2 * max(1, size - 1))
            row.append((int(37 * (1 - t) + 15 * t), int(99 * (1 - t) + 118 * t), int(235 * (1 - t) + 110 * t), 255))
        img.append(row)

    s = size / 256
    white = (255, 255, 255, 245)
    blue = (189, 231, 255, 235)
    yellow = (250, 204, 21, 245)

    frame = [(64, 84), (192, 84), (170, 160), (86, 160), (64, 84)]
    for a, b in zip(frame, frame[1:]):
        line(img, (a[0] * s, a[1] * s), (b[0] * s, b[1] * s), 14 * s, white)
    line(img, (88 * s, 160 * s), (168 * s, 160 * s), 10 * s, blue)
    line(img, (104 * s, 84 * s), (86 * s, 160 * s), 10 * s, blue)
    line(img, (152 * s, 84 * s), (170 * s, 160 * s), 10 * s, blue)
    disk(img, 86 * s, 160 * s, 13 * s, white)
    disk(img, 170 * s, 160 * s, 13 * s, white)

    line(img, (128 * s, 42 * s), (128 * s, 112 * s), 16 * s, yellow)
    line(img, (100 * s, 86 * s), (128 * s, 116 * s), 16 * s, yellow)
    line(img, (156 * s, 86 * s), (128 * s, 116 * s), 16 * s, yellow)
    line(img, (57 * s, 202 * s), (199 * s, 202 * s), 14 * s, white)
    return img


def dib_for_ico(img: list[list[tuple[int, int, int, int]]]) -> bytes:
    size = len(img)
    rows = bytearray()
    for y in range(size - 1, -1, -1):
        for r, g, b, a in img[y]:
            rows.extend((b, g, r, a))
    mask_row = ((size + 31) // 32) * 4
    mask = bytes(mask_row * size)
    header = struct.pack("<IIIHHIIIIII", 40, size, size * 2, 1, 32, 0, len(rows), 0, 0, 0, 0)
    return header + bytes(rows) + mask


def main() -> int:
    OUT.parent.mkdir(parents=True, exist_ok=True)
    payloads = [dib_for_ico(make_image(size)) for size in (16, 32, 48, 256)]
    offset = 6 + len(payloads) * 16
    directory = bytearray(struct.pack("<HHH", 0, 1, len(payloads)))
    for size, payload in zip((16, 32, 48, 256), payloads):
        directory.extend(
            struct.pack("<BBBBHHII", 0 if size == 256 else size, 0 if size == 256 else size, 0, 0, 1, 32, len(payload), offset)
        )
        offset += len(payload)
    OUT.write_bytes(bytes(directory) + b"".join(payloads))
    print(OUT)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
