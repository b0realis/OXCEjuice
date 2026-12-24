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
    stun: int
    seed: int
    throwing: int


def run(exe, count=7, mode=0, shots=48, near=False, skip=False, burst=False, lethal=False,
        extra="", trail="", sounds=None, stereo=False, hit_frame=26, speed=0, wall=False,
        offset=0, payload=False, scene="", drums=0, timings=None,
        weapon="STR_RIFLE", ammo="STR_RIFLE_CLIP", master="xcom1", expected_error=None):
    # Both builds get identical rules, including a non-default choke for mode 1.
    clip = f"    shotgunPellets: {count}\n    shotgunBehavior: {mode}\n"
    clip += extra
    if mode:
        clip += "    shotgunSpread: 65\n  - type: STR_RIFLE\n    shotgunChoke: 80\n"
    rules.write_text(f"items:\n  - type: {ammo}\n" + clip)
    env = dict(os.environ, HOME=str(profile), XDG_DATA_HOME=str(profile),
               XDG_CONFIG_HOME=str(config), SDL_VIDEODRIVER="dummy", SDL_AUDIODRIVER="dummy",
               TEST_WEAPON=weapon, TEST_AMMO=ammo, TEST_DRUMS=str(drums), TEST_TIMING=str(int(timings is not None)),
               TEST_SPEED=str(speed), TEST_WALL=str(int(wall)), TEST_OFFSET=str(offset),
               TEST_SCENE=scene, TEST_PAYLOAD=str(int(payload)), TEST_COUNT=str(count), TEST_SHOTS=str(shots), TEST_NEAR=str(int(near)),
               TEST_SKIP=str(int(skip)), TEST_BURST=str(int(burst)), TEST_LETHAL=str(int(lethal)))
    env.update(TEST_TRAIL=trail, TEST_STEREO=str(int(stereo)), TEST_HIT_FRAME=str(hit_frame),
               TEST_SOUND_22=str(sounds[0] if sounds else -1), TEST_SOUND_13=str(sounds[1] if sounds else -1))
    command = [exe, "-data", str(exe.parent) + "/", "-user", str(profile) + "/",
               "-config", str(config) + "/", "-master", master]
    if expected_error:
        # A ruleset error disables the mod. Restore it for the next fixture.
        options = config / "options.cfg"
        saved = options.read_bytes()
        try:
            result = subprocess.run(command, cwd=exe.parent, env=env, text=True, timeout=90,
                                    capture_output=True)
            if result.returncode != 1 or expected_error not in result.stderr:
                raise RuntimeError(f"Expected {expected_error}, got {result.returncode}: {result.stderr}")
        finally:
            options.write_bytes(saved)
        return []
    output = subprocess.check_output(command, cwd=exe.parent, env=env, text=True, timeout=90)
    rows = []
    for line in output.splitlines():
        if timings is not None and line.startswith("shot_ns "):
            timings.append(int(line.split()[1]))
        else:
            rows.append(Shot(*map(int, line.split())))
    if timings is not None and len(timings) != shots:
        raise RuntimeError("Missing shot timings")
    if len(rows) != shots:
        raise RuntimeError(f"Expected {shots} results, got {len(rows)}")
    return rows


def compare(normal, skipped):
    if len(normal) != len(skipped):
        raise RuntimeError("Unequal sample counts")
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
    run(patched, shots=1, scene="impactVisibility")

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


def check_guidance(exe, count, pierce):
    # A click on the carrier must skip the final leg too. Its vapour must
    # not consume any of the random rolls used to aim or resolve that leg.
    case = dict(scene="guided", count=count, speed=2, wall=pierce, shots=1)
    ammo = ("    power: 40\n    shotgunSpread: 0\n"
            "    damageAlter:\n      RandomType: 3\n      ToTile: 1.0\n")
    if pierce:
        ammo += "    pierceType: 1\n"
    trail = "    vaporColorSurface: 1\n    vaporDensitySurface: 2\n    vaporProbabilitySurface: 100\n"
    aim = "  - type: STR_RIFLE\n    accuracySnap: 500\n"
    normal = run(exe, extra=ammo + aim, **case)
    once = run(exe, extra=ammo + aim, skip=2, **case)
    repeated = run(exe, extra=ammo + aim, skip=True, **case)
    compare(normal, once)
    if once != repeated or normal[0].frames <= once[0].frames or not normal[0].hits:
        raise RuntimeError(f"Guided flight failed: {normal}, {once}, {repeated}")
    if run(exe, extra=ammo + trail + aim, **case) != normal:
        raise RuntimeError("Carrier vapour changed a guided shot")
    compare(normal, run(exe, extra=ammo + trail + aim, skip=2, **case))


