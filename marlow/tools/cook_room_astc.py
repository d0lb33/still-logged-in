"""Keep the original Apple ASTC mip chains in the portable rooms' map order."""
from pathlib import Path
import struct
import tempfile

KTX1 = bytes.fromhex('ab4b5458203131bb0d0a1a0a')
LINEAR, SRGB, HDR = 0x93B4, 0x93D4, 0x10000
FINE, PLAIN = 0x93D2, 0x8C43


def _texture(source, light=False):
    data = source.read_bytes()
    if len(data) < 64 or data[:12] != KTX1:
        raise ValueError(f'Expected KTX1 in {source}')
    fields = struct.unpack_from('<13I', data, 12)
    fmt, width, height, levels, metadata = (fields[i] for i in (4, 6, 7, 11, 12))
    if (fields[:4] != (0x04030201, 0, 1, 0) or fields[5] != 0x1908 or
            fields[8:11] != (0, 0, 1) or fmt not in (LINEAR, SRGB) or
            min(width, height) < 1 or not 1 <= levels <= max(width, height).bit_length() or
            metadata % 4 or 64 + metadata > len(data)):
        raise ValueError(f'Invalid ASTC 6x6 texture in {source}')

    # KTX1 uses the same GL enum for linear LDR and HDR. Apple's metadata
    # distinguishes them, so never silently upload the light maps as LDR.
    if light and fmt != LINEAR:
        raise ValueError(f'Expected linear HDR in {source}')
    offset = 64 + metadata
    metal = 226 if light else 190 if fmt == SRGB else 208
    if b'KTXmetalPixelFormat\0' + struct.pack('<I', metal) not in data[64:offset]:
        raise ValueError(f'Unexpected Metal pixel format in {source}')
    payload = bytearray(struct.pack('<4I', width, height, levels, fmt | (HDR if light else 0)))
    for i in range(levels):
        w, h = max(1, width >> i), max(1, height >> i)
        size = 16 * ((w + 5) // 6) * ((h + 5) // 6)
        if offset + 4 + size > len(data) or struct.unpack_from('<I', data, offset)[0] != size:
            raise ValueError(f'Invalid mip {i} in {source}')
        payload.extend(data[offset + 4:offset + 4 + size])
        offset += 4 + size
    if offset != len(data):
        raise ValueError(f'Trailing texture bytes in {source}')
    return payload


def _fine(source):
    """A few small cloths come in 5x5 blocks, which the renderer has no format for: they go unpacked."""
    return struct.unpack_from('<I', source.read_bytes()[:64], 28)[0] == FINE


def _unpacked(file):
    data = file.read_bytes()
    return data[:12] + struct.pack('<I', PLAIN) + data[12:]


def generate(jobs, pack, out):
    """Publish a validated set of native maps. Probes keep the portable data."""
    dest = Path(out) / 'metal'
    dest.mkdir(exist_ok=True, parents=True)
    flags = []
    with tempfile.TemporaryDirectory(dir=dest, prefix='.rooms-') as folder:
        staged = Path(folder)
        for source, (index, file, _, mode) in jobs.items():
            if index != len(flags) + 1 or mode not in ('light', 'material', 'radiance'):
                raise ValueError(f'Invalid room map {index} ({mode}) for {source}')
            if not source.is_file():
                raise FileNotFoundError(source)
            flags.append(int(mode != 'radiance'))
            if flags[-1]:
                (staged / f'room{index}.astc').write_bytes(
                    _unpacked(file) if _fine(source) else _texture(source, mode == 'light'))
        for name in ('lobby', 'upstairs'):
            source = Path(pack) / 'rooms' / name / 'vary.ktx'
            (staged / f'{name}.astc').write_bytes(_texture(source))
        maps = list(staged.glob('*.astc'))
        # Only the eight prefiltered panoramas are shared with the RGBA cook.
        # Avoid scanning hundreds of MB of fallback images on an iPhone.
        probes = staged / 'probes.bin'
        with probes.open('wb') as stream:
            for _, file, _, mode in jobs.values():
                if mode == 'radiance':
                    stream.write(file.read_bytes())
        index = staged / 'rooms.bin'
        index.write_bytes(struct.pack(f'<{1 + len(flags)}I', len(flags), *flags))
        for file in maps + [probes, index]:
            target = dest / file.name
            if not target.is_file() or target.read_bytes() != file.read_bytes():
                file.replace(target)
    print(f'Metal rooms: {sum(flags)} native maps, {len(flags) - sum(flags)} portable probes, 2 vary maps')
