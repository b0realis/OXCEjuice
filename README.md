# OXCEjuice

**Shotgun pellets in flight, for [OpenXcom Extended](https://github.com/MeridianOXC/OpenXcom).**

One small patch. A shotgun's pellets become real projectiles on the battlescape: they leave the
barrel together, fly side by side and land one by one. It also fixes the *shotgun void*, where a
blast whose lead pellet flies off the map does nothing at all.

| Before: the blast lands the moment it is fired | After: the pellets fly, and land where their paths end |
| :---: | :---: |
| ![Unpatched OXCE: a rifle made to fire seven pellets; the target is hit the instant the shot is fired](pictures/before.png) | ![Patched: the seven pellets fly as a cluster across the desert and land round the target](pictures/after.png) |

## What changes in play

**Before.** Only the lead pellet is traced when a shotgun fires. It is skipped to its end at once,
and the other pellets are traced there, as it lands. When the lead pellet misses and leaves the map
(into the sky, or past a target near the map's edge), no other pellet is traced: the whole blast
does nothing, however many pellets would have hit. The other pellets' hits are silent.

**After.**
- Every pellet is traced when the shot is fired, with the same targets, spread and accuracy
  formulas as before (both `shotgunBehavior` values, `shotgunSpread`, `shotgunChoke`).
- They fly beside one another at the round's speed, drawn with its `bulletSprite`. Each lands where
  its own path ends: its hit animation and its damage, reduced by the range it flew, as before.
- No pellet is lost when the lead pellet leaves the map.
- The shot ends with the last pellet to land in the map, through the explosion state, as the lead
  pellet's always did: deaths, stuns and the weapon lowered are resolved there.
- The lead pellet keeps its rules wherever it lands: no range reduction, and its experience is not
  capped with the other pellets'.
- Pellet hits are heard, quietly: at most four a shot, together half as loud as one hit.

Nothing changes for any other weapon, and no ruleset or save changes are needed.

## Based on

OXCE **8.7.1**, commit
[`f0134ef8065799c7723953d64b565f7832bfd782`](https://github.com/MeridianOXC/OpenXcom/commit/f0134ef8065799c7723953d64b565f7832bfd782)
on the `oxce-plus` branch (2026-09-29). The patch may apply to later commits too: `git apply --check`
tells you.

## Apply and build

```sh
git clone https://github.com/MeridianOXC/OpenXcom.git
cd OpenXcom
git checkout f0134ef8065799c7723953d64b565f7832bfd782
git apply --check /path/to/OXCEjuice/shotgun.patch
git apply /path/to/OXCEjuice/shotgun.patch
mkdir build && cd build
cmake .. -DCMAKE_BUILD_TYPE=Release
make -j4
```

The dependencies and the game data are set up as for any OXCE build: see OXCE's own build
instructions for your system. To undo the patch: `git apply -R /path/to/OXCEjuice/shotgun.patch`.

## Try it

`test-mod/ShotgunTest` is a tiny mod for vanilla UFO that makes the rifle's clip fire seven
pellets. Copy it into your user `mods` folder, enable it, and fire a rifle in any battle.

To see the void fixed, shoot at a target with open ground behind it up to the map's edge, with a
soldier whose snap shot often misses. Unpatched, every shot whose lead pellet misses does nothing;
patched, the other pellets still land and hit.

A mod's shotgun rounds were never drawn before, so a round with no `bulletSprite` (on the ammo or on
the weapon) flies invisibly; most mods' shotguns have one on the weapon.

## How it works

All of it is in `ProjectileFlyBState` and `Map`:

- `createPellets()` traces the extra pellets when the shot is fired: the loop that used to run when
  the lead pellet landed, moved. It then picks the round that ends the shot. All pellets fly at one
  speed, so the last to land in the map is the one with the longest path ending in it. That round
  becomes the map's projectile; the lead pellet, if it is not that round, flies among the pellets.
- `flyPellets()` moves the pellets on every frame, before the projectile, and plays their hit
  animations until the projectile's explosion state takes them over.
- `pelletLands()` lands a pellet: the hit, the damage and the sound, as the old loop did.
- `Map::drawTerrain()` draws each pellet on the tiles its trail spans, with the projectile's own
  drawing code, now a small lambda. That code also no longer traces a sprite's floor shadow on
  tiles the sprite isn't on.

The cost is a few projectiles stepping along precomputed paths, for the length of one shot.

## Tested

On Linux, Release builds of the same commit, unpatched against patched, under Xvfb. Nine snap shots
each at a target 11 tiles away standing at the map's edge, with a soldier who often misses.

| Test | Unpatched | Patched |
| --- | --- | --- |
| Vanilla UFO with `test-mod/ShotgunTest` (rifle, 7 pellets, `shotgunBehavior: 0`, snap shot 37%) | lead pellet off the map in 7 of 9 shots, each doing nothing at all; **2 hits** | lead pellet off the map in 4 of 9 shots, other pellets still landing in all 4; **11 hits** |
| XPiratez (a shotgun and its shells, 7 pellets, `shotgunBehavior: 1`) | lead pellet off the map in 5 of 9 shots, each doing nothing at all; 20 hits | lead pellet off the map in 6 of 9 shots; 16 hits |

The dice fall differently in the two builds (the pellets are rolled at the shot, not at the landing),
so single runs differ by luck as well.

With `shotgunBehavior: 1` the pellets spread round the lead pellet's end point, so most of them
follow a lead pellet that leaves the map; with behaviour 0 each pellet is aimed at the target, and
the void cost every pellet.

Also checked: a target with 1 health dies on the shot that hits it, including shots whose lead pellet
left the map (the last pellet in the map ends the shot); no crashes or errors in the game's log.

## Files

Six files, 291 lines added and 137 removed.

| File | Change |
| --- | --- |
| `src/Battlescape/ProjectileFlyBState.h`, `.cpp` | the pellets traced at the shot, flown beside the round and landed one by one; the old loop at the landing removed |
| `src/Battlescape/Map.h`, `.cpp` | the pellets in flight, drawn with the projectile's drawing code; the projectile drawn while hits play |
| `src/Battlescape/Projectile.h` | two one-line getters: a point counted from the path's end, and the path's length |
| `src/Engine/Sound.cpp` | the loudness given to `Sound::play` applies with mono sound too (no other caller passes one) |

## Licence

GPL v3 or later, as OpenXcom (see `LICENSE.txt`).

Thanks to the OpenXcom and OpenXcom Extended teams, whose work this stands on.
