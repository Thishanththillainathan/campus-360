"""Zero-dependency pure-Python ISO/IEC 18004 QR Code SVG generator (Byte mode, Versions 1-6, ECC-L)."""

from __future__ import annotations

# Generator polynomials and capacity table for ECC Level L (Versions 1..6)
# (version, total_data_codewords, ec_codewords_per_block)
_VERSION_SPECS: list[tuple[int, int, int]] = [
    (1, 19, 7),
    (2, 34, 10),
    (3, 55, 15),
    (4, 80, 20),
    (5, 108, 26),
    (6, 136, 18),  # Version 6-L uses 2 blocks of 68 data + 18 EC each
]

_ALIGNMENT_LOCS: dict[int, list[int]] = {
    1: [],
    2: [6, 18],
    3: [6, 22],
    4: [6, 26],
    5: [6, 30],
    6: [6, 34],
}

# Precomputed GF(256) log/exp tables with primitive polynomial 0x11D
_GF_EXP = [0] * 512
_GF_LOG = [0] * 256
_val = 1
for _i in range(255):
    _GF_EXP[_i] = _val
    _GF_LOG[_val] = _i
    _val <<= 1
    if _val & 0x100:
        _val ^= 0x11D
for _i in range(255, 512):
    _GF_EXP[_i] = _GF_EXP[_i - 255]


def _gf_mul(a: int, b: int) -> int:
    if a == 0 or b == 0:
        return 0
    return _GF_EXP[_GF_LOG[a] + _GF_LOG[b]]


def _rs_generator_poly(ec_len: int) -> list[int]:
    g = [1]
    for i in range(ec_len):
        factor = [1, _GF_EXP[i]]
        res = [0] * (len(g) + 1)
        for j, gj in enumerate(g):
            for k, fk in enumerate(factor):
                res[j + k] ^= _gf_mul(gj, fk)
        g = res
    return g


def _rs_encode(data: list[int], ec_len: int) -> list[int]:
    gen = _rs_generator_poly(ec_len)
    buf = list(data) + [0] * ec_len
    for i in range(len(data)):
        coef = buf[i]
        if coef != 0:
            for j in range(1, len(gen)):
                buf[i + j] ^= _gf_mul(gen[j], coef)
    return buf[len(data) :]


def _encode_bytes(payload: bytes) -> tuple[int, list[int]]:
    # Pick smallest version (1..6) whose capacity accommodates 4-bit mode + 8-bit len + payload + 4-bit terminator
    needed_bits = 4 + 8 + len(payload) * 8
    chosen = None
    for ver, total_dc, ec_len in _VERSION_SPECS:
        if needed_bits <= total_dc * 8:
            chosen = (ver, total_dc, ec_len)
            break
    if chosen is None:
        # Truncate cleanly if pathologically long (>134 bytes) so QR generation never crashes
        ver, total_dc, ec_len = _VERSION_SPECS[-1]
        payload = payload[: total_dc - 2]
    else:
        ver, total_dc, ec_len = chosen

    bits: list[int] = []

    def push(val: int, width: int) -> None:
        for shift in range(width - 1, -1, -1):
            bits.append((val >> shift) & 1)

    push(0b0100, 4)  # Byte mode
    push(len(payload), 8)
    for b in payload:
        push(b, 8)
    for _ in range(min(4, total_dc * 8 - len(bits))):
        bits.append(0)
    while len(bits) % 8 != 0:
        bits.append(0)

    data_cw: list[int] = []
    for i in range(0, len(bits), 8):
        byte_val = 0
        for b in bits[i : i + 8]:
            byte_val = (byte_val << 1) | b
        data_cw.append(byte_val)

    pad_bytes = (0xEC, 0x11)
    pad_idx = 0
    while len(data_cw) < total_dc:
        data_cw.append(pad_bytes[pad_idx % 2])
        pad_idx += 1

    if ver < 6:
        ec_cw = _rs_encode(data_cw, ec_len)
        final_cw = data_cw + ec_cw
    else:
        # Version 6-L: 2 blocks of 68 data + 18 EC codewords interleaved
        b1, b2 = data_cw[:68], data_cw[68:]
        e1, e2 = _rs_encode(b1, ec_len), _rs_encode(b2, ec_len)
        final_cw = []
        for i in range(68):
            final_cw.append(b1[i])
            final_cw.append(b2[i])
        for i in range(ec_len):
            final_cw.append(e1[i])
            final_cw.append(e2[i])

    all_bits: list[int] = []
    for cw in final_cw:
        for s in range(7, -1, -1):
            all_bits.append((cw >> s) & 1)
    # Remainder bits (Version 2..6 require 7 remainder bits)
    if ver >= 2:
        all_bits.extend([0] * 7)
    return ver, all_bits


