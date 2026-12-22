"""Measure projectile work inside OXCE. Uses the same executables as check.py."""
from pathlib import Path
from statistics import median
import math
import sys
import tempfile

import check


def measure(exe, count, kind, skip, samples):
    # A close, tight group forces every pellet to resolve a hit. Disable tile
    # damage for HE so crater formation cannot change subsequent samples.
    through = kind == "through"
    power, scene, effect = {
        "direct": (6, "", ""),
        "HE": (24, "blasts", "    damageType: 3\n    blastRadius: 2\n    hitAnimation: 0\n"),
        "through": (40, "kept", "    pierceType: 1\n    pierceKeepWalls: true\n"),
    }[kind]
    extra = (f"    power: {power}\n    shotgunSpread: 0\n" + effect +
             f"    damageAlter:\n      RandomType: 3\n      ToTile: {int(through)}\n"
             "  - type: STR_RIFLE\n    accuracySnap: 500\n")
    times = []
    shots = check.run(exe, count=count, speed=6, skip=skip, shots=samples + 3,
                      scene=scene, wall=through, near=not through, extra=extra, timings=times)
    blasts = count if kind == "HE" else 0
    if any(row.hits != max(1, count) or row.blasts != blasts for row in shots):
        raise RuntimeError(f"Incomplete {kind} impacts: {shots}")
    times = sorted(times[3:])  # discard warm-up
    return shots, (median(times) / 1e6, times[math.ceil(0.95 * samples) - 1] / 1e6)


def main(stock, shotgun, ufo, piercing, both):
    with tempfile.TemporaryDirectory() as folder:
        check.setup_profile(folder, ufo)
        check.run(stock, count=0, shots=1)
        print("build,kind,pellets,normal_median_ms,normal_p95_ms,skip_median_ms,skip_p95_ms")
        for label, exe in (("stock", stock), ("shotgun", shotgun), ("piercing", piercing), ("both", both)):
            cases = [("direct", n) for n in (0, 7, 64, 100)]
            if exe in (piercing, both):
                cases.append(("through", 0))
            if exe in (shotgun, both):
                cases.extend(("HE", n) for n in (7, 64, 100))
            if exe == both:
                cases.extend(("through", n) for n in (7, 64, 100))
            for kind, count in cases:
                normal, a = measure(exe, count, kind, False, 40)
                fast, b = measure(exe, count, kind, True, 40)
                check.compare(normal, fast)
                print(label, kind, count, *(f"{v:.3f}" for v in a + b), sep=",", flush=True)


if __name__ == "__main__":
    if len(sys.argv) != 6:
        sys.exit("benchmark.py STOCK SHOTGUN UFO_DIRECTORY PIERCING BOTH")
    main(*(Path(p).resolve(strict=True) for p in sys.argv[1:]))
