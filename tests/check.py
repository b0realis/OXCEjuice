"""Compare two OXCE test executables. All game writes go to a temporary profile."""
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from typing import NamedTuple


class Shot(NamedTuple):
    hits: int
    damage: int
    xp: int
    tu: int
    frames: int
    off_map: int
    killed: int
    broken: int
    blasts: int
    units: int
    items: int
    splash: int
    seed: int


def run(exe, count=7, mode=0, shots=48, near=False, skip=False, burst=False, lethal=False,
        extra="", trail="", sounds=None, stereo=False, hit_frame=26, speed=0, wall=False,
        offset=0, payload=False):
    # Both builds get identical rules, including a non-default choke for mode 1.
    clip = f"    shotgunPellets: {count}\n    shotgunBehavior: {mode}\n"
    clip += extra
    if lethal:
        clip += "    power: 250\n"
    if mode:
        clip += "    shotgunSpread: 65\n  - type: STR_RIFLE\n    shotgunChoke: 80\n"
    rules.write_text("items:\n  - type: STR_RIFLE_CLIP\n" + clip)
    env = dict(os.environ, HOME=str(profile), XDG_DATA_HOME=str(profile),
               XDG_CONFIG_HOME=str(config), SDL_VIDEODRIVER="dummy", SDL_AUDIODRIVER="dummy",
               TEST_SPEED=str(speed), TEST_WALL=str(int(wall)), TEST_OFFSET=str(offset),
               TEST_PAYLOAD=str(int(payload)), TEST_COUNT=str(count), TEST_SHOTS=str(shots), TEST_NEAR=str(int(near)),
               TEST_SKIP=str(int(skip)), TEST_BURST=str(int(burst)), TEST_LETHAL=str(int(lethal)))
    env.update(TEST_TRAIL=trail, TEST_STEREO=str(int(stereo)), TEST_HIT_FRAME=str(hit_frame),
               TEST_SOUND_22=str(sounds[0] if sounds else -1), TEST_SOUND_13=str(sounds[1] if sounds else -1))
    command = [exe, "-data", str(exe.parent) + "/", "-user", str(profile) + "/",
               "-config", str(config) + "/", "-master", "xcom1"]
    output = subprocess.check_output(command, cwd=exe.parent, env=env, text=True, timeout=90)
    rows = [Shot(*map(int, row.split())) for row in output.splitlines()]
    if len(rows) != shots:
        raise RuntimeError(f"Expected {shots} results, got {len(rows)}")
    return rows


def compare(normal, skipped):
    for seed, (a, b) in enumerate(zip(normal, skipped), 10001):
        if a._replace(frames=b.frames) != b:
            raise RuntimeError(f"Comparison failed for seed {seed}: {a} vs {b}")


def check_effects(patched):
    # A tight group at three tiles gives four quiet impacts and one normal sound.
    tight = ("    shotgunPelletSprite: 1\n    shotgunSpread: 0\n"
             "  - type: STR_RIFLE\n    accuracySnap: 500\n")
    # Expected counts in the mixer for the UFO rifle (22) and cannon (13).
    cases = [
        ("", (5, 0), 26),
        ("hitSound: 13", (0, 5), 26),
        ("shotgunPelletSound: 13", (1, 4), 26),
        ("shotgunPelletSound: -1", (1, 0), 26),
        ("shotgunPelletVolume: 0", (1, 0), 26),
        ("shotgunPelletSoundLimit: 0", (1, 0), 26),
        ("shotgunPelletSoundLimit: 2", (3, 0), 26),
        ("shotgunPelletHitAnimation: 36", (5, 0), 36),
        ("shotgunPelletHitAnimation: -1", (5, 0), -1),
    ]
    for stereo in (False, True):
        for rule, sounds, frame in cases:
            run(patched, shots=1, near=True, extra=f"    {rule}\n" + tight,
                sounds=sounds, stereo=stereo, trail="STR_RIFLE", hit_frame=frame)
    # Even an oversized limit cannot fill all of OXCE's free mixer channels.
    run(patched, count=12, shots=1, near=True, sounds=(9, 0),
        extra="    shotgunPelletSoundLimit: 999\n" + tight)

    # On seed 10001 the camera follows a secondary pellet. It keeps the pistol trail.
    custom = ("    shotgunPelletSprite: 1\n    shotgunPelletSound: [13, 19]\n"
              "    shotgunPelletVolume: 35\n    shotgunPelletSoundLimit: 2\n"
              "    shotgunPelletHitAnimation: 36\n")
    run(patched, shots=1, extra=custom, trail="STR_PISTOL")
    run(patched, shots=1, extra="    bulletSprite: 1\n", trail="STR_PISTOL")
    for count in (0, 1, 7):
        case = dict(count=count, shots=12, burst=True, near=True)
        if run(patched, **case) != run(patched, extra=custom, **case):
            raise RuntimeError(f"Presentation rules changed combat for {count} pellets")
    print("Pellet trails, mono and stereo, sound limits, impact animations and combat parity passed")