def check_limits(patched):
    # Exercise the loader without firing an enormous volley.
    for count in (-1, 4097):
        run(patched, count=count, shots=0, expected_error="Invalid shotgunPellets for STR_RIFLE_CLIP")
    run(patched, count=4096, shots=0)


def special_rule(limit):
    return "" if limit is None else f"    shotgunSpecialPellets: {limit}\n"


def fire_at_wall(exe, limit=None, staggered=False, power=60, explosive=False, follow=None,
                 piercing="", **playback):
    # The wall lies five tiles down a straight lane. The third path in
    # the wider spread reaches the wall strictly after the first group.
    count, accuracy, spread = (9, 155, 20) if staggered else (7, 500, 0)
    effect = "    damageType: 3\n    blastRadius: 2\n    hitAnimation: 0\n" if explosive else ""
    if follow is not None:
        effect += f"    shotgunFollowThrough: {str(follow).lower()}\n"
    ruleset = (effect + piercing + f"    power: {power}\n    damageAlter:\n      RandomType: 3\n"
               f"    shotgunSpread: {spread}\n" + special_rule(limit)
               + f"  - type: STR_RIFLE\n    accuracySnap: {accuracy}\n")
    return run(exe, count=count, shots=1, wall=True, extra=ruleset, **playback)


def check_terrain(stock, patched):
    # Ctrl may change the aim point. Both aim points hit the same wall in
    # this tight group. Skip flight to count all sprites before they expire.
    for scene in ("aimWall", "forceWall"):
        result = run(patched, count=100, shots=1, wall=True, skip=True, scene=scene,
                     extra="    power: 60\n    shotgunSpread: 0\n    damageAlter:\n"
                           "      RandomType: 3\n  - type: STR_RIFLE\n    accuracySnap: 500\n")[0]
        if not result.broken or result.hits:
            raise RuntimeError(f"Unexpected cover result for {scene}: {result}")
    before = fire_at_wall(stock)[0]
    if not before.broken or not before.hits:
        raise RuntimeError(f"Stock wall fixture did not reproduce tunnelling: {before}")
    for staggered, limit, follow, power, broken, hits in [
        (False, None, True, 60, 1, 0),   # simultaneous contacts stay blocked
        (True, None, True, 2, 0, 0),     # wall remains solid
        (True, None, None, 60, 1, 0),    # fixed stops by default
        (True, 3, False, 60, 1, 0),      # explicitly disabled
        (True, 0, True, 60, 1, 0),       # ordinary pellets never pass
        (True, 2, True, 60, 1, 0),       # third pellet ordinary
        (True, 3, True, 60, 1, 1),       # third pellet special
        (True, None, True, 60, 1, 1),    # omitted count means all
    ]:
        case = dict(limit=limit, staggered=staggered, power=power, follow=follow)
        for explosive in (False, True):
            # Keep flying long enough to watch the first hit on the wall.
            scene = "impactClock" if hits and not explosive else ""
            played = fire_at_wall(patched, speed=2, explosive=explosive, scene=scene, **case)
            compare(played, fire_at_wall(patched, skip=True, explosive=explosive, **case))
            if (played[0].broken, played[0].hits) != (broken, hits):
                raise RuntimeError(f"Wrong wall result for {case}, explosive={explosive}: {played[0]}")
    print(f"Wall passed, simultaneous rear hits {before.hits} stock, 0 patched. Later special hit passed")


def check_combined_wall(both):
    # The first pellet can breach this wall. The third arrives later.
    # A beam with just one point left can break the wall but cannot cross it.
    for kind, cap, special, follow, hits in [
        (2, 1,   2, True,  0),  # third is ordinary
        (2, 1,   3, False, 0),  # no crossing and no borrowing the opening
        (2, 1,   3, True,  1),  # only the third uses the opening
        (1, 125, 3, False, 1),  # only the first pays to cross
        (1, 125, 3, True,  2),  # both mechanisms in the same shell
    ]:
        ruleset = f"    pierceType: {kind}\n    piercePowerCap: {cap}\n"
        case = dict(limit=special, staggered=True, follow=follow, piercing=ruleset)
        played = fire_at_wall(both, speed=2, **case)
        compare(played, fire_at_wall(both, skip=True, **case))
        if (played[0].broken, played[0].hits) != (1, hits):
            raise RuntimeError(f"Wrong combined wall result for {case}: {played[0]}")
    print("Independent piercing and follow-through in the same shell passed")


