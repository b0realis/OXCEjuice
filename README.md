# OXCEjuice

**Shotgun pellets in flight, for [OpenXcom Extended](https://github.com/MeridianOXC/OpenXcom).**

[shotgun.patch](shotgun.patch) brings independent pellet flight from
[Oxce3D](https://github.com/b0realis/OpenXcom3D) to OXCE's isometric battlescape.
It also implements Yankes's proposal for special pellets. A mod can put a blast
or spawn effect on all pellets, just the aimed pellet, or any number in between.
The patch needs no Oxce3D files or save conversion.

**Upgrading from Linux Test 2?** This source patch changes the default for
multi-pellet ammunition. Review shells with a blast radius or spawn effect before
using them in a campaign. The previous binary does not implement these rules.

**[Install the shotgun patch on a clean OXCE checkout](INSTALL.md)** · Linux, macOS and Windows

| Before: the blast lands the moment it is fired | After: the pellets fly, and land where their paths end |
| :---: | :---: |
| ![Unpatched OXCE: a rifle made to fire seven pellets; the target is hit the instant the shot is fired](pictures/before.png) | ![Patched: the seven pellets fly as a cluster across the desert and land round the target](pictures/after.png) |

## What changes in play

All pellets leave the muzzle together. Each follows its own path and can hit
even if the aimed pellet leaves the map. A short path can finish while the rest
of the shell is still in flight. Changing playback speed or skipping the flight
preserves the order of impacts.

**Can two pellets get through one wall?** Suppose the first pellet knocks a
hole in a wall. A special pellet reaching that voxel later can fly through
the hole. An ordinary pellet stops where the wall stood. If both reach it at
the same time, both stop, even if the first damage roll destroys the wall.
Neither type passes through intact cover or a unit.

The weapon spends the usual ammo and time units. OXCE still calculates armour,
damage, casualties and XP. The aimed pellet keeps its own XP. All extra pellets
together can earn at most one more point per stat, as in OXCE.

## Shotgun rules for modders

Set **`shotgunSpecialPellets`** on the ammo. The count includes the aimed pellet.
The first N pellets in launch order are special. A miss spends its slot. A
special pellet only explodes if the ammo has a blast radius. Ordinary pellets
still use the ammo's damage type and power for a direct hit.

| Goal | Rules for a ten-pellet shell |
| --- | --- |
| All ten can exploit a breach and carry configured effects | Omit `shotgunSpecialPellets` or set it to `-1`. Larger counts stop at ten. |
| Approximate the original OXCE aimed pellet's exclusive payload | Set `shotgunSpecialPellets: 1`. The other nine still fly and deal direct damage. |
| Three explosive pellets and seven direct-damage pellets | Set `shotgunSpecialPellets: 3` on explosive ammunition. |
| Fixed paths like Oxce3D's **Shotgun pellets in flight** for ordinary buckshot | Use direct damage and `shotgunSpecialPellets: 0`. Every path stays fixed. No pellet explodes or spawns anything. |

On the pinned OXCE revision only direct-damage shells trace extra pellets,
and only after an aimed hit on the map. For **one explosion and no extra
hits** use `shotgunPellets: 1` on explosive ammo. For direct buckshot, setting
one special pellet approximates the old division of roles. It keeps independent
flight and the fix for missed aimed pellets. A one-pellet shell without an
override still uses OXCE's instant path.

### Mixed shell example

This UFO test changes the rifle clip. Use a disposable profile. Power and radius
apply to each blast, so ten full-power blasts can be much stronger than one.

```yaml
items:
  - type: STR_RIFLE_CLIP
    shotgunPellets: 10
    shotgunSpecialPellets: 3  # Aimed pellet and two others
    damageType: 3             # UFO high explosive
    power: 18
    blastRadius: 2
    hitAnimation: 0           # Blast frames in X1.PCK
    shotgunPelletHitAnimation: 26  # Direct impact frames in SMOKE.PCK
    # Optional. Each special hit tries once after the whole shell lands.
    # spawnUnit: STR_SECTOID_SOLDIER
    # spawnUnitChance: 100
```

Unit and item spawns use OXCE's normal chance, faction and placement rules.
Each eligible impact records its own location. All the shell's damage finishes
before any of its spawns appear, so even overlapping blasts cannot hurt those
new units. The next shell in an auto burst can hit them. Other hazards and
terrain chain reactions still use OXCE's rules.

### Sound and graphics

Use OXCE's `bulletSprite` and `hitSound` for the whole shell. These five optional
rules customize the spread. Each blast gets one large animation. A direct hit
from area ammo needs a separate small impact frame because the two effects
use different sprite sheets.

| Optional ammo rule | What it changes | If omitted |
| --- | --- | --- |
| `shotgunPelletSprite` | Trail for each extra pellet. Uses the same projectile index as `bulletSprite`. | Inherit the ammo's normal trail, then the weapon's. `-1` also restores this fallback. |
| `shotgunPelletSound` | Quiet early impacts. Use one sound ID, a list such as `[13, 19]`, or `-1` to silence them. | Use the normal impact or explosion sound. |
| `shotgunPelletVolume` | Combined volume for early sounds, from 0 to 100 percent. Zero silences them. | 50 |
| `shotgunPelletSoundLimit` | Maximum early sounds per shell, from 0 to 8. Zero disables them. | 4 |
| `shotgunPelletHitAnimation` | First frame in `SMOKE.PCK` for early hits. Set `-1` to hide early flashes. Uses the ammo's `hitAnimFrames` and `explosionSpeed`. | Use the ammo's `hitAnimation` for direct ammo. No small flash for area ammo. |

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
The final hit uses its regular sound. OXCE resolves mod
resource offsets and underwater assets as usual. The Ufopaedia's **Stats for Nerds**
debug view shows the effective special count and presentation settings.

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

1. **Launch.** `createPellets` assigns roles and rolls each path once. Mode 0
   uses the original target with successively lower accuracy. Mode 1 groups
   around the aimed endpoint using the weapon's choke. The camera follows
   the hit nearest the aim point. Each trail gets its own visibility check.
2. **Schedule.** `advancePellets` compares squared muzzle-to-contact distances.
   At equal speed this orders straight paths without rounding to frames. It
   checks every contact at the same distance before rolling damage in launch
   order. Playback controls how many groups run per tick.
3. **Check cover.** `recheckTerrain` tests a special pellet's original terrain
   voxel when it is due. Only an empty voxel triggers another trace along the
   original ray. The new contact must be farther away. No new accuracy roll,
   unit penetration or armour bypass is involved. Curved shots keep their
   original stops.
4. **Resolve.** `hitPellet` reads the path endpoint and full path length
   independently of the animation cursor. It calls OXCE's `TileEngine::hit`
   or `TileEngine::explode`. Sound variants and vapour use cosmetic randomness.
   One `ExplosionBState` handles casualties, weapon lowering and pending spawns
   for the shell. The next shot starts with a fresh budget.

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

In a tight seven-pellet group fired at a destructible wall, stock OXCE scored
six hits behind it. The patch scored zero for simultaneous contacts. In a wider
spread the later third pellet reached the rear target only when special.
The [regression checks](tests/README.md) use actual UFO data. They also compare
combat RNG, damage, XP, burst costs, splash damage, spawns and presentation.

## Licence

GPL v3 or later, as OpenXcom (see `LICENSE.txt`).

Thanks to the OpenXcom and OpenXcom Extended teams, whose work this stands on.
