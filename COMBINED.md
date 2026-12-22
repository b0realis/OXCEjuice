# Shotguns and piercing together

[Install both patches](INSTALL.md#2-apply-the-patch) on the same OXCE checkout
and rebuild once. They apply in either order. The shotgun patch chooses which
pellets carry a payload. The piercing patch decides whether each eligible
projectile has enough power to travel beyond a hit.

| Installed | Ordinary projectile | Weapon with a positive `shotgunPellets` count |
| --- | --- | --- |
| Shotgun only | Stock OXCE | Independent spread, special payloads and optional follow-through |
| Piercing only | Optional piercing | Stock OXCE shotgun, even with a count of one |
| Both | Optional piercing | Each special pellet can pierce independently |

Both new ways through cover default to **off**. A mod that already uses
explosive shotgun ammo should still review its loadouts. Unless a parent rule
sets a different count, **all** pellets are special and can explode or spawn.

## Try a mixed shell

Use a separate UFO test profile. Replace the contents of the
[test mod's rules file](test-mod/ShotgunTest/Ruleset/shotgun_test.rul)
with this example. Restart, enable **Shotgun test** and equip a rifle.

```yaml
items:
  - type: STR_RIFLE_CLIP
    shotgunPellets: 10
    shotgunSpecialPellets: 3
    shotgunFollowThrough: false
    damageType: 1               # AP for three kinetic penetrators
    power: 40
    pierceType: 1
    piercePowerCap: 125         # Each of the three gets its own 125
    shotgunNormalDamageType: 6  # Seven direct stun hits
    shotgunNormalPower: 12
```

Line up two units and aim along the line. A special pellet can hit the first
unit and reach the second if the first loses HP and the pellet can pay the
[unit cost](PIERCING.md#rules). A friendly unit behind the target is at risk too.
The seven stun pellets stop at their original contacts. A pellet passing
beside the first unit can still hit the second directly.

Change one rule at a time and restart to compare.

| Change | Result |
| --- | --- |
| `shotgunSpecialPellets: 0` | All ten are direct stun hits. None can pierce, explode, spawn or follow through. |
| `shotgunSpecialPellets: 1` | Only the aimed pellet is special. If it flies off the map, the other nine stay ordinary. |
| Omit the special count or set it to `-1` | All ten use the special rules. The two ordinary overrides have no effect. Use `-1` to override an inherited count. |
| Omit both ordinary overrides | The seven ordinary pellets inherit AP at power 40, including local damage changes. They still stop. |
| `pierceType: 0` | With follow-through off, a special pellet stops at its first impact and keeps its other special effects. |
| `pierceType: 2` | Crossing costs the same budget as kinetic piercing. Damage follows normal range falloff even with very little budget left. |

## One wall, two ways through

**Piercing** answers whether this pellet can continue after its own hit.
**Follow-through** answers whether a later pellet can use a hole that is
already open. It works only on straight paths and only at terrain contacts.

| Special pellet | Can cross a wall it breaks itself? | Can use a hole opened earlier in this shell? |
| --- | --- | --- |
| Both off | No | No |
| Piercing only | Yes, if it clears the voxel and pays the cost | No |
| Follow-through only | No | Yes |
| Both on | Yes, if it clears the voxel and pays the cost | Yes, without paying for the missing wall |

An ordinary pellet can break a wall but never extends its own path.
Everyone can use a doorway already open at discharge. Each shell in a
burst sees the changes made by previous shells.

The [wall regression](tests/check.py) fires nine pellets at a destructible
panel. The first can break it. Pellet three arrives later. The table counts
direct hits on the target behind it in this particular lane.

| Piercing mode | Special count | Follow-through | Rear hits | Why |
| --- | ---: | --- | ---: | --- |
| Beam, budget 1 | 2 | On | 0 | The first exhausts its budget. The third is ordinary. |
| Beam, budget 1 | 3 | Off | 0 | The third keeps its original stop. |
| Beam, budget 1 | 3 | On | 1 | The third finds the opening. |
| Kinetic, budget 125 | 3 | Off | 1 | The first pays to cross. |
| Kinetic, budget 125 | 3 | On | 2 | The first crosses and the third uses the hole. |

All pellets launch together. Path length determines arrival time. The engine
checks every equal-distance contact for openings **before** rolling any hits
in that group. Launch order breaks ties for damage. An equal-time pellet
cannot borrow its neighbour's opening. The camera, frame rate and skip
button do not decide which pellet lands first.

## Explosive entry and spawning

To turn the first three pellets into explosive penetrators, replace the
example's `damageType` line with these four lines. Keep the same indentation.

```yaml
    damageType: 3              # Terminal HE blast
    blastRadius: 2
    hitAnimation: 0
    pierceAOEDamageType: 1     # Direct AP on an attempted crossing
```

Each special pellet can make several direct entry hits and at most one
terminal blast. An obstacle that is already too costly triggers the blast
immediately. A failed entry attempt can leave direct damage and a blast
at the same location. A victim killed by AP keeps the AP collapse animation.
A penetrator that exits the map or runs out of power at range loses its
terminal payload. Earlier damage stands.

For a spawning shell, add `spawnUnit` and `spawnUnitChance`, or `spawnItem`
and `spawnItemChance`, to the clip. Each eligible terminal hit gets its own
chance and location. The game places the results after the shell's damage.
The new units are safe from their own shell. Later shells and secondary
terrain explosions can still hurt them.

## Reading the implementation

| Stage | Where to look in the patched OXCE source |
| --- | --- |
| Rules | `Mod/RuleItem.cpp` reads the optional fields and gives short loadout examples. Its header handles defaults and inheritance. |
| Launch | `ProjectileFlyBState::createPellets` assigns special status by launch index, rolls the paths and chooses a camera path. A guided penetrator splits on the final leg. Each special pellet inherits the carrier's remaining budget. |
| Flight | `advancePellets` schedules contacts. `Projectile::recheckTerrain` retraces a ray only when its original terrain voxel is empty. Curved shots use their travelled arc length. |
| Contact | `hitPellet` selects damage and power. `ProjectilePenetration::resolve` handles both single rounds and eligible pellets. Its per-projectile history prevents a direct second hit on the same body, including a 2×2 unit. |
| Finish | `ExplosionBState` completes casualties and deferred spawns. One shell consumes one round. The action retains its OXCE TU cost. Extra pellets share a cap of one additional XP per stat. |

The piercing header defines `OXCE_PROJECTILE_PIERCING` for the optional calls
in the shotgun patch. No manual build flag is needed. Removing either patch
and rebuilding leaves the other usable. The [four-build suite](tests/README.md)
checks these paths against stock OXCE.

Further reading · [Shotgun rules and presentation](README.md#shotgun-rules-for-modders)
· [Piercing rules and costs](PIERCING.md#rules) · [Install and reverse](INSTALL.md)