def check_blast_targets(patched):
    # Deterministic damage in a clear lane. At 55 power the Reaper takes
    # 53 on the first blast, then 55 at ground zero after armour damage.
    # A hit per occupied tile would inflict 910 instead of 505 in the last case.
    for scene, count, special, power, radius, damage, splash, xp in [
        ("stairs", 3, 3, 55, 2, 164, 0, 2),  # a Sectoid in two vertical tiles
        ("pair", 3, 3, 18, 2, 53, 23, 3),    # two hostiles plus the extras' shared XP
        ("large", 3, 0, 55, 2, 127, 0, 2),   # direct damage control
        ("large", 3, 1, 55, 2, 135, 0, 2),
        ("large", 3, 3, 55, 2, 163, 0, 2),
        ("large", 10, 3, 55, 2, 505, 0, 2),
        ("raisedReaper", 10, 3, 55, 2, 505, 0, 2),
        # Radius 4 reaches the Reaper's far corner first. Its near side must
        # still set the damage, exactly as it does at radius 3.
        ("flank", 2, 1, 55, 2, 108, 0, 2),
        ("flank", 2, 1, 55, 3, 108, 11, 3),
        ("flank", 2, 1, 55, 4, 108, 11, 3),
    ]:
        extra = (f"    power: {power}\n    damageAlter:\n      RandomType: 3\n      ToTile: 0\n"
                 f"    damageType: 3\n    blastRadius: {radius}\n    hitAnimation: 0\n"
                 + special_rule(special)
                 + "    shotgunSpread: 0\n  - type: STR_RIFLE\n    accuracySnap: 500\n")
        case = dict(scene=scene, shots=1, near=True, count=count, extra=extra)
        played = run(patched, speed=2, **case)
        compare(played, run(patched, skip=True, **case))
        hit = played[0]
        if (hit.hits, hit.damage, hit.splash, hit.xp) != (count, damage, splash, xp):
            raise RuntimeError(f"Unexpected exposure for {scene}, radius {radius}, {special} special: {hit}")
    print("Reaper, strongest exposure, raised floor, two enemies and XP passed")


def check_chain(patched):
    extra = ("    power: 60\n    damageAlter:\n      RandomType: 3\n"
             "    shotgunSpread: 0\n  - type: STR_RIFLE\n    accuracySnap: 500\n")
    case = dict(scene="chain", shots=1, extra=extra)
    played = run(patched, speed=2, **case)
    compare(played, run(patched, skip=True, **case))
    # Target is behind both panels. Only the terrain blast should reach it.
    if not played[0].broken or played[0].hits or played[0].damage <= 0:
        raise RuntimeError(f"Unexpected terrain chain: {played[0]}")
    # The target is outside the first drum's blast. Only a chain can reach it.
    for drums in (1, 2, 3):
        case = dict(drums=drums, shots=1, extra=extra)
        played = run(patched, speed=2, **case)
        compare(played, run(patched, skip=True, **case))
        hit = played[0]
        if hit.hits or not hit.broken or bool(hit.damage) != (drums > 1):
            raise RuntimeError(f"Unexpected result with {drums} drums: {hit}")
    print("Explosive panels, UFO drums and queue cleanup passed")


