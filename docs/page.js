import { applyBps, GAMES, identify, join, LARGEST } from "./convert.js";

const element = (id) => document.getElementById(id);
const roms = {};
let link;

function problem(text) {
  const line = document.createElement("p");
  line.textContent = text;
  element("problems").append(line);
}

async function add(files) {
  element("problems").replaceChildren();
  for (const file of files) {
    if (file.size > LARGEST) {
      problem(`${file.name} is too large to be one of the three games.`);
      continue;
    }
    const bytes = new Uint8Array(await file.arrayBuffer());
    const found = await identify(bytes);
    if (found.game) {
      roms[found.game.id] = bytes;
      document.querySelector(`[data-game=${found.game.id}]`).classList.add("ready");
    } else {
      problem(`${file.name} ${found.problem}`);
    }
  }
  const missing = GAMES.filter((game) => !roms[game.id]);
  if (missing.length) {
    element("status").textContent = missing.length === 3 ? "Three ROMs to go." : `Still needed: ${missing.map((game) => game.name).join(" and ")}.`;
  } else if (!link) {
    await make();
  }
}

async function make() {
  element("status").textContent = "Making the ROM…";
  try {
    const reply = await fetch("bubble-bobble-dx.bps");
    if (!reply.ok) throw new Error("The patch did not download. Reload the page and try again.");
    const rom = applyBps(new Uint8Array(await reply.arrayBuffer()), join(GAMES.map((game) => roms[game.id])));
    link = URL.createObjectURL(new Blob([rom], { type: "application/octet-stream" }));
    Object.assign(element("save"), { href: link, download: "Bubble Bobble DX.gbc", hidden: false });
    element("status").textContent = "The ROM is ready.";
  } catch (error) {
    problem(error.message);
    element("status").textContent = "The ROM was not made.";
  }
}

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
