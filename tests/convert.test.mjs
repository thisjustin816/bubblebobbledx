// node --test tests/convert.test.mjs
// With ORIGINALS=folder, also makes Bubble Bobble DX from the original ROMs in that folder and checks its md5 against README.md.
import assert from "node:assert/strict";
import { execFileSync } from "node:child_process";
import { createHash } from "node:crypto";
import { mkdtempSync, readdirSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join as path } from "node:path";
import { test } from "node:test";
import { applyBps, GAMES, identify, join } from "../docs/convert.js";

const ROOT = path(import.meta.dirname, "..");

function makeBps(source, target) {
  const folder = mkdtempSync(path(tmpdir(), "bps-"));
  try {
    writeFileSync(path(folder, "source"), source);
    writeFileSync(path(folder, "target"), target);
    const code = "import sys; sys.path.insert(0, sys.argv[1]); from bps import make_bps; read = lambda name: open(f'{sys.argv[2]}/{name}', 'rb').read(); "
      + "open(f'{sys.argv[2]}/patch', 'wb').write(make_bps(read('source'), read('target')))";
    execFileSync("python3", ["-c", code, path(ROOT, "src"), folder]);
    return new Uint8Array(readFileSync(path(folder, "patch")));
  } finally {
    rmSync(folder, { recursive: true });
  }
}

const noise = (size, seed) => Uint8Array.from({ length: size }, () => (seed = (seed * 1103515245 + 12345) % 2 ** 31) >> 16);
const source = noise(5000, 1);
const target = join([source.subarray(0, 900), noise(40, 2), source.subarray(3000, 4500), source.subarray(100, 300), new Uint8Array(700).fill(255), noise(40, 2), source.subarray(2380, 2500)]);

test("a patch rebuilds its target", () => {
  const patch = makeBps(source, target);
  assert.ok(patch.length < 200, `the patch has ${patch.length} bytes, so it copies too little`);
  assert.deepEqual(applyBps(patch, source), target);
});

test("a changed patch or source is refused", () => {
  const patch = makeBps(source, target);
  for (const at of [0, 10, patch.length - 1]) {
    const changed = patch.slice();
    changed[at] ^= 1;
    assert.throws(() => applyBps(changed, source), /download/);
  }
  const other = source.slice();
  other[4999] ^= 1;
  assert.throws(() => applyBps(patch, other), /not the ones/);
});

test("other files are named for what they are", async () => {
  const rom = new Uint8Array(0x8000);
  assert.match((await identify(rom)).problem, /not one of/);
  rom.set(new TextEncoder().encode("BUBBLEBOBBLE2"), 0x134);
  assert.match((await identify(rom)).problem, /Bubble Bobble Part 2/);
  assert.match((await identify(new TextEncoder().encode("PK\x03\x04"))).problem, /ZIP/);
});

test("the original ROMs make the documented ROM", { skip: !process.env.ORIGINALS }, async () => {
  const found = {};
  for (const name of readdirSync(process.env.ORIGINALS)) {
    const bytes = new Uint8Array(readFileSync(path(process.env.ORIGINALS, name)));
    const { game } = await identify(bytes);
    if (game) found[game.id] = bytes;
  }
  const patch = new Uint8Array(readFileSync(path(ROOT, "docs/bubble-bobble-dx.bps")));
  const rom = applyBps(patch, join(GAMES.map((game) => found[game.id])));
  assert.ok(readFileSync(path(ROOT, "README.md"), "utf8").includes(createHash("md5").update(rom).digest("hex")));
});
