# OXCEjuice

**Shotgun pellets in flight, for [OpenXcom Extended](https://github.com/MeridianOXC/OpenXcom).**

[shotgun.patch](shotgun.patch) brings the shotgun flight and impact behaviour from
[OpenXcom3D](https://github.com/b0realis/OpenXcom3D) to OXCE's isometric battlescape.
Each pellet can hit independently, even if the aimed pellet flies off the map.
The patch needs no OpenXcom3D files, new rules or save conversion.

**[Install the shotgun patch on a clean OXCE checkout](INSTALL.md)** · Linux, macOS and Windows

| Before: the blast lands the moment it is fired | After: the pellets fly, and land where their paths end |
| :---: | :---: |
| ![Unpatched OXCE: a rifle made to fire seven pellets; the target is hit the instant the shot is fired](pictures/before.png) | ![Patched: the seven pellets fly as a cluster across the desert and land round the target](pictures/after.png) |

## What changes in play

In stock OXCE the aimed pellet travels instantly. The game traces the other pellets
when that first pellet lands. If it leaves the map, the other pellets never get a chance to hit.

With this patch a direct-damage shell with at least two pellets launches all its paths together.
Each visible pellet uses OXCE's projectile art, speed and shadow. Shorter paths can hit
while the rest of the shell is still flying. By default, up to four early impacts play
quietly, followed by the normal impact sound. Skipping preserves the order of the hits.

The weapon still spends the usual ammo and time units. The aimed pellet keeps its original
range and experience rules. Extra pellets use their own travelled distances and share OXCE's
extra-pellet XP cap. Single-pellet shells and area-damage shells keep their instant travel.
Invisible trails still resolve hits.

## Shotgun rules for modders

For one sound and one trail across the shell, use OXCE's existing **`hitSound`**
and **`bulletSprite`**. Linux Test 2 adds five optional ammo rules. Existing mods
need no edits. The last impact still uses `hitSound` and `hitAnimation`, even when
an extra pellet lands last. If only one pellet hits, you hear just the normal hit.

| Optional ammo rule | What it changes | If omitted |
| --- | --- | --- |
| `shotgunPelletSprite` | Trail for each extra pellet. Uses the same projectile index as `bulletSprite`. | Inherit the ammo's normal trail, then the weapon's. `-1` also restores this fallback. |
| `shotgunPelletSound` | Quiet early impacts. Use one sound ID, a list such as `[13, 19]`, or `-1` to silence them. | Use the ammo's `hitSound`. |
| `shotgunPelletVolume` | Combined volume for early sounds, from 0 to 100 percent. Zero silences them. | 50 |
| `shotgunPelletSoundLimit` | Maximum early sounds per shell, from 0 to 8. Zero disables them. | 4 |
| `shotgunPelletHitAnimation` | First frame in `SMOKE.PCK` for early hits. Set `-1` to hide early flashes. Uses the ammo's `hitAnimFrames` and `explosionSpeed`. | Use the ammo's `hitAnimation`. |

The [UFO test mod](test-mod/ShotgunTest/Ruleset/shotgun_test.rul) keeps the aimed
pellet's rifle trail and gives the other six pistol trails. Early hits use a laser
flash and up to two quiet heavy cannon sounds. The last hit looks and sounds
like a rifle hit. The flashes are visual only.

```yaml
items:
  - type: STR_RIFLE_CLIP
    shotgunPellets: 7
    shotgunPelletSprite: 1
    shotgunPelletSound: 13
    shotgunPelletVolume: 35
    shotgunPelletSoundLimit: 2
    shotgunPelletHitAnimation: 36
```

The sprite follows the pellet from launch. Sound and flashes follow impact order.
The engine bounds volume and sound count to the ranges above. It divides the volume
at launch by the smaller of the limit and the number of extra pellets. A miss
doesn't make the remaining impacts louder. Each shell in a burst starts fresh.
The overrides apply to direct-damage multi-pellet shots only. OXCE resolves mod
resource offsets and underwater assets as usual. The Ufopaedia's **Stats for Nerds**
debug view lists the overrides under Sprites, Sounds and Animations.

### Other OXCE controls

| Rules | Where | Effect |
| --- | --- | --- |
| `shotgunPellets` | Ammo | Total count including the aimed pellet. Use at least 2 for a moving spread. |
| `shotgunBehavior`, `shotgunSpread` | Ammo | Mode 0 reduces accuracy for successive pellets. Mode 1 groups around the aimed path. Spread defaults to 100. |
| `shotgunChoke` | Weapon | Adjusts grouping in mode 1. Defaults to 100. |
| `fireSound` | Ammo or weapon | Sound at the muzzle. Ammo takes priority. |
| `bulletSpeed` | Ammo and weapon | Adjusts travel speed for every path. |
| `hitAnimation`, `hitAnimFrames`, `explosionSpeed` | Ammo | Impact art, number of frames and animation speed. |
| `vaporColor`, `vaporDensity`, `vaporProbability` | Ammo or weapon | Underwater trails. Append `Surface` to each name for land missions. |

## Based on

OXCE **8.7.1**, commit
[`f0134ef8065799c7723953d64b565f7832bfd782`](https://github.com/MeridianOXC/OpenXcom/commit/f0134ef8065799c7723953d64b565f7832bfd782)
on the `oxce-plus` branch (2026-09-29). On other revisions, check the patch before applying it.

## Quick start for OXCE developers

From a clean OXCE source tree at the revision above, with `OXCEjuice` alongside it, run
the check first. If it succeeds, apply the patch and rebuild your usual target.

```sh
git apply --check --whitespace=error-all ../OXCEjuice/shotgun.patch
git apply --whitespace=error-all ../OXCEjuice/shotgun.patch
git diff --check
```

To undo the patch, run `git apply -R ../OXCEjuice/shotgun.patch` from OpenXcom and rebuild.
If you applied an older OXCEjuice patch, reverse it with that original patch file first.

## Try it

Copy [ShotgunTest](test-mod/ShotgunTest) to your user mods folder and enable it for UFO.
It turns a rifle clip into a seven-pellet shell for testing. Try snap shots at an alien near
the map edge with clear ground behind it. Watch how the spread changes at close range.
For a comparison, comment out the five optional lines in the test rules and restart.
Keep `shotgunPellets: 7`. Disable the test mod before returning to normal play.

## How a shell works

1. **Aim.** `ProjectileFlyBState::createPellets` traces every path before the first hit can
   alter the terrain. Mode 0 aims at the original target with successively lower accuracy.
   Mode 1 spreads around the aimed pellet's endpoint using the weapon's choke.
2. **Choose the last impact.** OXCE follows one projectile. The last pellet due to land
   on the map fills that role, with the aimed pellet winning ties. When every pellet
   misses, the longest miss ends the shot. That projectile owns the other paths.
3. **Fly.** `moveProjectiles` advances the paths in the same order during normal and skipped
   playback. The map checks visibility separately for each path and draws only the part of
   each trail that belongs on the current tile.
4. **Land.** `hitPellet` sends early impacts to OXCE's tile engine. The final hit uses
   `ExplosionBState` so the usual casualty, stun and end-of-shot handling runs once.
   The small `BattleUnit` helper keeps the aimed pellet outside the cap even if it lands early.
   Early impacts use OXCE's separate cosmetic random stream so choosing sound
   variations cannot change the next pellet's damage. Mono playback respects attenuation.

Planning the spread before damage can change random-number order and results relative
to stock OXCE. The comparison below measures a specific failure at the map edge.

## Checked against OXCE

On Apple silicon, a generated UFO battle put the target 11 tiles away on the last column.
Both builds used the same 48 seeds per mode. The aimed pellet left the map in the same
25 trials per mode. The table counts those trials in which another pellet hit the target.

| Seven-pellet shell | Stock OXCE | With this patch |
| --- | ---: | ---: |
| Standard spread, mode 0 | 0 / 25 | 11 / 25 |
| Mode 1, spread 65 and choke 80 | 0 / 25 | 10 / 25 |

The [optional regression checks](tests/README.md) also compare snap shots, bursts,
skipped flight and a lethal hit by a secondary pellet. They run in a temporary profile
with original UFO data, the supplied test mod and dummy SDL video and audio drivers.

## Licence

GPL v3 or later, as OpenXcom (see `LICENSE.txt`).

Thanks to the OpenXcom and OpenXcom Extended teams, whose work this stands on.
