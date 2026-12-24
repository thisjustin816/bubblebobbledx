#!/usr/bin/env python3
"""Play each game of the collection beside its original in SameBoy's core and compare them.

    python3 verify.py SAMEBOY CLASSIC PART1 PART2 [classic] [part1] [columns] [part2] [saves] [passwords]
                      [--rounds 1-20] [--games 0-2] [--frames 300]

SAMEBOY is a SameBoy 1.0.5 source folder in which `make bootroms` has run. Both ROMs of a pair get the same buttons and the same
random numbers. The comparison stops them at the same point of their own code once a frame."""
import argparse
import random
import tempfile
from pathlib import Path

import numpy as np

import build
import bb2compare
import compare
import part1
import part2
from sameboy import DOWN, FRAME, LEFT, OAM, RAM, RIGHT, START, VRAM, A, B, CART, Machine, Pair, compile_core
from tools import BANK

SRAM = 0x2000


def choose(machine, game):
    """Start a game from the collection's menu."""
    machine.hold(0, 400)
    machine.hold(START, 4)               # the title screen
    machine.hold(0, 30)
    for _ in range((game - 1) % 3):      # the menu lists Part 1, Part 2 and Classic
        machine.hold(DOWN, 4)
        machine.hold(0, 4)
    machine.hold(A, 4)
    machine.press(0)


class Game(Pair):
    """A game on its own and in the collection."""

    def __init__(self, original, collection, game, hooks, save=b""):
        self.bank = game * SRAM
        own, port = Machine(original, save), Machine(collection, save, self.bank)
        choose(port, game)
        super().__init__(own, port, hooks)

    def save_differs(self):
        port = self.port.memory(CART)
        others = np.delete(port, np.s_[self.bank:self.bank + SRAM])
        return (self.own.memory(CART)[:SRAM] != port[self.bank:self.bank + SRAM]).any() or (others != 0xFF).any()


def part1_pair(roms, collection, number):
    """Part 1 and its copy, at the start of a round."""
    offset = part1.BASE * BANK
    pair = Game(roms[1], collection, 1, (compare.HOOKS, [offset + hook for hook in compare.HOOKS]), compare.save(number))
    compare.start(pair, number)
    return pair


def play_part1(roms, collection, _, args):
    for number in args.rounds or range(1, 101):
        pair = part1_pair(roms, collection, number)
        frames = compare.length(number, args.frames)
        waited = compare.play(pair, number, frames, compare.redrawn(roms[1]))
        if pair.save_differs():
            raise AssertionError(f"round {number}: the save differs")
        print(f"part 1, round {number}: {frames} frames equal; {waited} bubbles waited a frame", flush=True)
        pair.close()


def columns(roms, collection, _, args):
    pair = part1_pair(roms, collection, 4)
    print(f"columns: every tile drawn, {compare.columns(pair, compare.redrawn(roms[1]))} full columns that came late in the original", flush=True)
    pair.close()


def classic(roms, collection, _, args):
    """Everything must be equal: this is the same code at the same address."""
    for seed in range(2):
        pair = Game(roms[0], collection, 0, ((0x2E0,), (0x2E0,)))
        pair.run()
        pick, held = random.Random(seed), 0
        for frame in range(args.frames * 20):
            if frame % 16 == 0 and frame < 1500:
                held = pick.choice((START, A))
            elif frame % 16 == 0:
                held = pick.choice((LEFT, RIGHT, 0)) | pick.choice((A, B, 0, A | B)) | (START if pick.random() < 0.02 else 0)
            for machine in pair.machines:
                machine.sound()
            pair.step(held if frame % 16 < 10 else 0)
            for kind in (RAM, VRAM, OAM):
                if len(pair.differences(kind)):
                    raise AssertionError(f"frame {frame}: memory {kind} differs")
            if (pair.own.screen() != pair.port.screen()).any() or not np.array_equal(pair.own.sound(), pair.port.sound()):
                raise AssertionError(f"frame {frame}: picture or sound differs")
        if pair.save_differs():
            raise AssertionError("the save differs")
        print(f"classic, input {seed}: {frame + 1} frames equal", flush=True)
        pair.close()


def play_part2(roms, collection, names, args):
    for number in args.rounds or range(1, 81):
        pair = Game(roms[2], collection, 2, (bb2compare.HOOKS, (names["R_0220"], names["R_021A"])), bb2compare.save(number))
        bb2compare.start(pair, number)
        before, after = bb2compare.play(pair, number, args.frames, roms[2])
        if pair.save_differs():
            raise AssertionError(f"stage {number}: the save differs")
        print(f"part 2, stage {number}: {args.frames} frames equal; slow frames: {before} before, {after} after", flush=True)
        pair.close()


