"""Optional New Battle checks with installed mods. No user files are changed."""
from pathlib import Path
import shutil
import sys
import tempfile

import check


# master ID, mod ID, real weapon, compatible ammunition
LOADOUTS = {
    "xp": ("piratez", "piratez", "STR_SAWED_OFF", "STR_BUCKSHOT"),
    "xf": ("x-com-files", "x-com-files", "STR_SHOTGUN", "STR_SHOTGUN_SHELLS"),
    "fm": ("xcom1", "final-mod-pack", "STR_PUMP_ACTION", "STR_PUMP_ACTION_SHELLS"),
    "40k": ("40k", "40k", "STR_SHOTGUN", "STR_SHOTGUN_SHELLS"),
}


def exercise(profile, key, shotgun, piercing, both, blasts=False):
    master, mod_id, weapon, ammo = LOADOUTS[key]
    with tempfile.TemporaryDirectory() as tmp:
        overlay = check.setup_profile(tmp, (profile / "UFO").resolve(strict=True))
        (overlay / "metadata.yml").write_text(f"name: Juice test\nid: ShotgunTest\nmaster: {master}\n")
        for mod in (profile / "mods").iterdir():
            # Test the unpacked copy when its original archive is beside it.
            if mod.stem == overlay.name or (mod.suffix.lower() == ".zip" and mod.with_suffix("").is_dir()):
                continue
            (overlay.parent / mod.name).symlink_to(mod.resolve(strict=True))
        # Reuse the same squad, inventory and terrain selection for every variant.
        battle = Path(tmp) / master
        battle.mkdir()
        shutil.copyfile(profile / master / "battle.cfg", battle / "battle.cfg")
        active = dict.fromkeys((master, mod_id, "ShotgunTest"))
        (check.config / "options.cfg").write_text("mods:\n" + "".join(
            f"  - active: true\n    id: {mod}\n" for mod in active))

        # Give the selected clip a controlled payload while retaining each
        # mod's weapon, scripts, armour, damage types and New Battle roster.
        cases = [(shotgun, 3, True), (piercing, 0, False), (both, 3, True), (both, 3, False)]
        if blasts:
            # Run last so a mod's fixed options cannot affect the default cases.
            cases.append((both, 3, True))
        for index, (exe, count, he) in enumerate(cases):
            directional = blasts and index == len(cases) - 1
            observed = []
            for script in ("", "    scripts:\n      hitUnitAmmo: return 0 part side;\n"):
                effect = ("    damageType: 3\n    blastRadius: 2\n    hitAnimation: 0\n" if he else
                          "    damageType: 1\n    pierceType: 1\n    pierceKeepWalls: true\n")
                extra = ("    power: 120\n    shotgunSpread: 0\n    damageAlter:\n"
                         "      RandomType: 3\n      ToTile: 1.0\n" + effect + script +
                         f"  - type: {weapon}\n    accuracySnap: 500\n")
                if directional:
                    extra += ("fixedUserOptions:\n  oxceBlastHitMode: 1\n"
                              "  oxceDirectionalExplosiveHits: true\n")
                case = dict(count=count, shots=1, master=master, ammo=ammo, weapon=weapon,
                            scene="blasts" if he else "kept", wall=not he, near=he, extra=extra)
                normal = check.run(exe, speed=2, **case)
                check.compare(normal, check.run(exe, skip=True, **case))
                observed.append(normal[0])
            control, scripted = observed
            if (control.damage <= 0 or scripted.damage or control.broken or scripted.broken
                    or control.hits != (count or 1) or scripted.hits != control.hits
                    or control.blasts != (count if he else 0) or scripted.blasts != control.blasts):
                raise RuntimeError(f"Unexpected {key} contact or damage script: {observed}")
            print(key, exe, "directional HE" if directional else "HE" if he else "AP", control.hits, "hits, HP loss", control.damage,
                  "with script", scripted.damage, flush=True)


if __name__ == "__main__":
    blasts = "--blast-options" in sys.argv
    if blasts:
        sys.argv.remove("--blast-options")
    if len(sys.argv) < 5:
        sys.exit("mods.py SHOTGUN PIERCING BOTH [--blast-options] MOD=PROFILE ...")
    builds = [Path(p).resolve(strict=True) for p in sys.argv[1:4]]
    for arg in sys.argv[4:]:
        key, folder = arg.split("=", 1)
        exercise(Path(folder), key, *builds, blasts=blasts)