def _build_matrix(version: int, bit_stream: list[int]) -> list[list[int]]:
    size = 17 + 4 * version
    grid = [[-1] * size for _ in range(size)]
    reserved = [[False] * size for _ in range(size)]

    def set_func(r: int, c: int, val: int) -> None:
        if 0 <= r < size and 0 <= c < size:
            grid[r][c] = val
            reserved[r][c] = True

    def place_finder(top: int, left: int) -> None:
        for dr in range(-1, 8):
            for dc in range(-1, 8):
                rr, cc = top + dr, left + dc
                if not (0 <= rr < size and 0 <= cc < size):
                    continue
                if 0 <= dr <= 6 and 0 <= dc <= 6:
                    dark = dr in (0, 6) or dc in (0, 6) or (2 <= dr <= 4 and 2 <= dc <= 4)
                    set_func(rr, cc, 1 if dark else 0)
                else:
                    set_func(rr, cc, 0)

    place_finder(0, 0)
    place_finder(0, size - 7)
    place_finder(size - 7, 0)

    # Timing patterns
    for i in range(8, size - 8):
        bit = 1 if i % 2 == 0 else 0
        if not reserved[6][i]:
            set_func(6, i, bit)
        if not reserved[i][6]:
            set_func(i, 6, bit)

    # Alignment patterns
    locs = _ALIGNMENT_LOCS[version]
    for ar in locs:
        for ac in locs:
            if (ar == 6 and ac == 6) or (ar == 6 and ac >= size - 8) or (ar >= size - 8 and ac == 6):
                continue
            for dr in range(-2, 3):
                for dc in range(-2, 3):
                    dark = max(abs(dr), abs(dc)) == 2 or (dr == 0 and dc == 0)
                    set_func(ar + dr, ac + dc, 1 if dark else 0)

    # Format info placeholders + Dark module
    set_func(4 * version + 9, 8, 1)
    for i in range(9):
        if not reserved[8][i]:
            set_func(8, i, 0)
        if not reserved[i][8]:
            set_func(i, 8, 0)
    for i in range(size - 8, size):
        set_func(8, i, 0)
        if i >= size - 7:
            set_func(i, 8, 0)

    # Data placement (zigzag upwards/downwards)
    idx = 0
    upward = True
    col = size - 1
    while col > 0:
        if col == 6:
            col -= 1
        rows = range(size - 1, -1, -1) if upward else range(size)
        for row in rows:
            for dc in (0, -1):
                c = col + dc
                if not reserved[row][c]:
                    b = bit_stream[idx] if idx < len(bit_stream) else 0
                    idx += 1
                    # Apply Mask 0 ((row + col) % 2 == 0) directly
                    grid[row][c] = b ^ (1 if (row + c) % 2 == 0 else 0)
        upward = not upward
        col -= 2

    # Format info for ECC Level L (01) + Mask 0 (000) -> 15-bit BCH + XOR 0x5412 -> 0x77C4 (111011111000100)
    fmt = 0b111011111000100
    for i in range(6):
        bit = (fmt >> (14 - i)) & 1
        grid[8][i] = bit
        grid[size - 1 - i][8] = bit
    grid[8][7] = (fmt >> 8) & 1
    grid[8][8] = (fmt >> 7) & 1
    grid[7][8] = (fmt >> 6) & 1
    grid[size - 7][8] = (fmt >> 8) & 1
    for i in range(9, 15):
        bit = (fmt >> (14 - i)) & 1
        grid[14 - i][8] = bit
        grid[8][size - 15 + i] = bit

    return grid


def generate_qr_svg(content: str, size_px: int = 180) -> str:
    """Return a clean, crisp SVG string encoding `content` as a QR code."""
    version, bits = _encode_bytes(content.encode("utf-8"))
    matrix = _build_matrix(version, bits)
    dim = len(matrix)
    quiet = 2
    total = dim + quiet * 2
    rects: list[str] = []
    for r, row in enumerate(matrix):
        for c, val in enumerate(row):
            if val == 1:
                rects.append(f'<rect x="{c + quiet}" y="{r + quiet}" width="1" height="1"/>')
    body = "".join(rects)
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {total} {total}" '
        f'width="{size_px}" height="{size_px}" shape-rendering="crispEdges" role="img" '
        f'aria-label="QR Verification Code">'
        f'<rect width="{total}" height="{total}" fill="#ffffff"/>'
        f'<g fill="#0f172a">{body}</g>'
        f"</svg>"
    )