def saves(_, collection, __, args):
    """One cartridge, switched off between games: a game may change its own SRAM bank only."""
    cart, pick = b"\xff" * 4 * SRAM, random.Random(5)
    for game in (0, 1, 2, 1, 0, 2):
        machine = Machine(collection, cart)
        choose(machine, game)
        for turn in range(args.frames):
            menu = turn < args.frames // 2
            machine.hold(pick.choice((START, START, A, DOWN) if menu else (LEFT, RIGHT, A, B, START)), 8)
            machine.hold(0, 8)
        after = machine.memory(CART).tobytes()
        changed = [bank for bank in range(4) if after[bank * SRAM:(bank + 1) * SRAM] != cart[bank * SRAM:(bank + 1) * SRAM]]
        if not set(changed) <= {game}:
            raise AssertionError(f"game {game} changed SRAM banks {changed}")
        print(f"saves: game {game} changed SRAM banks {changed}", flush=True)
        cart = after
        machine.close_machine()


# Classic has 60 rounds on the first route. The doors to the other two lead to these, and the game refuses a password for any
# other. A round's number here is 60 * route + round, with the first route 0.
CLASSIC_ROUNDS = (*range(1, 61), *range(62, 112), *range(146, 155), *range(163, 172))


def classic_save(number):
    """The save memory after starting a round."""
    route, place = divmod(number - 1, 60)
    return bytes((0xB0, 0xB1, route, place, route + place ^ 0xA5))


def part2_title(machine):
    for _ in range(3000):
        if machine.peek(0xC103) | machine.peek(0xC104) << 8 == bb2compare.TITLE:
            machine.hold(0, 30)
            return
        machine.hold(0, 1)
    raise AssertionError("Part 2's title screen never came")


# For each game: its rounds, its save, the round that is being played, the buttons and frames from the menu to the PASSWORD
# screen, from there into the round, and from the menu into a new game
PASSWORDS = (
    (CLASSIC_ROUNDS, classic_save, lambda machine: 60 * machine.peek(0xC04E) + machine.peek(0xC04F) + 1,
     ((0, 600), *((START, 4), (0, 90)) * 3, (DOWN, 4), (0, 20), (A, 4), (0, 60)), ((A, 4), (0, 300)),
     ((0, 600), *((START, 4), (0, 90)) * 6, (0, 300))),
    (range(1, 101), compare.save, lambda machine: machine.peek(0xC200) + 1,
     (*((0, 55), (START, 5)) * 11, (0, 55), (DOWN, 5), (0, 30), (START, 5), (0, 490)), ((A, 4), (0, 150), (START, 5), (0, 300)),
     (*((0, 55), (START, 5)) * 11, (0, 55), (START, 5), (0, 900))),
    (range(1, 81), bb2compare.save, lambda machine: machine.peek(0xC10D),
     (part2_title, (START, 5), (0, 40), (DOWN, 5), (0, 30), (START, 5), (0, 100)), ((START, 5), (0, 200), (START, 5), (0, 200), (START, 5)),
     (part2_title, (START, 5), (0, 40), (START, 5), (0, 200), (START, 5))),
)


def passwords(_, collection, __, args):
    """Start every round from its saved password, turn the power off, and start it again from what the round saved. The save is
    erased once the PASSWORD screen has read it, so each round has to write it again."""
    pick = random.Random(7)

    def play(cart, game, number, *parts):
        """Return the round that starts, and the cartridge's memory when the power goes off."""
        machine = Machine(collection, cart)
        choose(machine, game)
        for part in parts:
            for keys in part:
                if callable(keys):
                    keys(machine)
                else:
                    machine.hold(*keys)
            if part is parts[0] is not parts[-1]:
                machine.memory(CART)[game * SRAM:(game + 1) * SRAM] = 0xFF
        save = PASSWORDS[game][1](number)
        for frame in range(1500):       # Part 2, and Classic before round 1, tell their story first. Classic's bosses wait for A.
            if machine.memory(CART)[game * SRAM:][:len(save)].tobytes() == save and PASSWORDS[game][2](machine) == number:
                break
            machine.hold(A if frame % 60 < 4 else 0, 1)
        result = PASSWORDS[game][2](machine), machine.memory(CART).tobytes()
        machine.close_machine()
        return result

    def expect(what, found, game, number, others):
        """Only this game's save may differ from the cartridge's memory at power on."""
        kept = PASSWORDS[game][1](number)
        want = others[:game * SRAM] + kept + others[game * SRAM + len(kept):]
        if found[1] != want:
            wrong = [at for at in range(len(want)) if found[1][at] != want[at]]
            raise AssertionError(f"game {game}, {what}: {len(wrong)} bytes of the save memory are wrong, first at ${wrong[0]:04X}: "
                                 f"{found[1][wrong[0]]:02X}, not {want[wrong[0]]:02X}")
        if found[0] != number:
            raise AssertionError(f"game {game}, {what}: round {found[0]} started, not {number}")

    for game, (all_rounds, save, _, screen, accept, new_game) in enumerate(PASSWORDS):
        if args.games and game not in args.games:
            continue
        numbers = [number for number in all_rounds if not args.rounds or number in args.rounds]
        for number in numbers:
            cart = b"".join((save if at == game else one[1])(number if at == game else pick.choice(one[0])).ljust(SRAM, b"\xff")
                            for at, one in enumerate(PASSWORDS)) + b"\xff" * SRAM
            found = play(cart, game, number, screen, accept)
            expect(f"round {number}", found, game, number, cart)
            expect(f"round {number} after the power was off", play(found[1], game, number, screen, accept), game, number, cart)
        print(f"passwords: game {game}, rounds checked: {len(numbers)}, all right", flush=True)
        if args.rounds and 1 not in args.rounds:
            continue
        for what, blank in (("a new cartridge", b"\xff"), ("a cartridge of zeros", b"\0"), ("random memory", None)):
            cart = pick.randbytes(4 * SRAM) if blank is None else blank * 4 * SRAM
            found = play(cart, game, 1, new_game)
            expect(f"a new game on {what}", found, game, 1, cart)
            cart = cart[:game * SRAM] + save(1).ljust(SRAM, b"\xff") + cart[(game + 1) * SRAM:]
            expect(f"round 1 on {what}, after the power was off", play(found[1], game, 1, screen, accept), game, 1, cart)
        print(f"passwords: game {game}, new cartridges all right", flush=True)


