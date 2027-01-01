# Bubble Bobble DX

One Game Boy Color ROM holding a title screen, a menu and three games:

| Menu | Game | Built from |
|---|---|---|
| PART 1 | Bubble Bobble with the missing tile fix and saved password | [`bubblebobble/`](https://github.com/thisjustin816/gameboy-homebrew-patches/tree/main/bubblebobble) |
| PART 2 | Bubble Bobble Part 2 with the tearing fix, pause fix and saved password | [`bubblebobble2/`](https://github.com/thisjustin816/gameboy-homebrew-patches/tree/main/bubblebobble2) |
| CLASSIC | Classic Bubble Bobble with the physics and saved password patch | [`classicbubblebobble/`](https://github.com/thisjustin816/gameboy-homebrew-patches/tree/main/classicbubblebobble) |

Each game runs its own code and plays as its patched ROM does, apart from Part 2's slowdowns.

The title screen plays Classic's title music. START or A leaves it. Up and down pick a game, which plays the music of its
rounds, and A or START starts it. To get back to the menu, power cycle.

## What's fixed

### Bubble Bobble (Part 1)

- One item could leave a gap one tile wide in the floor.
- Every bubble flickered, because the game drew only half of it in each frame. Bubbles are drawn whole, and skip a frame only when too many sprites share a line.

### Bubble Bobble Part 2

- The screen split while the camera scrolled, because the game moved the picture partway through drawing it.
- The game slowed down when a lot was going on.
- Pausing could blank part of a sprite's graphics.

### Classic Bubble Bobble

Bub's moves were measured against the Master System version, frame by frame.

- Jumps rose slowly, hung in the air and barely moved sideways. A jump takes 48 frames, down from 62, as on the Master System.
- Bub left the ground two or three frames after the button press. The wait is one frame at most.
- Falls from a ledge were less than half as fast as on the Master System.
- Bub bounced on a bubble only when he landed within 6 pixels of its middle. He bounces from about 11, as on the Master System.
- Shots were half as fast as on the Master System, with a longer wait between them. They still reach only as far as in the original.

## What's added

- Part 1 and Part 2 are in full color, with Classic's colors.
- Classic's colors are changed where they hid something: points were black on dark walls, and some skies and blocks had the color of the bubbles or enemies in front of them.
- Each game saves the password of the last round or stage. The PASSWORD screen opens with it filled in.

## Make the ROM

No ROMs are included. The [converter page](https://thisjustin816.github.io/bubblebobbledx/) makes the ROM in the browser
from the three original, unpatched ROMs. It uploads nothing.

The page is in [`docs/`](docs/). To run it on a computer instead:

```
python3 -m http.server -d docs
```

Then open <http://localhost:8000>.

| Original ROM | md5 |
|---|---|
| Classic Bubble Bobble (USA) | `4bc8467ed91a94ba23648706b551cef5` |
| Bubble Bobble (USA, Europe) | `11c49d405eef2174d9c14682204bb458` |
| Bubble Bobble Part 2 (USA, Europe) | `8bbb9ba0d72548706e4e5eba1b3a9fe1` |

The result is 2 MiB with md5 `0e17c45a2d43fbd1d6158345f261fb1b`, for an ordinary MBC5 cartridge with 32 KiB of
battery-backed RAM. It is for the Game Boy Color and compatible consoles only: a Game Boy shows a message instead.

## Cover and label

[`docs/art/`](docs/art/) has a cover for an emulator's game library and a cartridge label that prints at 42 x 37 mm.

The picture is the box art of Classic Bubble Bobble, published by Metro3D, with DX added to the title. The artist's
name is not known. Bubble Bobble is Taito's, and the Game Boy Color name and logo are Nintendo's. The cover and label
are fan-made, and the code on the label is made up.

## Build from source

Needs Python 3 with NumPy, and RGBDS 0.9.0. The patches of the separate games, and the color code that this shares with
them, are in the submodule `homebrew-patches`:

```
git clone --recurse-submodules https://github.com/thisjustin816/bubblebobbledx
```

`build.py` starts from the patched ROMs and refuses any other:

| Patched ROM | md5 |
|---|---|
| Classic Bubble Bobble v1.1 | `60c24799d14a1c80ad65eaf0b3be9cd7` |
| Bubble Bobble v1.1 | `a1fa04fbb40b9a3f9843975266793efc` |
| Bubble Bobble Part 2 v1.3 | `e63eddf4fe4310050df158dac36a3276` |

```
python3 src/build.py classic.gbc bubble1.gb bubble2.gb -o "Bubble Bobble DX.gbc"
```

After a change, make the converter page's patch again from the three original ROMs, and update the md5 above:

```
python3 src/converter.py classic.gbc bubble1.gb bubble2.gb
```

The page's `convert.js`, `page.js` and `page.css` are copies from [gb-patch-tools](https://github.com/thisjustin816/gb-patch-tools).
Change them there, then copy them with `python3 homebrew-patches/common/web/copy_page.py docs`.

## Tested

In SameBoy 1.0.5 as a Game Boy Color. The version before the menu music also ran on a ModRetro Chromatic. `verify.py` plays a
game from the ROM beside its patched ROM, with the same buttons and random numbers, and
compares the two every frame:

```
git clone --branch v1.0.5 https://github.com/LIJI32/SameBoy
make -C SameBoy bootroms
python3 src/verify.py SameBoy classic.gbc bubble1.gb bubble2.gb
```

It also needs clang. The ROMs are the patched ones. Name one or more of the checks
below to run only those, and use `--rounds 1-20` or `--frames 300` to change how much of them is played.

| Check | Compared |
|---|---|
| `music` | The sound writes of the title screen and the menu with those of the games, for seven seconds of each music |
| `classic` | All memory, the picture, sound writes and the save |
| `part1`, all 100 rounds | Work memory, video memory, sound writes and the save, that every character is drawn and every bubble is whole or has no room, and the palettes |
| `columns` | That Part 1 draws every tile of a column that starts late |
| `part2`, all 80 stages | Work memory at the end of each frame's logic, the sprites, then video memory, the save, the order of the sprites, that each background tile has its own palette, and that at most 1% of the frames are slow |
| `saves` | That a game changes its own save memory only |
| `passwords`, every round that can be reached | That the PASSWORD screen opens with the saved password, that it starts that round, that the round saves itself again, and that this still works after the power has been off. Also a new game on an empty cartridge and on one full of zeros or random bytes |

A second test makes the ROM with the converter page's own code, from the original ROMs in a folder:

```
ORIGINALS=folder node --test tests/convert.test.mjs
```

[NOTES.md](NOTES.md) covers how it works and what differs from the originals.