def check_timing(patched):
    # The simulation clock uses distance. Audio, trails and frame grouping
    # must leave both the combat results and the next combat roll unchanged.
    for mode in (0, 1):
        reference = run(patched, mode=mode, skip=True)
        for speed in (2, 6, 20):
            played = run(patched, mode=mode, speed=speed)
            if not any(row.frames > 1 for row in played):
                raise RuntimeError(f"No flight at speed {speed}")
            compare(reference, played)
        effects = ("    vaporColorSurface: 1\n    vaporDensitySurface: 2\n"
                   "    vaporProbabilitySurface: 100\n    bulletSpeed: 65\n")
        compare(reference, run(patched, mode=mode, extra=effects))
    print("Both spreads passed at three speeds and with fast vapour trails, including RNG state")


def special_rule(limit):
    return "" if limit is None else f"    shotgunSpecialPellets: {limit}\n"


def check_terrain(stock, patched):
    def fire(exe, limit=None, staggered=False, power=60, explosive=False, **playback):
        # The wall lies five tiles down a straight lane. The third path in
        # the wider spread reaches the wall strictly after the first group.
        count, accuracy, spread = (9, 155, 20) if staggered else (7, 500, 0)
        effect = "    damageType: 3\n    blastRadius: 2\n    hitAnimation: 0\n" if explosive else ""
        ruleset = (effect + f"    power: {power}\n    damageAlter:\n      RandomType: 3\n"
                   f"    shotgunSpread: {spread}\n" + special_rule(limit)
                   + f"  - type: STR_RIFLE\n    accuracySnap: {accuracy}\n")
        return run(exe, count=count, shots=1, wall=True, extra=ruleset, **playback)

    before = fire(stock)[0]
    if not before.broken or not before.hits:
        raise RuntimeError(f"Stock wall fixture did not reproduce tunnelling: {before}")
    for staggered, limit, power, broken, hits in [
        (False, None, 60, 1, 0),  # simultaneous contacts cannot open a path for each other
        (True, None, 2, 0, 0),    # solid wall
        (True, 0, 60, 1, 0),      # every endpoint locked
        (True, 2, 60, 1, 0),      # third pellet ordinary
        (True, 3, 60, 1, 1),      # third pellet special
        (True, None, 60, 1, 1),   # omitted means all
    ]:
        case = dict(limit=limit, staggered=staggered, power=power)
        for explosive in (False, True):
            played = fire(patched, speed=2, explosive=explosive, **case)
            compare(played, fire(patched, skip=True, explosive=explosive, **case))
            if (played[0].broken, played[0].hits) != (broken, hits):
                raise RuntimeError(f"Wrong wall result for {case}, explosive={explosive}: {played[0]}")
    print(f"Wall passed, simultaneous rear hits {before.hits} stock, 0 patched. Later special hit passed")