# For each music: the ROM, where its routine that chooses a music starts, which call of it is the one, and the frames in which to
# press START on the way there. The last column is the button that brings it up in the collection.
MUSIC = (("the title screen", 0, 0x24, 0x4076, 4, (), 0),
         ("Part 1", 1, 7, 0x441B, 6, (600, 900, 1100, 1400, 1700), START),
         ("Part 2", 2, 7, 0x4049, 5, (600, 900, 1200), DOWN),
         ("Classic", 0, 0x24, 0x4076, 9, (700, 760, 900, 1000, 1200), DOWN),
         ("Part 1 again", 1, 7, 0x441B, 6, (600, 900, 1100, 1400, 1700), DOWN))
MUSIC_BANKS = {0: 0, 1: part1.BASE, 2: part2.FIRST_BANK}


def music(roms, collection, names, args):
    """The menu plays the games' own music, at their speed, until the game's first sound effect."""
    frames = 420
    port = Machine(collection)
    for what, game, bank, routine, call, presses, button in MUSIC:
        own = Machine(roms[game])
        own.add_hook(bank * BANK + routine - BANK)
        calls, frame = 0, 0
        while calls < call:
            own.press(START * any(start <= frame < start + 5 for start in presses))
            if own.run(0, FRAME):
                calls += 1
            else:
                frame += 1
            if frame > 3000:
                raise AssertionError(f"the music of {what} never came")
        own.press(0)
        hook = port.add_hook((MUSIC_BANKS[game] + bank) * BANK + routine - BANK)
        port.press(button)
        if not port.run(hook, 600 * FRAME):
            raise AssertionError(f"no music for {what}")
        writes = []
        for machine in (own, port):
            machine.sound()
            machine.press(0)
            machine.run(-1, frames * FRAME)
            writes.append(machine.sound().tolist())
        # The first few writes depend on what played before, and the last frame may be cut off
        length = max(map(len, writes)) - 40
        starts = [(i, j) for i in range(20) for j in range(20) if min(len(writes[0]) - i, len(writes[1]) - j) >= length]
        if length < 200 or not any(writes[0][i:i + length] == writes[1][j:j + length] for i, j in starts):
            raise AssertionError(f"the music of {what} differs: {len(writes[0])} sound writes, {len(writes[1])} in the collection")
        print(f"music: {what}, {length} equal sound writes", flush=True)
        own.close_machine()
    port.close_machine()


CHECKS = {"music": music, "classic": classic, "part1": play_part1, "columns": columns, "part2": play_part2, "saves": saves, "passwords": passwords}


def rounds(text):
    first, _, last = text.partition("-")
    return range(int(first), int(last or first) + 1)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("sameboy", type=Path)
    parser.add_argument("roms", nargs=3)
    parser.add_argument("checks", nargs="*", help="any of " + ", ".join(CHECKS) + "; all by default")
    parser.add_argument("--rounds", type=rounds, help="for part1, part2 and passwords")
    parser.add_argument("--games", type=rounds, help="for passwords: 0 is Classic, 1 Part 1 and 2 Part 2; all by default")
    parser.add_argument("--frames", type=int, default=300)
    args = parser.parse_args()
    unknown = set(args.checks) - set(CHECKS)
    if unknown:
        parser.error(f"unknown check: {', '.join(unknown)}")
    roms = build.load(args.roms)
    with tempfile.TemporaryDirectory() as folder:
        work = Path(folder)
        compile_core(args.sameboy, work)
        (work / "rom").mkdir()
        collection, names = build.combine(*roms, work / "rom")
        for name in args.checks or CHECKS:
            CHECKS[name](roms, collection, names, args)
    print("ALL PASS")


if __name__ == "__main__":
    main()