def check_interactions(exe, count, piercing):
    """Drive the same lane with pellets, a single penetrator or a mixed shell."""
    def fire(scene, power=10, cap=10, extra="", **options):
        ruleset = (f"    power: {power}\n    shotgunSpecialPellets: 1\n    shotgunSpread: 0\n"
                   f"    pierceType: {int(piercing)}\n    piercePowerCap: {cap}\n"
                   "    damageAlter:\n      RandomType: 3\n      ToTile: 1.0\n"
                   "  - type: STR_RIFLE\n    accuracySnap: 500\n" + extra)
        case = dict(count=count, shots=1, scene=scene, extra=ruleset, **options)
        played = run(exe, speed=2, **case)
        compare(played, run(exe, skip=True, **case))
        return played[0]

    # Replacing a weak wall at the same voxel must invalidate its old armour.
    wall = fire("replace", wall=True)
    fall = fire("fall")
    if wall.broken or wall.hits or fall.hits or fall.splash != (28 if count else 9):
        raise RuntimeError(f"Missed change during flight: {wall}, {fall}")

    # A true friendly is distinct from a mind-controlled hostile. No credit
    # for the former, even if killed behind a hostile by the same round.
    ally = fire("friendly", power=125, cap=125, near=True, lethal=True)
    if not ally.killed or ally.xp:
        raise RuntimeError(f"Friendly casualty: {ally}")
    if piercing:
        line = fire("allyKill", power=125, cap=500, near=True)
        if not line.killed or line.splash != 30 or line.xp != 1:
            raise RuntimeError(f"Mixed casualties: {line}")

    # Use OXCE's two-stat training and the actual awardExperience script.
    # Aimed pellet credit survives. Extras share one more point per stat.
    for percent in (0, 100, 200):
        script = ("    experienceTrainingMode: 10\narmors:\n  - type: SECTOID_ARMOR0\n"
                  f"    scripts:\n      awardExperience: return {percent};\n")
        hit = fire("training", power=20, cap=120, near=True, extra=script)
        expected = int(percent > 0) + (percent // 100 if count else 0)
        if hit.hits != (count or 1) or (hit.xp, hit.throwing) != (expected, expected):
            raise RuntimeError(f"Unexpected scripted XP at {percent}%: {hit}")
    print("Mid-flight replacement, collapse, friendly casualties and scripted XP passed")


def check_normal_pellets(patched):
    # Flat HE damage makes loss of the ammo's damageAlter immediately visible.
    def fire(special=2, normal_type=None, power=None, *, ammo="", weapon="",
             count=5, he=18, scene="", skip=False):
        ruleset = (f"    power: {he}\n    damageType: 3\n    blastRadius: 2\n    hitAnimation: 0\n"
                   "    damageAlter:\n      RandomType: 3\n      ToTile: 0\n    shotgunSpread: 0\n"
                   + special_rule(special) + ammo)
        if normal_type is not None:
            ruleset += f"    shotgunNormalDamageType: {normal_type}\n"
        if power is not None:
            ruleset += f"    shotgunNormalPower: {power}\n"
        ruleset += "  - type: STR_RIFLE\n    accuracySnap: 500\n" + weapon
        return run(patched, count=count, shots=1, near=True, extra=ruleset,
                   scene=scene, payload=not scene, skip=skip)[0]

    inherited = fire()
    parent = "    refNode:\n      shotgunNormalPower: 1\n      shotgunNormalDamageType: 6\n"
    if inherited != fire(power=18) or inherited != fire(2, -1, -1, ammo=parent):
        raise RuntimeError("Ordinary pellet inheritance or refNode reset failed")
    if fire(5) != fire(5, 6, 0) or fire(2, 6) != fire(2, 6, 18):
        raise RuntimeError("Special pellets changed or type-only override lost base power")
    # Keep the blast and bystander damage fixed while varying only the direct hits.
    for normal_type, power, damage, stun in [
        (None, None, 87, 14), (None, 4, 44, 5), (None, 0, 35, 5),
        (6, None, 35, 59), (6, 4, 35, 13), (1, 15, 71, 8),
    ]:
        shot = fire(2, normal_type, power)
        compare([shot], [fire(2, normal_type, power, skip=True)])
        if (shot.damage, shot.stun, shot.blasts, shot.splash, shot.xp) != (damage, stun, 2, 13, 2):
            raise RuntimeError(f"Wrong mixed pellet damage for {normal_type}, {power}: {shot}")
    for count in (1, 5):
        stun = fire(0, 6, count=count)
        if stun.damage or not stun.stun or stun.splash or stun.blasts:
            raise RuntimeError(f"Ordinary stun pellet affected the wrong target: {stun}")
    weapon = "    power: 25\n    ignoreAmmoPower: true\n"
    if fire(weapon=weapon) != fire(power=1, weapon=weapon):
        raise RuntimeError("Ammo overrode a weapon's ignoreAmmoPower")
    if fire(0, power=4, ammo="    damageBonus:\n      flatOne: 5\n") != fire(0, power=9):
        raise RuntimeError("Ordinary power bypassed damageBonus")
    if fire(0, power=9, ammo="    powerRangeReduction: 10\n").damage:
        raise RuntimeError("Ordinary power bypassed range falloff")
    # The same shell can give the victim either an AP or an HE death.
    for scene, he, ap in [("apKill", 8, 150), ("heKill", 75, 1)]:
        case = dict(scene=scene, special=1, normal_type=1, power=ap, he=he)
        compare([fire(**case)], [fire(**case, skip=True)])
    print("Ordinary pellet types, power, inheritance, modifiers and killing hits passed")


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


def check_piercing(stock, shotgun, piercing, both):
    """Use real projectile states, seeded rules and a clear lane in a UFO battle."""
    def fire(exe, scene="plates", kind=1, cap=0, power=40, count=0, ammo="", weapon="",
             special=None, payload=False, speed=2, to_tile=1.0, **extra):
        # Fixed rolls and two 10-armour plates make the remaining power observable.
        ruleset = (f"    power: {power}\n    pierceType: {kind}\n    piercePowerCap: {cap}\n"
                   f"    damageAlter:\n      RandomType: 3\n      ToTile: {to_tile}\n"
                   "    shotgunSpread: 0\n" + special_rule(special) + ammo +
                   "  - type: STR_RIFLE\n    accuracySnap: 500\n    accuracyAuto: 500\n" + weapon)
        wall = scene in ("plates", "guided", "solid", "lob", "insert", "insertArc",
                         "behind", "bothSides", "breach", "exit", "chance", "fractional", "kept", "keptOnce", "stopped", "objective")
        case = dict(count=count, shots=1, scene=scene, near=not wall, wall=wall, payload=payload,
                    extra=ruleset, **extra)
        played = run(exe, speed=speed, **case)
        skipped = run(exe, skip=True, **case)
        compare(played, skipped)
        if scene == "plates" and kind == 1 and not count and exe != stock:
            if run(exe, skip=2, **case) != skipped:
                raise RuntimeError("One skip click did not cover the whole projectile")
        return played[0]

    def expect(result, **fields):
        if any(getattr(result, name) != expected for name, expected in fields.items()):
            raise RuntimeError(f"Expected {fields}, got {result}")

    # Two ten-armour walls. Only paid crossings leave lasting marks.
    # The fixture also samples the rendered wall and reloads the actual battle.
    keep = "    pierceKeepWalls: true\n"
    for exe in (piercing, both):
        # Seven armour at 70% tile damage costs exactly ten points per wall.
        expect(fire(exe, "fractional", ammo=keep, to_tile=0.7), hits=1, damage=19, broken=0)
        for kind, loss in ((1, 19), (2, 39)):
            expect(fire(exe, "kept", kind=kind, ammo=keep), hits=1, damage=loss, broken=0, xp=1)
        # Piercing may resolve several contacts in a tick. None may cost
        # an extra display frame or discard the unused part of the step.
        reference = fire(exe, "kept", speed=6, ammo=keep)
        expect(reference, frames=28)
        for speed, frames in ((16, 11), (100, 2)):
            fast = fire(exe, "kept", speed=speed, ammo=keep)
            expect(fast, frames=frames)
            compare([reference], [fast])
        expect(fire(exe, "stopped", cap=10, ammo=keep), hits=0, broken=0)
        expect(fire(exe, "keptOnce", cap=15, ammo=keep), hits=0, broken=0)
        expect(fire(exe, "stopped", power=5, cap=100, ammo=keep), hits=0, broken=0)
        expect(fire(exe, "objective", ammo=keep), damage=19, broken=1)
        expect(fire(exe, ammo="    pierceKeepWalls: false\n"), damage=19, broken=1)
        expect(fire(exe, kind=0, ammo=keep), hits=0, broken=1)
    # The last visible trail must clear the second wall, then finish promptly.
    expect(fire(both, "exit", speed=6, count=3, special=3, ammo=keep), hits=0, broken=0, frames=19)
    # Each special pays separately. Weak ordinary pellets cannot follow
    # a puncture, even with follow-through enabled.
    expect(fire(both, "kept", count=3, special=3, ammo=keep), hits=3, damage=59, broken=0, xp=1)
    weak = "    shotgunNormalPower: 1\n    shotgunFollowThrough: true\n"
    expect(fire(both, "kept", count=3, special=1, ammo=keep + weak), hits=1, damage=19, broken=0)
    if fire(shotgun, count=3, ammo=keep) != fire(shotgun, count=3):
        raise RuntimeError("The shotgun-only build interpreted pierceKeepWalls")
    print("Retained walls, independent costs, mark styles, occlusion, saves and demolition passed")

    # Use the same two ordinary panels in both routes. The first shot
    # crosses each one, even when the terrain roll destroys the panel.
    def chance(percent):
        return f"    pierceWallBreakChance: {percent}\n"

    for exe in (piercing, both):
        intact = fire(exe, "chance", ammo=keep)
        breach = fire(exe, "chance")
        expect(intact, hits=1, broken=0, damage=19)
        expect(breach, hits=1, broken=1, damage=19)
        for percent in (-1, 0, 100, 101):
            expected = intact if percent <= 0 else breach
            if fire(exe, "chance", ammo=keep + chance(percent)) != expected:
                raise RuntimeError(f"Wall chance {percent} changed the expected result or combat RNG")

        # Different seeds exercise both outcomes on the first panel.
        # The second still charges for passage. fire() also checks skip.
        for offset, broken in ((1, 0), (5, 1)):
            expect(fire(exe, "chance", ammo=keep + chance(20), offset=offset),
                   hits=1, broken=broken, damage=19)
        # The burst pays for two walls twice, then just one (19 + 19 + 29).
        expect(fire(exe, "chance", burst=True, ammo=keep + chance(20), offset=4),
               hits=3, broken=1, damage=69)
        expect(fire(exe, "chance", kind=2, ammo=keep + chance(20), offset=4),
               hits=1, broken=0, damage=39)
        expect(fire(exe, "stopped", power=5, cap=100, ammo=keep + chance(100)), hits=0, broken=0)
        if fire(exe, "stopped", cap=10, ammo=keep + chance(20)) != fire(exe, "stopped", cap=10, ammo=keep):
            raise RuntimeError("Insufficient piercing budget consumed a wall roll")
        if fire(exe, "chance", ammo=chance(20)) != breach:
            raise RuntimeError("Disabled wall preservation consumed a wall roll")

    ordinary = fire(both, count=3, special=0, ammo=keep)
    expect(ordinary, broken=1, hits=0)
    for percent in (20, 100):
        if fire(both, count=3, special=0, ammo=keep + chance(percent)) != ordinary:
            raise RuntimeError("Ordinary pellets used the optional wall rule")
    expect(fire(both, "chance", count=3, special=1, ammo=keep + chance(100) + weak),
           hits=1, damage=19, broken=1)
    if fire(shotgun, count=3, ammo=keep + chance(20)) != fire(shotgun, count=3):
        raise RuntimeError("The shotgun-only build interpreted pierceWallBreakChance")
    print("Wall break chance, armour, budget, RNG endpoints and special pellet eligibility passed")

    # Insert an indestructible wall *after* the game has already aimed.
    # An obstacle behind the shot must neither stop it nor mask one ahead.
    expect(fire(stock, "insert"), hits=1, damage=39)
    for exe, count in ((piercing, 0), (shotgun, 3), (both, 3)):
        for scene in ("insert", "insertArc", "bothSides", "behind"):
            result = fire(exe, scene, count=count, special=1 if count else None,
                          weapon="    arcingShot: true\n" if scene == "insertArc" else "")
            expect(result, hits=(count or 1) if scene == "behind" else 0, broken=0)
        if count:
            expect(fire(exe, "insert", count=count, ammo="    shotgunFollowThrough: true\n"), hits=0)
    # The front panel costs ten. The rear one was raised behind the
    # projectile and must not block the continuation from the front panel.
    for exe, count in ((piercing, 0), (both, 3)):
        expect(fire(exe, "breach", count=count, special=1), hits=1, damage=29, broken=0)
    print("New cover intercepted rays and arcs in flight. Passed obstacles stayed behind.")

    # Check rendered pixels at both ends of a crossing and count actual
    # mixer samples. Crossing two barriers must still give only one cue.
    def feedback(exe, sounds, scene="sparks", stereo=True, rule=""):
        return run(exe, count=3 if rule else 0, shots=1, scene=scene, speed=2, wall=True,
                   sounds=(0, sounds), stereo=stereo,
                   extra="    power: 40\n    pierceType: 1\n    hitSound: 13\n"
                         "    shotgunSpread: 0\n    shotgunSpecialPellets: 1\n"
                         f"    {rule}\n    damageAlter:\n      RandomType: 3\n      ToTile: 1.0\n"
                         "  - type: STR_RIFLE\n    accuracySnap: 500\n")

    for exe in (piercing, both):
        visible = feedback(exe, 2)
        compare(visible, feedback(exe, 1, scene="hidden"))
        compare(visible, feedback(exe, 1, stereo=False))
    silent = feedback(both, 1, rule="shotgunPelletVolume: 0")
    for limit in (0, 1, 2):
        compare(silent, feedback(both, 1 + limit, rule=f"shotgunPelletSoundLimit: {limit}"))
    print("Entry and exit pixels, fog of war, quiet sound limit and simulation parity passed")

    # An unconfigured build must retain stock behaviour, including the RNG stream.
    for count in (0, 1, 7):
        args = dict(shots=8, count=count)
        for before, after in ((stock, piercing), (shotgun, both)):
            if run(before, **args) != run(after, **args):
                raise RuntimeError(f"Piercing changed an unconfigured {count}-pellet weapon")

    for exe in (piercing, both):
        check_guidance(exe, 0, True)
        for scene in ("plates", "guided"):
            control = fire(stock, scene)
            expect(control, broken=1, hits=0)
            for mode, loss in ((0, 0), (1, 19), (2, 39), (99, 0)):
                result = fire(exe, scene, kind=mode)
                expect(result, broken=1, damage=loss, hits=int(loss > 0), tu=control.tu)
            expect(fire(exe, scene, cap=15), hits=0)
        expect(fire(exe, "solid", power=500), broken=0, hits=0)
        expect(fire(exe, power=1, weapon="    power: 40\n    ignoreAmmoPower: true\n"), damage=19)

        # A living 100-HP unit can be crossed once. 'splash' records the rear
        # unit's HP loss in these lanes, even when both hits are direct.
        for scene, front, rear in (("line", 39, 23), ("rear", 39, 23), ("armour", 0, 0),
                                   ("wideLine", 26, 10), ("ally", 39, 23)):
            expect(fire(exe, scene, cap=125), hits=1, damage=front, splash=rear, xp=1)
        expect(fire(exe, "line", kind=2, cap=125), damage=39, splash=39)
        expect(fire(exe, "line", cap=101), splash=0)
        arc = "    arcingShot: true\n"
        short = fire(exe, "arc", weapon=arc)
        long = fire(exe, "arc", weapon=arc, cap=125)
        expect(long, hits=1, damage=short.damage, xp=1)
        if long.frames <= short.frames:
            raise RuntimeError("The arc did not continue past the first unit")

        spawn = "    spawnItem: STR_SMOKE_GRENADE\n    spawnItemChance: 100\n"
        expect(fire(exe, cap=1000, ammo=spawn, lethal=True), killed=1, items=0)
        he = ("    damageType: 3\n    blastRadius: 2\n    hitAnimation: 0\n"
              "    spawnUnit: STR_SECTOID_SOLDIER\n    spawnUnitChance: 100\n" + spawn)
        blast = fire(exe, cap=125, power=35, ammo=he, payload=True)
        expect(blast, broken=1, damage=34, units=1, items=1, xp=1)
        if not blast.splash or not blast.blasts:
            raise RuntimeError(f"Missing terminal explosion: {blast}")
        expect(fire(exe, cap=125, power=35, ammo=he + "    pierceAOEDamageType: 6\n",
                    payload=True), hits=0, damage=0)
        # The AP entry killed the alien. A later HE blast must not replace its collapse.
        entry = "    damageType: 3\n    blastRadius: 2\n    hitAnimation: 0\n"
        expect(fire(exe, "apKill", power=125, cap=500, ammo=entry), killed=1)
    # A single special penetrator uses the pellet scheduler too.
    for count in (1, 3):
        check_guidance(both, count, True)
    print("Piercing defaults, plates, guidance, armour sides, ally, Reaper, arc, exit and blast passed")

    # Only the unmodified aimed direct hit uses OXCE's zero-distance damage call.
    # An exhausted penetrator must not deliver the terminal item either.
    falloff = "    powerRangeReduction: 10\n" + spawn
    for exe in (shotgun, both):
        expect(fire(exe, "line", kind=0, power=12, count=3, special=0, ammo=falloff), damage=0, items=0)
        expect(fire(exe, "line", kind=0, power=12, count=3, special=1, ammo=falloff), damage=11, items=1)
        expect(fire(exe, "arc", kind=0, count=2, power=18, weapon=arc), hits=2, damage=35)
    # Ctrl-aim over an indestructible wall. A straight pellet cannot hit.
    # Both curved pellets must register the unit, even if only one can pierce.
    for exe, kind, special in ((shotgun, 0, 0), (both, 1, 1)):
        lob = dict(kind=kind, special=special, cap=125, count=2, power=18)
        expect(fire(exe, "lob", **lob), broken=0, hits=0, damage=0)
        expect(fire(exe, "lob", weapon=arc, **lob), broken=0, hits=2, damage=34)
    expect(fire(piercing, "line", cap=125, power=12, ammo=falloff), damage=0, items=0)
    expect(fire(both, "line", cap=125, power=12, count=3, special=1, ammo=falloff), damage=0, items=0)
    expect(fire(both, "apKill", power=125, cap=500, count=1, ammo=entry), killed=1)
    print("One-click skip, lethal entry type, range falloff and non-piercing arcs passed")

    # Shotgun alone ignores piercing. Each additional special pellet in the
    # combined build must reach the rear target on its own budget.
    expect(fire(shotgun, "line", count=3, cap=125, power=18), splash=0)
    for n, rear in ((0, 0), (1, 17), (2, 35), (3, 52), (None, 52)):
        expect(fire(both, "line", count=3, special=n, cap=125, power=18),
               hits=3, damage=53, splash=rear, xp=2)
    expect(fire(both, count=1, special=0), hits=0)
    expect(fire(both, count=1, special=1), hits=1, damage=19, xp=1)
    expect(fire(both, count=3, special=1, burst=True), hits=7, xp=5)
    # First shell opens the lane for the next two. Only the special pellet
    # pierces on AP contact and carries the HE payload. XP is 1 + 2 + 2.
    mixed = ("    damageType: 3\n    blastRadius: 2\n    hitAnimation: 0\n"
             "    pierceAOEDamageType: 1\n    shotgunNormalDamageType: 1\n")
    expect(fire(both, count=3, special=1, burst=True, cap=125, power=35, ammo=mixed),
           broken=1, hits=7, damage=263, xp=5, tu=22)
    # A penetrator crosses the first wall before the waypoint. The final
    # spread starts there, with the carrier's remaining power and one TU cost.
    expect(fire(both, "guided", count=3, special=1), hits=1, damage=19, tu=50, xp=1)
    expect(fire(both, "guided", count=3, special=1, cap=15), hits=0, tu=50)
    expect(fire(both, "guided", count=3, special=1, ammo="    shotgunFollowThrough: true\n"),
           hits=1, damage=19, tu=50)
    expect(fire(both, count=3, special=1, cap=125, power=35, ammo=he, payload=True),
           hits=1, damage=34, units=1, items=1, blasts=1)
    expect(fire(both, count=3, special=1, cap=1000, ammo=spawn, lethal=True), killed=1, items=0)
    expect(fire(both, "arc", count=2, cap=125, power=18, weapon=arc), hits=2, damage=35)
    print("Independent pellet budgets, ordinary stops, three-shell burst, arc and single payload passed")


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
    lethal = dict(lethal=True, shots=1, extra="    power: 250\n")
    original, fixed = run(stock, **lethal)[0], run(patched, **lethal)[0]
    if not original.off_map or original.hits or not fixed.killed:
        raise RuntimeError("Secondary pellet failed to resolve a fatal hit")
    print("Secondary-pellet kill passed")
    check_effects(patched)
    check_timing(patched)
    check_guidance(patched, 3, False)
    check_limits(patched)
    print("Guided skip, cosmetic carrier trails and pellet count limits passed")
    check_terrain(stock, patched)
    check_blast_targets(patched)
    check_chain(patched)
    check_normal_pellets(patched)
    check_payloads(stock, patched)


def setup_profile(folder, ufo):
    global profile, config, rules
    profile = Path(folder)
    config = profile / "config"
    config.mkdir()
    (profile / "UFO").symlink_to(ufo, target_is_directory=True)
    mod = profile / "mods/ShotgunTest"
    shutil.copytree(Path(__file__).resolve().parents[1] / "test-mod/ShotgunTest", mod)
    rules = mod / "Ruleset/shotgun_test.rul"
    (config / "options.cfg").write_text(
        "mods:\n  - active: true\n    id: xcom1\n  - active: true\n    id: ShotgunTest\n")
    return mod


if __name__ == "__main__":
    if len(sys.argv) not in (4, 6):
        sys.exit("Usage: check.py STOCK_TEST SHOTGUN_TEST UFO_DIRECTORY [PIERCING_TEST BOTH_TEST]")
    stock, patched, ufo, *optional = [Path(p).resolve(strict=True) for p in sys.argv[1:]]
    with tempfile.TemporaryDirectory() as tmp:
        setup_profile(tmp, ufo)
        check(stock, patched)
        check_interactions(patched, 3, False)
        if optional:
            piercing, both = optional
            check(stock, both)
            check_piercing(stock, patched, piercing, both)
            check_combined_wall(both)
            check_interactions(piercing, 0, True)
            check_interactions(both, 3, True)
