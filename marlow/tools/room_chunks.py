"""Validate MTX1 room maps without discarding any cooked mip levels."""
import os
import struct

CHUNK = struct.Struct('<4sII')
MAP = struct.Struct('<III')
LIGHT, PAIR = 1 << 25, 1 << 24      # src/pixels.hpp: four bytes a dot, and two


def validate_chunks(paths):
    """Check dimensions, payload lengths and shared counts across ordered chunks."""
    if not 1 <= len(paths) <= 32:
        raise ValueError(f'Invalid room chunk count: {len(paths)}')
    expected = None
    count = 0
    for path in paths:
        with path.open('rb') as stream:
            size = os.fstat(stream.fileno()).st_size
            header = stream.read(CHUNK.size)
            if len(header) != CHUNK.size:
                raise ValueError(f'Truncated room chunk header in {path}')
            magic, total, maps = CHUNK.unpack(header)
            if expected is None:
                expected = maps
            if magic != b'MTX1' or total != len(paths) or maps != expected or not 1 <= maps <= 256:
                raise ValueError(f'Invalid or inconsistent room chunk header in {path}')
            while stream.tell() < size:
                offset = stream.tell()
                record = stream.read(MAP.size)
                if count >= expected or len(record) != MAP.size:
                    raise ValueError(f'Unexpected room map data in {path} at {offset}')
                w, h, n = MAP.unpack(record)
                dot = 2 if n & PAIR else 4
                n &= ~(LIGHT | PAIR)
                if not (0 < w <= 4096 and 0 < h <= 4096 and 0 < n <= max(w, h).bit_length()):
                    raise ValueError(f'Invalid room map dimensions in {path} at {offset}')
                length = sum(dot * max(1, w >> i) * max(1, h >> i) for i in range(n))
                if stream.seek(length, os.SEEK_CUR) > size:
                    raise ValueError(f'Truncated room map {count + 1} in {path}')
                count += 1
    if count != expected:
        raise ValueError(f'Expected {expected} room maps, found {count}')


def validate_rooms(source):
    """Check all chunks before hard-linking the original files to the mobile directory."""
    chunks = len(list(source.glob('room_maps*.bin')))
    if not chunks and not any((source / name).exists() for name in ('room_lobby.bin', 'room_upstairs.bin')):
        return
    validate_chunks([source / f'room_maps{i}.bin' for i in range(chunks)])
