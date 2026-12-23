// The converter page. collection.js, beside this file, says which games it takes and which ROM it makes.
import { build, identify } from "./convert.js";
import { COLLECTION } from "./collection.js";

const LARGEST = 0x800000; // the largest Game Boy ROM
const element = (id) => document.getElementById(id);
const roms = {};
let link;

function problem(text) {
  const line = document.createElement("p");
  line.textContent = text;
  element("problems").append(line);
}

function list(names) {
  return new Intl.ListFormat("en").format(names);
}

function showMissing(missing) {
  const none = missing.length === COLLECTION.games.length;
  element("status").textContent = none ? `${missing.length} ROMs to go.` : `Still needed: ${list(missing.map((game) => game.name))}.`;
}

async function add(files) {
  element("problems").replaceChildren();
  for (const file of files) {
    if (file.size > LARGEST) {
      problem(`${file.name} is too large to be a Game Boy ROM.`);
      continue;
    }
    const bytes = new Uint8Array(await file.arrayBuffer());
    const found = await identify(bytes, COLLECTION);
    if (found.game) {
      roms[found.game.id] = bytes;
      document.querySelector(`[data-game=${found.game.id}]`).classList.add("ready");
    } else {
      problem(`${file.name} ${found.problem}`);
    }
  }
  const missing = COLLECTION.games.filter((game) => !roms[game.id]);
  if (missing.length) showMissing(missing);
  else if (!link) await make();
}

async function make() {
  element("status").textContent = "Making the ROM…";
  try {
    const reply = await fetch(COLLECTION.patch);
    if (!reply.ok) throw new Error("The patch did not download. Reload the page and try again.");
    const rom = build(new Uint8Array(await reply.arrayBuffer()), COLLECTION, roms);
    link = URL.createObjectURL(new Blob([rom], { type: "application/octet-stream" }));
    Object.assign(element("save"), { href: link, download: COLLECTION.output, textContent: `Save ${COLLECTION.output}`, hidden: false });
    element("status").textContent = "The ROM is ready.";
  } catch (error) {
    problem(error.message);
    element("status").textContent = "The ROM was not made.";
  }
}

// The page can list the games in an order of its own, because the collection's order is the patch's.
for (const id of COLLECTION.menu ?? COLLECTION.games.map((game) => game.id)) {
  const game = COLLECTION.games.find((one) => one.id === id);
  const line = document.createElement("li");
  line.dataset.game = id;
  for (const [tag, text] of [["span", game.name], ["small", game.release]]) {
    line.append(Object.assign(document.createElement(tag), { textContent: text }));
  }
  element("games").append(line);
}
showMissing(COLLECTION.games);

element("files").addEventListener("change", async (event) => {
  await add([...event.target.files]);
  event.target.value = "";
});
for (const name of ["dragover", "dragleave", "drop"]) {
  document.addEventListener(name, (event) => {
    event.preventDefault();
    element("drop").classList.toggle("over", name === "dragover");
    if (name === "drop") add([...event.dataTransfer.files]);
  });
}
