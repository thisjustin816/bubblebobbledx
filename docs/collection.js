// What the converter page makes. The games are in the order that the patch expects.
export const COLLECTION = {
  name: "Bubble Bobble DX",
  title: "BUBBOBDX",
  output: "Bubble Bobble DX.gbc",
  patch: "bubble-bobble-dx.bps",
  menu: ["part1", "part2", "classic"],
  games: [
    { id: "classic", name: "Classic Bubble Bobble", release: "Game Boy Color, USA", title: "BUBBOB", sha256: "e1303f81aaf867a7920df813b8039bbb4f71c44c0d0db685466b505c03f1ca5d" },
    { id: "part1", name: "Bubble Bobble", release: "Game Boy, USA and Europe", title: "BUBBLE BOBBLE", sha256: "c5ddbb08e8509633853346c5f35850cc3abe5afaabb0d0ee294b40e804253b7f" },
    { id: "part2", name: "Bubble Bobble Part 2", release: "Game Boy, USA and Europe", title: "BUBBLEBOBBLE2", sha256: "29f17b604be580c0132a6d0bd7a966c82930069ca82f83798c955d532c6b4694" },
  ],
};
