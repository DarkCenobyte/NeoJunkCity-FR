"""Extend the stock NeonRoad bitmap font with the OE ligature used by the combat HUD."""
from hashlib import sha256
from struct import Struct, pack


FONT_ID = 14046
FONT_HASH = "3a646dabd70b2de7365b1bf2081f4182b1dd4a3d3b20440a1f4a3a212448d999"
ATLAS_HASH = "c79ff4b830e1f2511d8e1aa9ed4d9b99bbd47c394dc89185267014534bf760aa"
ATLAS_START = 0xD8F1D40
ATLAS_WIDTH = 256
ATLAS_SIZE = ATLAS_WIDTH ** 2 * 4
O = (105, 211)
E = (232, 227)
DEST = (100, 31)
WIDTH, HEIGHT = 13, 9
GLYPH = Struct("<I5f4ifii")
CHAR = Struct("<IIIf")
RECT = Struct("<4i")


def _changes(data):
    if sha256(data).hexdigest() != FONT_HASH:
        raise ValueError("Police NeonRoad inattendue")
    glyph_pos, char_pos, used_pos = 192, 7736, 11496
    glyphs = list(GLYPH.iter_unpack(data[glyph_pos+4:char_pos]))
    chars = list(CHAR.iter_unpack(data[char_pos+4:char_pos+4+233*CHAR.size]))
    used = list(RECT.iter_unpack(data[used_pos+4:used_pos+4+144*RECT.size]))
    lookup = {code: index for _, code, index, _ in chars}
    for letter, xy in (("O", O), ("E", E)):
        index = lookup[ord(letter)]
        assert lookup[ord(letter.lower())] == index
        glyph = next(g for g in glyphs if g[0] == index)
        assert glyph[1:] == (9, 9, -1, 8, 8, *xy, 9, 9, 1, 0, 0)
    assert 0x152 not in lookup and 0x153 not in lookup
    char_insert = next(i for i, record in enumerate(chars) if record[1] > 0x153)
    index = max(g[0] for g in glyphs) + 1
    glyph = GLYPH.pack(index, WIDTH, HEIGHT, -1, 8, WIDTH-1, *DEST, WIDTH, HEIGHT, 1, 0, 0)
    char_pair = b"".join(CHAR.pack(1, code, index, 1) for code in (0x152, 0x153))
    # TMP reserves a two-texel transparent border on each side of its rectangles.
    x, y = DEST
    assert all(x+WIDTH+2 <= left or y+HEIGHT+2 <= bottom or
               left+w <= x-2 or bottom+h <= y-2 for left, bottom, w, h in used)
    return [
        (glyph_pos, 4, pack("<I", len(glyphs)+1)),
        (char_pos, 4, glyph + pack("<I", len(chars)+2)),
        (char_pos+4+char_insert*CHAR.size, 0, char_pair),
        (used_pos, 4, pack("<I", len(used)+1)),
        (used_pos+4+len(used)*RECT.size, 0, RECT.pack(x-2, y-2, WIDTH+4, HEIGHT+4)),
    ]


def edits(src, rows, changes):
    _, kind, start, size, index = next(row for row in rows if row[0] == FONT_ID)
    assert kind == 114
    records = _changes(src[start:start+size])
    growth = sum(len(new)-old for _, old, new in records)
    changes.extend((start+pos, old, new) for pos, old, new in records)
    changes.extend([(index+16, 4, pack("<I", size+growth)),
                    (start+size, (-size)%8, bytes((-(size+growth))%8))])
    return start, growth + (-(size+growth))%8 - (-size)%8


def verify(before, after):
    rebuilt = bytearray(before)
    for pos, old, new in reversed(_changes(before)):
        rebuilt[pos:pos+old] = new
    assert rebuilt == after


def _offset(x, y):
    return ATLAS_START + 4*(x+y*ATLAS_WIDTH)


def stream_ops(src):
    """Make the new glyph from stock pixels. Every delta operation is a source copy."""
    data = memoryview(src)
    if sha256(data[ATLAS_START:ATLAS_START+ATLAS_SIZE]).hexdigest() != ATLAS_HASH:
        raise ValueError("Atlas NeonRoad inattendu")
    cursor = 0
    for row in range(HEIGHT):
        target = _offset(DEST[0], DEST[1]+row)
        assert not any(data[target:target+4*WIDTH])
        yield cursor, target-cursor
        # Five columns of O plus the eight remaining columns of E share a stem.
        yield _offset(O[0], O[1]+row), 5*4
        yield _offset(E[0]+1, E[1]+row), 8*4
        cursor = target + 4*WIDTH
    yield cursor, len(data)-cursor


def verify_stream(src, dst):
    assert len(src) == len(dst)
    before, after = memoryview(src), memoryview(dst)
    cursor = 0
    for start, count in stream_ops(src):
        assert after[cursor:cursor+count] == before[start:start+count]
        cursor += count
    assert cursor == len(dst)
