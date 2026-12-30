"""Blast rules on real OXCE New Battle units. The last build also tests explosive pellets."""
from pathlib import Path
import sys
import tempfile

import check


def exercise(exe, unified=False):
    # Fixed damage makes 50 power against 30 armour unambiguous. Never let a
    # previous run's fixedUserOptions leak into the defaults or another build.
    config = check.config / "options.cfg"
    original = config.read_text()

    def shoot(scene="blastHull", *, mode=1, facing=False, source="options", pellets=0,
              unit=1, ammo=None, launcher=1, under=30, power=50, script="", ignore=False):
        settings = "" if mode is None else (
            f"{source}:\n  oxceBlastHitMode: {mode}\n"
            f"  oxceDirectionalExplosiveHits: {str(facing).lower()}\n")
        config.write_text(original + (settings if source == "options" else ""))

        # Give each side a distinct resistance on a turning Sectoid. The
        # Reaper has uniform plates to isolate scaling and the under-side case.
        rules = "    shotgunSpread: 0\n"
        if scene == "groundGrenade":
            rules += "  - type: STR_GRENADE\n"
        rules += (f"    power: {power}\n    blastRadius: 2\n    damageType: 3\n"
                  "    damageAlter:\n      RandomType: 3\n      ToTile: 0\n      ToArmor: 0\n"
                  f"      IgnoreDirection: {str(ignore).lower()}\n")
        if ammo is not None:
            rules += f"    blastVsLargeModifier: {ammo}\n"
        if script:
            rules += f"    scripts:\n      damageUnitAmmo: {script}\n"
        rules += f"""  - type: STR_ROCKET_LAUNCHER
    accuracySnap: 500
    blastVsLargeModifier: {launcher}
# Keep printed armour values on Beginner, where UFO normally halves them.
aimAndArmorMultipliers: [1, 1, 1, 1, 1]
units:
  - type: STR_REAPER_TERRORIST
    blastDamageModifier: {unit}
  - type: STR_SECTOID_SOLDIER
    blastDamageModifier: {unit}
armors:
  - type: REAPER_ARMOR
    frontArmor: 30
    sideArmor: 30
    rearArmor: 30
    underArmor: {under}
  - type: SECTOID_ARMOR0
    frontArmor: 100
    sideArmor: 20
    leftArmorDiff: 10
    rearArmor: 5
    underArmor: 0
"""
        if source != "options":
            rules += settings
        case = dict(count=pellets, shots=4 if scene == "blastFacing" else 1,
                    near=scene != "blastWall", wall=scene == "blastWall",
                    scene=scene, extra=rules, weapon="STR_ROCKET_LAUNCHER", ammo="STR_LARGE_ROCKET")
        rows = check.run(exe, **case)
        check.compare(rows, check.run(exe, skip=True, **case))
        return rows

    def expect(damage, *args, **kwargs):
        rows = shoot(*args, **kwargs)
        expected = damage if isinstance(damage, list) else [damage]
        if [row.damage for row in rows] != expected:
            raise RuntimeError(f"Expected {expected} for {args}, {kwargs}: {rows}")
        return rows[0]

    try:
        check.run(exe, shots=1, count=0)  # Generate the squad before comparing seeded flights.
        # Rockets retain stock per-tile behaviour when options are absent.
        legacy = shoot(mode=None)
        if legacy[0].damage <= 20 or shoot(mode=2, unit=2, ammo=2) != legacy:
            raise RuntimeError(f"Legacy blast changed: {legacy}")
        base = expect(20)
        scaled = expect(80, unit=2, ammo=2)
        if (scaled.xp, scaled.stun, scaled.hits) != (base.xp, base.stun, base.hits):
            raise RuntimeError(f"HP multiplier affected other channels: {base}, {scaled}")
        expect(0, power=30, unit=2, ammo=2)
        expect(0, unit=0)
        expect(10, unit=0.25, ammo=2)
        expect(3, power=33, unit=0.5, ammo=2)  # Round only the final product.
        expect(40, launcher=2)
        expect(20, launcher=2, ammo=1)
        expect(7, unit=2, ammo=2, script="set to_health 7; return;")
        for key, rule in (("blastVsLargeModifier", "    blastVsLargeModifier: -1\n"),
                          ("blastDamageModifier", "units:\n  - type: STR_REAPER_TERRORIST\n    blastDamageModifier: -1\n")):
            check.run(exe, shots=1, count=0, extra=rule, expected_error="Invalid " + key)

        # A true contact uses the struck plate, a timed blast uses the underside.
        expect(80, "groundGrenade", unit=2, ammo=2, facing=True)
        expect(50, "groundGrenade", under=0, facing=True)
        expect(20, under=0, facing=True, source="fixedUserOptions")
        expect([50] * 4, "blastFacing", unit=2, ammo=2)
        sides = [0, 20, 45, 30]
        expect(sides, "blastFacing", facing=True, source="recommendedUserOptions", unit=2, ammo=2)
        expect([0] * 4, "blastFacing", facing=True, ignore=True)
        # A bystander next to the struck unit must never inherit its facing.
        splash = shoot("pair")[0].splash
        if splash <= 0 or shoot("pair", facing=True)[0].splash != splash:
            raise RuntimeError("Direct-hit facing leaked into adjacent splash damage")
        wall = shoot("blastWall")
        if wall[0].damage <= 0 or wall[0].hits or shoot("blastWall", facing=True) != wall:
            raise RuntimeError(f"Nearby wall hit treated as a projectile contact: {wall}")
        print(exe, "rockets, ground grenade, scaling, script override and armour sides passed")

        if unified:
            # One exposure per explosive pellet by default, never per shell.
            expect(40, pellets=2, mode=None)
            expect(160, pellets=2, unit=2, ammo=2)
            expect([2 * loss for loss in sides], "blastFacing", pellets=2, facing=True)
            if shoot(pellets=2, mode=2)[0].damage <= 40:
                raise RuntimeError("Per-tile override ignored on an explosive shell")
            print(exe, "pellet defaults, per-tile override and contact direction passed")
    finally:
        config.write_text(original)


if __name__ == "__main__":
    if len(sys.argv) not in (3, 4):
        sys.exit("Usage: explosions.py UFO_DIRECTORY EXPLOSIONS_TEST [UNIFIED_TEST]")
    ufo, standalone, *optional = [Path(p).resolve(strict=True) for p in sys.argv[1:]]
    with tempfile.TemporaryDirectory() as tmp:
        check.setup_profile(tmp, ufo)
        exercise(standalone)
        if optional:
            exercise(optional[0], unified=True)
