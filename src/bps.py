"""Make a BPS patch, the format that the converter page applies: https://www.romhacking.net/documents/746/

A BPS patch rebuilds the target from copies of the source, copies of what it has written so far, and new bytes."""
from zlib import crc32

SOURCE_READ, TARGET_READ, SOURCE_COPY, TARGET_COPY = range(4)
WINDOW = 8              # the shortest copy worth its command


def number(value):
    out = bytearray()
    while True:
        value, low = value >> 7, value & 0x7F
        if not value:
            out.append(low | 0x80)
            return bytes(out)
        out.append(low)
        value -= 1


def match(data, start, target, at):
    """How many bytes at `start` of data are the same as those at `at` of target."""
    length, step = 0, 1024
    limit = min(len(data) - start, len(target) - at)
    while step:
        if length + step <= limit and data[start + length:start + length + step] == target[at + length:at + length + step]:
            length += step
        else:
            step //= 2
    return length


def make_bps(source, target):
    seen_source, seen_target = {}, {}
    for at in range(len(source) - WINDOW, -1, -1):
        seen_source[source[at:at + WINDOW]] = at
    patch = bytearray(b"BPS1" + number(len(source)) + number(len(target)) + number(0))
    offsets = {SOURCE_COPY: 0, TARGET_COPY: 0}
    new = bytearray()

    def flush():
        if new:
            patch.extend(number((len(new) - 1) << 2 | TARGET_READ) + new)
            new.clear()

    at = 0
    while at < len(target):
        window = target[at:at + WINDOW]
        found = [(match(source, at, target, at), SOURCE_READ, at)]
        for command, seen, data in ((SOURCE_COPY, seen_source, source), (TARGET_COPY, seen_target, target)):
            if window in seen:
                found.append((match(data, seen[window], target, at), command, seen[window]))
        length, command, start = max(found, key=lambda one: one[0])
        if length < WINDOW:
            length = 1
            new.append(target[at])
        else:
            flush()
            patch += number((length - 1) << 2 | command)
            if command != SOURCE_READ:
                move = start - offsets[command]
                patch += number(abs(move) << 1 | (move < 0))
                offsets[command] = start + length
        for place in range(max(at - WINDOW + 1, 0), min(at + length, at + 0x4000) - WINDOW + 1):
            seen_target.setdefault(target[place:place + WINDOW], place)
        at += length
    flush()
    patch += crc32(source).to_bytes(4, "little") + crc32(target).to_bytes(4, "little")
    return bytes(patch + crc32(patch).to_bytes(4, "little"))
