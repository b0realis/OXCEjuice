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


def run(exe, count=7, mode=0, shots=48, near=False, skip=False, burst=False, lethal=False):
    # Both builds get identical rules, including a non-default choke for mode 1.
    clip = f"    shotgunPellets: {count}\n    shotgunBehavior: {mode}\n"
    if lethal:
        clip += "    power: 250\n"
    if mode:
        clip += "    shotgunSpread: 65\n  - type: STR_RIFLE\n    shotgunChoke: 80\n"
    rules.write_text("items:\n  - type: STR_RIFLE_CLIP\n" + clip)
    env = dict(os.environ, HOME=str(profile), XDG_DATA_HOME=str(profile),
               XDG_CONFIG_HOME=str(config), SDL_VIDEODRIVER="dummy", SDL_AUDIODRIVER="dummy",
               TEST_COUNT=str(count), TEST_SHOTS=str(shots), TEST_NEAR=str(int(near)),
               TEST_SKIP=str(int(skip)), TEST_BURST=str(int(burst)), TEST_LETHAL=str(int(lethal)))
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
            raise RuntimeError(f"Skipping changed seed {seed}: {a} vs {b}")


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
