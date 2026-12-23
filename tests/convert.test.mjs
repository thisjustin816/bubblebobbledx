// ORIGINALS=folder node --test tests/convert.test.mjs
// Makes Bubble Bobble DX from the original ROMs in that folder and checks its md5 against README.md.
import assert from "node:assert/strict";
import { execFileSync } from "node:child_process";
import { createHash } from "node:crypto";
import { readdirSync, readFileSync } from "node:fs";
import { join as path } from "node:path";
import { test } from "node:test";
import { COLLECTION } from "../docs/collection.js";
import { build, identify } from "../docs/convert.js";

const ROOT = path(import.meta.dirname, "..");

test("the page has the current shared files", () => {
  execFileSync("python3", [path(ROOT, "homebrew-patches/common/web/copy_page.py"), path(ROOT, "docs"), "--check"]);
});

test("the original ROMs make the documented ROM", { skip: !process.env.ORIGINALS }, async () => {
  const roms = {};
  for (const name of readdirSync(process.env.ORIGINALS)) {
    const bytes = new Uint8Array(readFileSync(path(process.env.ORIGINALS, name)));
    const { game } = await identify(bytes, COLLECTION);
    if (game) roms[game.id] = bytes;
  }
  const rom = build(new Uint8Array(readFileSync(path(ROOT, "docs", COLLECTION.patch))), COLLECTION, roms);
  assert.ok(readFileSync(path(ROOT, "README.md"), "utf8").includes(createHash("md5").update(rom).digest("hex")));
});