def check_payloads(stock, patched):
    # A tight group keeps every impact within range of the same bystander.
    # Count the actual units and items in battle, then check for splash damage.
    payload = """    damageType: 3
    blastRadius: 2
    damageAlter:
      RandomType: 3
      ToTile: 0
    power: 18
    hitAnimation: 0
    spawnUnit: STR_SECTOID_SOLDIER
    spawnUnitChance: 100
    spawnItem: STR_SMOKE_GRENADE
    spawnItemChance: 100
    shotgunSpread: 0
"""
    aim = "  - type: STR_RIFLE\n    accuracySnap: 500\n"
    single = dict(shots=1, count=1, near=True, extra=payload + aim, payload=True)
    if run(stock, **single) != run(patched, **single):
        raise RuntimeError("Single explosive pellet changed")
    for count, limit, expected in [
        (1, 0, 0), (5, 0, 0), (5, 1, 1), (10, 3, 3),
        (5, None, 5), (5, -1, 5), (5, 99, 5),
    ]:
        ruleset = payload + special_rule(limit) + aim
        case = dict(shots=1, count=count, near=True, extra=ruleset, payload=True)
        played = run(patched, speed=2, **case)
        compare(played, run(patched, skip=True, **case))
        result = played[0]
        if (result.hits != count or result.xp != min(count, 2) or (result.splash > 0) != bool(expected)
                or (result.blasts, result.units, result.items) != (expected,) * 3):
            raise RuntimeError(f"Wrong payload for {limit} special pellets: {result}")

    # The aimed pellet leaves the map on this seed. Its role cannot migrate.
    item = "    spawnItem: STR_SMOKE_GRENADE\n    spawnItemChance: 100\n"
    lead = run(patched, shots=1, extra=special_rule(1) + item)[0]
    all_special = run(patched, shots=1, extra=item)[0]
    if not lead.hits or lead.items or not all_special.items:
        raise RuntimeError(f"Off-map payload error: {lead}, {all_special}")
    print("Mixed blasts, splash, unit and item spawning, spawn immunity and off-map roles passed")


def check(stock, patched):
    # The first New Battle generates and saves the squad. Replay this same squad in both builds.
    run(stock, count=0, shots=1)
    for count in (0, 1):
        for burst in (False, True):
            case = dict(count=count, burst=burst, shots=16)
            if run(stock, **case) != run(patched, **case):
                raise RuntimeError(f"Changed control {case}")
    print("Ordinary rifle and single-pellet controls passed")
    for mode in (0, 1):
        before = run(stock, mode=mode)
        after = run(patched, mode=mode)
        rescued = sum(a.off_map and not a.hits and b.hits > 0 for a, b in zip(before, after))
        if not rescued or not any(row.frames > 1 for row in after):
            raise RuntimeError(f"Missing flight or secondary hits in mode {mode}")
        if any(a.tu != b.tu for a, b in zip(before, after)):
            raise RuntimeError("Shot cost changed")
        compare(after, run(patched, mode=mode, skip=True))
        for burst in (False, True):
            case = dict(mode=mode, near=True, burst=burst, shots=16 if burst else 48)
            compare(run(patched, **case), run(patched, skip=True, **case))
        print(f"Mode {mode} passed, {rescued} off-map misses recovered")
    lethal = dict(lethal=True, shots=1)
    original, fixed = run(stock, **lethal)[0], run(patched, **lethal)[0]
    if not original.off_map or original.hits or not fixed.killed:
        raise RuntimeError("Secondary pellet failed to resolve a fatal hit")
    print("Secondary-pellet kill passed")
    check_effects(patched)
    check_timing(patched)
    check_terrain(stock, patched)
    check_payloads(stock, patched)


if __name__ == "__main__":
    if len(sys.argv) != 4:
        sys.exit("Usage: check.py STOCK_TEST PATCHED_TEST UFO_DIRECTORY")
    stock, patched, ufo = [Path(p).resolve(strict=True) for p in sys.argv[1:]]
    with tempfile.TemporaryDirectory() as tmp:
        profile = Path(tmp)
        config = profile / "config"
        config.mkdir()
        (profile / "UFO").symlink_to(ufo, target_is_directory=True)
        mod = profile / "mods/ShotgunTest"
        shutil.copytree(Path(__file__).resolve().parents[1] / "test-mod/ShotgunTest", mod)
        rules = mod / "Ruleset/shotgun_test.rul"
        (config / "options.cfg").write_text(
            "mods:\n  - active: true\n    id: xcom1\n  - active: true\n    id: ShotgunTest\n")
        check(stock, patched)
