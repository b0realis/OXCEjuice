# Explosions and directional armour

A rocket hits the front of a tank. A grenade goes off underneath it. Should they test the same armour? Should the tank take four hits because it occupies four tiles? **Experimental 9** lets you answer these questions separately. Thanks to **Mumble** for [the large-unit proposal](https://github.com/b0realis/OXCEjuice/issues/3) and [the armour-facing example](https://github.com/b0realis/OXCEjuice/issues/4).

[UFO example](examples/blast-armour.rul) · [Standalone explosion patch](explosions.patch) · [Unified patch](unified-projectiles.patch) · [Regression tests](tests/explosions.py)

## Try it in New Battle

1. Open **Options → Advanced → OXCE → Battlescape**. Set **Blast hits** to **Unit** and **Directional explosive hits** to **Yes**.
2. Save before firing. Hit a vehicle from the front, then try the rear. A plate can stop the blast even if the underside is unprotected.
3. Compare a ground detonation or a shot into the wall beside it. These still use the usual blast rules. With **Tile**, the same large body may also receive splash from its other occupied tiles.

Set **Auto** and **No** to restore the previous behaviour. A mod can lock either option. No new fields are written to battle saves.

## How many times does a blast hit?

| Blast hits | `oxceBlastHitMode` | Behaviour |
| --- | ---: | --- |
| Auto | 0 | Existing behaviour. Ordinary blasts use Tile. Grouped explosive pellets in the unified build use Unit. |
| Unit | 1 | Each standing body takes its strongest exposure once per explosion, including a unit spanning two floors. |
| Tile | 2 | OXCE resolves each occupied tile separately. Large-unit multipliers stay inactive. |

A shell with three explosive pellets can produce three separate blasts. A barrel ignited by a blast produces another. In Unit mode, cover and range reduce the power reaching each tile before comparison. Equal exposures use the first tile reached. Terrain and loose items still resolve per tile. Changing the mode can change damage rolls and experience because the number and order of contacts can change.

## Which side absorbs the impact?

With `oxceDirectionalExplosiveHits: true`, a projectile must actually stop on a unit and detonate there. The final half-tile of travel gives the incoming direction, including the last leg of a guided shot. OXCE picks the plate relative to the unit's facing and uses its normal diagonal rule. The blast keeps its torso wound location. Hit scripts can still change the result, and `IgnoreDirection` still takes precedence.

A wall impact backed up into an occupied tile is still a wall impact. A missed shot, a timed grenade, a purely vertical approach, nearby units and secondary terrain explosions keep the normal blast rules. A piercing round that continues uses its own entry damage. Only a terminal detonation can use blast facing.

## Mod rules

Use this in a mod ruleset to suggest both settings. OXCE applies recommendations during its initial recommended-options pass. Use `fixedUserOptions` instead to enforce them.

```yaml
recommendedUserOptions:
  oxceBlastHitMode: 1
  oxceDirectionalExplosiveHits: true

units:
  - type: STR_REAPER_TERRORIST
    blastDamageModifier: 2.0

items:
  - type: STR_GRENADE
    blastVsLargeModifier: 2.0
```

**Worked example.** With 50 rolled damage, neutral resistance, 30 effective armour and normal HP conversion, 20 HP gets through. The Reaper and grenade each double that loss. The result is **80 HP**. A fully stopped hit stays at zero.

- `blastDamageModifier` belongs to the unit type. A body without a unit rule uses 1.
- `blastVsLargeModifier` belongs to the damage item. An ammo value, including an inherited value, overrides the launcher. An explicit 1 cancels the launcher bonus. A grenade or self-powered weapon supplies its value once.
- Both default to 1. Use finite, non-negative numbers. Zero suppresses the built-in HP loss. Only bodies larger than one tile in Unit resolution qualify, including grouped pellet blasts in Auto. A one-tile soldier overlapping a floor still counts as a small unit.
- OXCE applies resistance, hit scripts, armour and HP conversion first. The two factors multiply positive HP loss together, with one rounding step. Damage scripts still have the final say. Healing, armour wear, stun, wounds, terrain and item damage receive no multiplier. Effects based on the resulting HP loss, including morale and death, still follow the game rules.

The [complete UFO example](examples/blast-armour.rul) makes a cannon tank resistant, a Reaper vulnerable and a large rocket more effective than a hand grenade. Copy it into the `Ruleset` directory of a disposable UFO mod and reload. It uses fixed options, so record your own settings first.

## For engine reviewers

Apply [explosions.patch](explosions.patch) alone to stock OXCE for just these changes. Use [unified-projectiles.patch](unified-projectiles.patch) alone for the full Experimental 9 build. Both edit the same impact and blast functions. [Build instructions](INSTALL.md#2-apply-the-patch)

- `ProjectileFlyBState` supplies an approach only for a unit collision. `ExplosionBState` carries it for a single projectile. Grouped pellets pass it straight to the same `TileEngine::explode` call.
- `TileEngine::explode` selects the blast policy and passes a temporary `BlastHit` to the affected body. Items and chain reactions start fresh.
- `BattleUnit::damage` selects armour, preserves direct-hit spotting and scales the HP channel before the existing damage scripts.
