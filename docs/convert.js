// Turns the three original ROMs into Bubble Bobble DX. The page and the tests both use this file.

// In the order that the patch expects
export const GAMES = [
  { id: "classic", name: "Classic Bubble Bobble", title: "BUBBOB", sha256: "e1303f81aaf867a7920df813b8039bbb4f71c44c0d0db685466b505c03f1ca5d" },
  { id: "part1", name: "Bubble Bobble", title: "BUBBLE BOBBLE", sha256: "c5ddbb08e8509633853346c5f35850cc3abe5afaabb0d0ee294b40e804253b7f" },
  { id: "part2", name: "Bubble Bobble Part 2", title: "BUBBLEBOBBLE2", sha256: "29f17b604be580c0132a6d0bd7a966c82930069ca82f83798c955d532c6b4694" },
];
export const LARGEST = 0x200000;

const CRC = Uint32Array.from({ length: 256 }, (_, value) => {
  for (let bit = 0; bit < 8; bit++) value = value & 1 ? (value >>> 1) ^ 0xedb88320 : value >>> 1;
  return value;
});

export function crc32(bytes) {
  let crc = ~0;
  for (const byte of bytes) crc = (crc >>> 8) ^ CRC[(crc ^ byte) & 0xff];
  return ~crc >>> 0;
}

export function join(parts) {
  const whole = new Uint8Array(parts.reduce((size, part) => size + part.length, 0));
  let at = 0;
  for (const part of parts) {
    whole.set(part, at);
    at += part.length;
  }
  return whole;
}

// Apply a BPS patch: https://www.romhacking.net/documents/746/
export function applyBps(patch, source) {
  const damaged = () => new Error("The patch did not download correctly. Reload the page and try again.");
  if (patch.length < 19 || String.fromCharCode(...patch.subarray(0, 4)) !== "BPS1") throw damaged();
  const end = patch.length - 12;
  const sums = new DataView(patch.buffer, patch.byteOffset + end, 12);
  if (crc32(patch.subarray(0, -4)) !== sums.getUint32(8, true)) throw damaged();
  if (crc32(source) !== sums.getUint32(0, true)) throw new Error("The ROMs are not the ones that this patch is for.");

  let at = 4;
  const number = () => {
    let value = 0;
    for (let shift = 1; ; shift *= 128) {
      const byte = patch[at++];
      value += (byte & 0x7f) * shift;
      if (byte & 0x80) return value;
      value += shift * 128;
    }
  };
  const move = () => {
    const value = number();
    return value % 2 ? -Math.floor(value / 2) : value / 2;
  };
  number(); // the size of the source, which its checksum covers
  const target = new Uint8Array(number());
  const metadata = number();
  at += metadata;
  let out = 0, sourceAt = 0, targetAt = 0;
  while (at < end) {
    const command = number();
    const stop = out + Math.floor(command / 4) + 1;
    switch (command % 4) {
      case 0:
        while (out < stop) target[out] = source[out++];
        break;
      case 1:
        while (out < stop) target[out++] = patch[at++];
        break;
      case 2:
        sourceAt += move();
        while (out < stop) target[out++] = source[sourceAt++];
        break;
      default: // byte by byte, since it may read what it has just written
        targetAt += move();
        while (out < stop) target[out++] = target[targetAt++];
    }
  }
  if (out !== target.length || crc32(target) !== sums.getUint32(4, true)) throw new Error("The result is not right, so it was not saved.");
  return target;
}

// Which game a file is, as { game }, or what is wrong with it, as { problem }
export async function identify(bytes) {
  const digest = new Uint8Array(await crypto.subtle.digest("SHA-256", bytes));
  const sha256 = Array.from(digest, (byte) => byte.toString(16).padStart(2, "0")).join("");
  const game = GAMES.find((one) => one.sha256 === sha256);
  if (game) return { game };
  const title = String.fromCharCode(...bytes.subarray(0x134, 0x143)).split("\0")[0];
  const close = GAMES.find((one) => one.title === title.trim());
  if (close) return { problem: `is a version of ${close.name} that does not match the original. It may already be patched, or be from another region.` };
  if (title === "BUBBOBDX") return { problem: "is already Bubble Bobble DX." };
  if (bytes[0] === 0x50 && bytes[1] === 0x4b) return { problem: "is a ZIP file. Unzip it first." };
  return { problem: "is not one of the three games." };
}
