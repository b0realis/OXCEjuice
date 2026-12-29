# Optional projectile piercing

Credit to **pWWWa** for the [original piercing implementation and rules](https://github.com/pwwwa/oxce-brutal-ai-akimbo-test/blob/713bef7e3b98613d768293508ffd81d0ceebbc60/README.md#L48-L70).
This implementation uses OXCE's collision and damage routines. It charges for
the armour side actually struck and the unit's maximum health. Wounding a
unit first does not turn it into cheap cover to shoot through.

[Install piercing.patch](INSTALL.md#2-apply-the-patch) alone for ordinary
projectile weapons. Add [shotgun.patch](shotgun.patch) in either order to
give special pellets the same capability. Neither patch enables piercing
on existing ammunition by default.

With piercing alone, leave `shotgunPellets` unset or zero. Any positive
pellet count, even one, leaves stock shotgun handling in place. To use
piercing with a pellet count, follow the [combined guide](COMBINED.md).
Thrown items keep their original behaviour.

## Try it in UFO

Replace the contents of the [test ruleset](test-mod/ShotgunTest/Ruleset/shotgun_test.rul)
with this example. Start a New Battle with a rifle. Line up two targets and
force-fire through the first. Keep friendly units clear of the line.

```yaml
items:
  - type: STR_RIFLE_CLIP
    power: 40
    pierceType: 1
    piercePowerCap: 125
```

Change `pierceType` to `2` and repeat. The beam spends the same budget but
keeps its normal damage at range. Use `0` to switch piercing off again.

## What to look for

A round that passes through a wall leaves a [brief gold ring](pictures/ap-puncture-detail.gif)
at the point of entry. When the wall holds, the ring opens around a bullet hole
or a beam scorch. When the panel breaks, chips fall through the new gap.
Hits on units and floors keep a smaller entry flash.

Sparks follow the shot from the first clear voxel beyond the obstacle. If two
targets touch, there may be no room for an exit spray. Entry and exit each
require squad sight on the displayed level, even while the sparks fade.

A single round plays at most one quiet copy of its impact sample across
all its crossings. It uses the first configured sound, so it never draws
a combat random number. In mono, single rounds keep only the usual final
sound because stock OXCE cannot attenuate that extra sample. Pellet groups
use their existing [sound limits](README.md#shotgun-rules-for-modders).

Wall impacts and exit sprays last six 32 ms frames (192 ms). Small entry
flashes last four (128 ms). Within a tile, matching effects up to four voxels
apart share one flash when they arrive less than 64 ms apart. Every pellet
still resolves its own hit. These effects use no combat random numbers,
stay out of the explosion queue and leave the camera alone. A fast round
can cross several walls in one frame, paying for each.

Piercing rounds check new obstacles as they travel, including the side
voxels OXCE tests at diagonal corners. Skipping flight still checks the
intervening steps. A closed door ahead costs the usual power to break
through. A door behind the round cannot hit it retroactively.

## Keep the wall standing

Give a rifle a punch-through round that leaves a small hole with a chipped edge.

```yaml
items:
  - type: STR_RIFLE_CLIP
    power: 40
    pierceType: 1          # Use 2 for a beam with a dark scorch mark
    pierceKeepWalls: true
```

Only ordinary north and west wall panels qualify. Those are the two faces
OXCE stores for each tile, and a shot can approach them from either side.
The round must pass the usual terrain damage roll and have power left
after paying for the wall. A failed attempt stops there without a mark.
On success, only this projectile may cross that face. The panel still
blocks movement, vision and later shots exactly as it did before.

Doors, floors, objects, mission targets, base modules and explosive scenery
keep their usual rules. A separate explosion can still destroy a marked
wall, including the final blast from a piercing explosive round.

Marks stay with the wall across turns and battle saves. They appear only
on visible, painted pixels of the face. Destroying or replacing the face
removes its marks. Each face keeps up to 16 distinct impact voxels.
Hitting the same spot renews the mark and replaces its rim with the
latest bullet chip or beam scorch. The least recent mark goes first.
On reload, the game checks marks against the restored terrain and discards
entries for missing faces or coordinates outside the recorded tile.
No new graphics or changes to the binary tile format are required.

## Give a wall a chance to break

With `pierceKeepWalls: true`, add `pierceWallBreakChance` on the same ammo.
The [rifle replay](README.md#5-piercing-ap-with-a-chance-to-break-walls) uses 20%.
Here are three starting points for modders.

| Ammo | `pierceType` | `pierceWallBreakChance` | Result |
| --- | ---: | ---: | --- |
| Needle rifle | 1 | 0 | A successful crossing leaves only a chip. |
| Cutting beam | 2 | 35 | Each eligible contact has a 35% chance to try breaking the wall. Other successful crossings leave a scorch. |
| Heavy autocannon | 1 | 60 | More shots attempt a breach. Later rounds of the burst can use the gap. |

The choice is made for **each projectile at each eligible wall face**.
The projectile needs enough budget to pay for that wall and continue.
The game then chooses one of two ways to resolve the contact.

1. **Keep the panel.** Test damage against its armour. If the test passes,
   leave a mark and allow this projectile through.
2. **Try to break the panel.** Apply ordinary OXCE terrain damage once.
   The projectile can continue only if the struck voxel clears. Rubble can stop it.

Either crossing costs the same power. A value of `100` always selects
the second path for qualifying hits. It cannot force a weak shot through
a strong wall. With preservation disabled, the chance setting is ignored.

At `0` and `100` there is no extra random draw. Intermediate values use
OXCE's seeded combat RNG. Skipping the flight gives the same outcome.
A puncture never reduces armour. There is no shot counter or extra save data.
For a panel that would break on any ordinary roll, the probability of a
breach after N eligible attempts at chance P% is `1 − (1 − P/100)^N`.

## Rules

Set the fields on the ammo, or on the weapon if it supplies its own ammo.
They also appear in OXCE's Stats for Nerds display.

| Field | Default | Meaning |
| --- | --- | --- |
| `pierceType` | `0` | 0 off, 1 kinetic, 2 beam. Unknown values turn it off. |
| `piercePowerCap` | `0` | Zero starts with firing power including bonuses, before falloff. A positive value replaces that budget. Clamped to 0–1000. |
| `pierceKeepWalls` | `false` | Preserve ordinary walls on piercing contacts. Set false to restore destruction on inherited ammo. Has no effect with piercing off. |
| `pierceWallBreakChance` | `0` | Percentage of eligible kept-wall contacts that attempt normal destruction. Clamped to 0–100. Set 0 to clear an inherited chance. |
| `pierceAOEDamageType` | `1` | OXCE damage ID for an explosive round's direct entry hit. IDs 1–19 are accepted. Invalid IDs fall back to AP. |

Omitting a field keeps the inherited value. Explicit zero on `pierceType`
disables inherited piercing. A weapon with `ignoreAmmoPower: true` still
provides firing power and range falloff. The ordinary OXCE damage roll,
armour rules, resistance and scripts remain in charge of the damage done.

- **Kinetic** uses the lower of power at this range and remaining budget.
  A cap below the original power also limits the first hit.
- **Beam** uses power at this range on every hit. The remaining budget
  decides whether it can continue.
- **Cover** must clear at the struck voxel unless the round earns a
  [wall crossing](#keep-the-wall-standing). The cost is terrain armour
  divided by the contact damage type's `ToTile`. Other surviving cover,
  solid replacement, grav lift, armour 255 or zero terrain effectiveness stops it.
- **Units** must lose HP. The cost is maximum HP plus the struck side's
  pre-hit armour weighted by `ArmorEffectiveness`, all divided by the
  armour's damage modifier. An immune or undamaged unit stops the round.
  A survivor can be crossed. One projectile can hit a given body directly
  only once, including a unit occupying four tiles.
- **Limits** round each cost up to at least one. The round needs a positive
  balance after paying. The 32nd contact always stops it. Waypoints carry
  the balance and the list of bodies already crossed. A guided piercing
  shell travels as one round until the final leg. If stopped sooner, it
  delivers one payload there. Otherwise all pellets leave the same waypoint
  and each special pellet inherits the remaining budget.

### A 25-power shot against 30 armour

A larger `piercePowerCap` alone cannot force a crossing. First the terrain
roll must reach 30. Then the projectile needs power left after paying the
wall cost. Here is a controlled example using existing OXCE damage settings.

```yaml
items:
  - type: STR_RIFLE_CLIP
    power: 25
    pierceType: 1
    piercePowerCap: 30
    pierceKeepWalls: true
    damageAlter:
      RandomType: 3         # Flat damage for this example
      TileDamageMethod: 2   # Use that damage for terrain too
      ToTile: 1.2           # 25 × 1.2 reaches the wall's 30 armour
```

The wall costs 25 budget points (30 divided by 1.2), leaving five for
the target. In a one-wall UFO test, all five shots crossed and each dealt
four HP after armour. The panel still had 30 armour after the fifth hit.
With the default budget of 25, each shot stopped. With `ToTile: 1.0`,
even a budget of 100 failed the flat terrain roll.

The 20% increase applies to other terrain too and varies with the shot's
power. Repeated punctures leave cosmetic marks. Armour stays unchanged.

### Explosive penetrator

```yaml
items:
  - type: STR_RIFLE_CLIP
    power: 35
    damageType: 3            # HE at the final stop
    blastRadius: 2
    hitAnimation: 0
    pierceType: 1
    piercePowerCap: 125
    pierceAOEDamageType: 1   # AP while trying to cross cover
```

When the budget cannot cover the obstacle, even before accounting for
unit armour, the round detonates directly. Otherwise it attempts an entry
hit. If armour, a script or the resulting terrain stops that attempt, the
entry damage stands and the round detonates there. A target near the
detonation can also suffer splash damage. There is at most one terminal
blast and one attempt per configured spawn type. Flying off the map or
reaching a contact with no power left loses those effects. Earlier damage
and casualties still count. A unit killed by the entry hit keeps that
damage type for its death animation, even if a blast follows.

### Flight and accounting

Each continuation retraces the original ray or parabola. It must extend the
path without moving the hit backwards or rerolling aim. Only that projectile
ignores the bodies it already crossed. A skip click also skips its subsequent
contacts while preserving damage order. Normal OXCE burst costs still apply.
The projectile pays once, and its contacts share a single XP cap per stat.
A guided shot carries distance and remaining budget across waypoints.
A single skip click carries through the waypoints and the final pellet
spread. Vapour along the flight uses a separate random stream so it cannot
change the next damage roll.

### Two penetrating pellets, six ordinary pellets

Use the [unified patch](UNIFIED.md) or both independent patches. Replace the test rules with this loadout.

```yaml
items:
  - type: STR_RIFLE_CLIP
    shotgunPellets: 8
    shotgunSpecialPellets: 2
    power: 40
    pierceType: 1
    piercePowerCap: 125
    shotgunNormalDamageType: 1
    shotgunNormalPower: 12
    shotgunFollowThrough: false
```

The aimed pellet and the next pellet each get 125 points. The other six
stop at or before their planned contacts. Set `shotgunSpecialPellets` to `0` to prevent
all eight from piercing. Omit the field to inherit the parent count,
or set `-1` to make every pellet eligible.

**Follow-through** lets a later special pellet on a straight path use a
hole opened earlier in the same shell. It is independent of piercing.
Simultaneous pellets cannot borrow each other's hole. A pellet that
actually clears its own obstacle can continue if it pays for it. In a
burst, the next shell sees the changed terrain. Spawns wait for the
whole shell to finish.

## What the tests measure

These are controlled UFO fixtures with fixed damage rolls. Front and rear
columns show HP lost, before any healing. Actual campaign rolls vary.

| Scene | Stock or disabled | Kinetic | Beam |
| --- | ---: | ---: | ---: |
| 40 power, two 10-armour walls, default budget | 0 | 19 | 39 |
| Same walls with `pierceKeepWalls: true` | 0 | 19, both intact | 39, both intact |
| Same walls with a guided waypoint between them | 0 | 19 | 39 |
| 100-HP Sectoid, then a second Sectoid, 125 budget | 39 / 0 | 39 / 23 | 39 / 39 |
| 2×2 Reaper, then a Sectoid, 125 budget | 26 / 0 | 26 / 10 | 26 / 39 |

The [test instructions](tests/README.md) cover the four builds. In the
source, `ProjectilePenetration` owns the budget and retraces the original
ray or arc. `TileEngine` ignores already-crossed bodies only for that
projectile. The flight state handles ammunition and XP, and the final
impact state handles casualties and spawns.
