# Modding OXCEjuice · from buckshot to tank armour

[Experimental 9](README.md#try-it) · [Payloads](#choose-the-payload) · [Cover](#shoot-through-cover) · [Blasts](#balance-a-blast) · [Effects](#sound-and-graphics) · [Migration](#port-an-existing-mod) · [Troubleshooting](#check-your-work) · [C++ walkthrough](UNIFIED.md)

Pick a familiar weapon and change one thing between shots. The examples below turn the UFO rifle into a test weapon, keeping its inventory art, magazine and firing modes. They use the **unified Experimental 9 engine**. The rule names also work in [OXCE3D Juice Experimental 2](https://github.com/b0realis/OXCE3D/blob/v1.21-juice-experimental.2/docs/JUICE.md). The profile instructions here are for classic Linux.

## Build your first clip

Launch the [classic build](README.md#try-it) once with your own UFO files, then quit. Under the [test profile](README.md#test-profile) create this small mod. Keep the four demo mods disabled while using it. They edit the same clip.

```text
mods/
└── RangeTest/
    ├── metadata.yml
    └── Ruleset/
        └── range.rul
```

**`metadata.yml`** tells OXCE which game owns these item IDs.

```yaml
name: "Rifle range"
version: "1.0"
description: "Test one clip at a time in UFO New Battle."
master: xcom1
```

**`Ruleset/range.rul`** gives the rifle seven ordinary pellets.

```yaml
items:
  - type: STR_RIFLE_CLIP
    shotgunPellets: 7
    shotgunSpecialPellets: 0
    damageType: 1
    power: 12
```

1. Enable **Rifle range** under **UFO → Mods**, apply and start **New Battle**. Bring a rifle and spare clips.
2. Save near a target with a clear lane. Fire once. Watch for several trails and a single round spent. Some pellets may miss or overlap.
3. Quit, replace `range.rul` with **one** [example](README.md#for-modders) and restart. Try [a shot that breaks cover](examples/ap-breach.rul) and [the same shot that keeps it](examples/ap-puncture.rul). Reuse the save for a comparison.
4. To go back, disable **Rifle range**. Keep backups outside `Ruleset/` so OXCE never loads two copies.

![Seven red pellet trails spread across a clearing, with their shadows below](pictures/seven-pellets.png)

*Watch the gap between the trails widen. [Compare your first shot with the replay](pictures/seven-pellets.gif).*

### Where a rule goes

| Change | Put it here |
| --- | --- |
| Count, special payload, damage, penetration, trails and impact sounds | The **clip** under `items`, or the weapon itself if it supplies its own ammo |
| `shotgunChoke` | The **weapon**, for grouped spread |
| `blastDamageModifier` | The **unit type** under `units` |
| `blastVsLargeModifier` | The **damage item** under `items`. Ammo can override its launcher. |
| Blast counting and armour choice | Top-level `recommendedUserOptions` or `fixedUserOptions` |

Use spaces for YAML indentation. When combining examples, keep one top-level `items:` list and one entry per item ID. Swap UFO IDs and resource indices for your mod’s own entries. A ruleset needs an engine that implements its fields. Copying these files into unpatched OXCE cannot add the C++ behaviour.

## Choose the payload

All pellets leave together. `shotgunPellets` sets the total. `shotgunSpecialPellets` assigns full projectile processing to the first N paths, starting with the aimed one. Depending on the ammo, that can mean a direct hit, explosion, spawn or piercing attempt. An ordinary pellet always deals a direct impact.

| `shotgunSpecialPellets` | On a ten-pellet shell |
| --- | --- |
| Omitted | Inherit the parent count. With no override, all ten are special. |
| `0` | All ten are ordinary. No piercing, blasts, spawns, follow-through or wall-break rolls. |
| `1` | Only the aimed pellet carries the payload. The other nine still fly. |
| `3` | The aimed pellet and two others carry the payload. Seven deal direct damage. |
| `N` | The first N pellets, including the aimed one, up to the total count. |
| `-1` | All ten are special. Use this to reset an inherited count. |

The game assigns roles **at launch**. If the aimed pellet flies off the map, its payload goes with it. Another pellet cannot take its place.

Use `shotgunPellets: 0` for a conventional round. It can still pierce if enabled, and ignores the special count. With `shotgunPellets: 1` the special count matters. Setting both counts to one gives exactly one full payload.

### Three explosive charges and seven AP pellets

Replace `range.rul` with this clip. The ordinary pellets use their own power and damage type. Try `shotgunSpecialPellets: 1` and count the large flashes. Next try `0`. The ten paths remain.

```yaml
items:
  - type: STR_RIFLE_CLIP
    shotgunPellets: 10
    shotgunSpecialPellets: 3      # Aimed pellet and two others
    shotgunFollowThrough: false   # Set true to let those three use earlier holes
    damageType: 3                 # UFO high explosive
    power: 18                     # Per HE charge
    shotgunNormalDamageType: 1    # Optional. AP for the seven ordinary hits
    shotgunNormalPower: 12        # Optional. Base power of each AP pellet
    blastRadius: 2
    hitAnimation: 0               # Blast frames in X1.PCK
    shotgunPelletHitAnimation: 26  # Direct impact frames in SMOKE.PCK
    # Optional. Each special hit tries once after the whole shell lands.
    # spawnUnit: STR_SECTOID_SOLDIER
    # spawnUnitChance: 100
```

The clip gives each HE charge its own blast. In Auto or Unit mode, each pellet blast checks a standing unit once using the strongest exposure that reaches it, even for a four-tile Reaper. Terrain and loose items still take damage per tile.

If you enable spawning, OXCE resolves the whole shell's damage before placing its new units or items. A hatchling is safe from the shell that spawned it. The next shell in an auto burst can hit it.

[See the spread and the impact side by side](README.md#mixed-shell-example). The spawn lines are commented out. To test them, use a throwaway battle, remove both comment marks and keep the two fields aligned under the clip. Each qualifying special pellet makes its own attempt. A full or invalid tile can prevent placement.

### Optional damage for ordinary pellets

Omit both fields to inherit the ammo's damage and power. In the example above, omitting only `shotgunNormalPower` gives the AP pellets power 18. Omitting only `shotgunNormalDamageType` gives them direct HE damage at power 12. Neither change adds blasts.

| Ammo rule | When set | When omitted |
| --- | --- | --- |
| `shotgunNormalDamageType` | Select a standard OXCE damage type by ID (0–19). This starts from that type's own rules. | Use the ammo's full `damageType`, including its local `damageAlter` changes. |
| `shotgunNormalPower` | Set the base power per ordinary pellet. Zero is a valid base. | Use the ammo's `power`. |

OXCE still applies damage bonuses, range falloff and armour. For compatibility,
the aimed special pellet of a direct, non-piercing shell keeps OXCE's zero-distance
damage calculation. Ordinary and piercing pellets pay for the distance travelled,
including any earlier guided legs. A weapon with
`ignoreAmmoPower: true` supplies the power for both groups. If an inherited
item already sets an override, use `-1` on that field to clear it. An explicit
type ID, even the same ID as the ammo's, selects the base type without the
ammo's `damageAlter`.

| Idea | Special pellet settings | Ordinary pellet settings |
| --- | --- | --- |
| Breaching shell | One HE charge (`damageType: 3`) | AP shot (`shotgunNormalDamageType: 1`) stops at the original wall. The next shell can use the hole. |
| Capture round | One plasma hit (`damageType: 5`) | Stun pellets (`shotgunNormalDamageType: 6`) can knock out a survivor. The plasma hit can still kill. |
| Corrosive canister | Acid (`damageType: 8`) with a small blast radius | Low-power AP fragments (`shotgunNormalDamageType: 1`) |
| Brood shell | One special pellet with `spawnUnit` | Acid droplets (`shotgunNormalDamageType: 8`). The spawn arrives after all hits. |

## Shoot through cover

**Piercing** follows one projectile beyond its own hit. **Follow-through** lets a different, later special pellet use a gap that has opened during the same shell. Both default to off. A mark on a solid wall only records a crossing.

| Contact | What the next pellet sees |
| --- | --- |
| A gap already exists when the gun fires | Every path can use it. |
| Two pellets reach the same wall together | Both encounter the wall, even if the first damage roll destroys it. |
| A pellet destroys the panel earlier in the flight | Only a later straight special pellet with `shotgunFollowThrough: true` can use the new gap. |
| A projectile leaves a hole or scorch mark | The panel still blocks sight and movement. A second projectile must earn its own crossing. |
| A door closes ahead of a pellet | The door can intercept it. |
| A new shell leaves the gun, including the next round in a burst | The shell sees the updated map. |

An ordinary pellet can destroy a panel but stops at contact. For a mixed penetrating shell, start with the [commented AP and stun clip](test-mod/CombinedTest/Ruleset/combined_test.rul). Three penetrators each get a separate budget. Seven stun pellets stop at the wall. [Watch the shot](README.md)

### Tune a wall crossing

Use [the controlled wall rifle](examples/ap-break-chance.rul) for the comparison. Its `accuracyAuto: 500` and `RandomType: 3` isolate a test. Omit those overrides when returning to normal weapon balance.

| Ammo field | Default | Try this |
| --- | --- | --- |
| `pierceType` | `0` off | `1` kinetic loses hitting power as it spends its budget. `2` beam uses the power at that range, with a separate budget for continuation. |
| `piercePowerCap` | `0` uses firing power before falloff | A positive value replaces the budget. The engine clamps it to 0–1,000. It cannot make a weak damage roll break a wall. |
| `pierceKeepWalls` | `false` | `true` allows a puncture on ordinary wall faces. Doors, floors, objectives and explosive scenery follow their normal rules. |
| `pierceWallBreakChance` | `0` percent | With walls kept, `20` gives each eligible contact a one-in-five chance to **try** normal destruction. `100` always tries. A weak shot can still fail. |
| `pierceAOEDamageType` | `1` AP | Pick type 1–19 for an explosive penetrator’s entry hit. It detonates at its terminal stop. |
| `shotgunFollowThrough` | `false` | `true` allows later straight special pellets to use a real breach. |

**Work the numbers.** At `ToTile: 1.0`, a 10-armour panel costs 10 power. Start at 40 and cross two panels. The kinetic round has 20 left before other losses. A round starting at 10 stops at the first panel because it needs a positive balance to continue. Clearing the struck voxel or earning a preserved-wall crossing is still required.

| [Breach](examples/ap-breach.rul) | [Kinetic chip](examples/ap-puncture.rul) | [Beam scorch](PIERCING.md#keep-the-wall-standing) |
| :---: | :---: | :---: |
| ![Open gap in brickwork](pictures/breach.png) | ![Chipped brick around a bullet hole](pictures/kinetic.png) | ![Dark rim of a beam mark](pictures/beam.png) |

*The same panel after three different shots. Only the gap gives the next ordinary round a way through.*

**What about a living target?** It must lose HP before a round can cross it. The cost uses maximum HP, pre-hit armour on the struck side and damage modifiers. A survivor can still be pierced. [Full contact costs, guided shots and limits](PIERCING.md#rules)

## Balance a blast

Try a rocket against the same vehicle from the front and rear. Then hit the ground beside it. In **Options → Advanced → OXCE**, scroll down to **Battlescape**. The two switches answer different questions.

| Question | Rule | Values |
| --- | --- | --- |
| How often does a body take damage from this explosion? | `oxceBlastHitMode` | `0` Auto (default), `1` Unit, `2` Tile |
| Which armour absorbs a direct explosive hit? | `oxceDirectionalExplosiveHits` | `false` usual blast rules (default), `true` use the incoming direction for the directly struck unit |

**Unit** takes the strongest exposure after cover and distance once per body per explosion. **Tile** handles every occupied tile separately. **Auto** uses Unit for grouped pellet blasts and Tile for other blasts. In the standalone explosion patch, Auto uses Tile. A secondary fuel drum starts a fresh explosion. Terrain and loose items still resolve per tile.

**Directional hits** need a projectile that stops on the unit with a horizontal component to its final approach. A guided shot uses its final leg. A purely vertical hit, a wall impact, a timed grenade and splash on other units use normal explosion rules. Try Unit with directional hits so a second tile of the same tank cannot also take splash underneath.

### Give a Reaper a weakness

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

OXCE reads recommendations during its initial recommended-options pass. In an existing profile, set the two options in the menu yourself. To require the values, replace `recommendedUserOptions` with `fixedUserOptions`. Record your settings before testing a fixed ruleset.

**Mumble’s example** starts with a 50-point roll, 30 effective armour, neutral resistance and normal HP conversion. That leaves 20 HP to scale.

| Trial | Reaper | Incoming item | HP lost before damage scripts |
| --- | ---: | ---: | ---: |
| No modifiers | ×1 | ×1 | 20 |
| Reaper vulnerability alone | ×2 | ×1 | 40 |
| Grenade above | ×2 | ×2 | **80** |
| Grenade in the [bundled blast example](examples/blast-armour.rul) | ×2 | ×0.5 | **20** |

- Both factors default to 1 and accept finite, non-negative values. They apply only to **large bodies under per-unit resolution**, including grouped pellets in Auto. A one-tile soldier overlapping a floor stays small.
- An explicit or inherited ammo factor replaces its launcher’s factor. Set `1.0` on the clip to cancel a launcher bonus. A self-powered weapon or grenade contributes once.
- Positive HP loss is scaled after armour and conversion, then rounded once. Zero stays zero. Stun, armour wear, wounds and scenery damage keep their own rules. Damage scripts still have the final say.

[Full blast mechanics and engine notes](EXPLOSIONS.md)

## Sound and graphics

The [seven-pellet UFO demo](test-mod/ShotgunTest/Ruleset/shotgun_test.rul) keeps the aimed rifle trail and gives the other six pellets pistol trails. Early impacts get a laser flash and up to two quiet heavy cannon sounds. The last impact keeps the rifle effect.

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
| `shotgunPelletHitAnimation` | First `SMOKE.PCK` frame for early direct hits and for **any** direct hit from area ammo, including the last. Set `-1` to hide those flashes. Uses the ammo's `hitAnimFrames` and `explosionSpeed`. | Use the ammo's `hitAnimation` for direct ammo. No small flash for area ammo. |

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
debug view shows the special count, follow-through, ordinary damage and presentation settings.

### Other OXCE controls

| Rules | Where | Effect |
| --- | --- | --- |
| `shotgunPellets` | Ammo | Total count including the aimed pellet. Use 0 for a normal round or at least 2 for a spread. The shotgun patch rejects counts outside 0–4,096 when loading the rules. |
| `shotgunBehavior`, `shotgunSpread` | Ammo | Mode 0 reduces accuracy for successive pellets. Mode 1 groups around the aimed path. Spread defaults to 100. |
| `shotgunChoke` | Weapon | Adjusts grouping in mode 1. Defaults to 100. |
| `fireSound` | Ammo or weapon | Sound at the muzzle. Ammo takes priority. |
| `bulletSpeed` | Ammo and weapon | Adjusts travel speed for every path. |
| `hitAnimation`, `hitAnimFrames`, `explosionSpeed` | Ammo | Impact art, number of frames and animation speed. |
| `vaporColor`, `vaporDensity`, `vaporProbability` | Ammo or weapon | Underwater trails. Append `Surface` to each name for land missions. |

## Port an existing mod

First inspect the **loaded** clip, including parent rules, in the Ufopaedia’s **Stats for Nerds** view. Check ammo slots separately. A multi-mode weapon may use a different clip for its incendiary action. Check explosive and spawning ammo first, then test direct buckshot near cover.

### The Arbites shotgun in Warhammer 40,000

A [survey of 145 multi-pellet definitions](tests/README.md#40k-incendiary-ammunition) across four mod versions found one area-damage clip. In **40K 039**, `STR_SHOTGUNPD` uses `STR_SHOTGUN_SHELLS_INC` in slot 2. Stock OXCE’s extra-pellet loop handled direct ammo only. Juice gives all six incendiary pellets a path and, by default, a payload.

| Intended result | Configure the clip | Blasts in the test | Target HP lost |
| --- | --- | ---: | ---: |
| Use all six charges | Leave the original clip unchanged | 6 | 86 |
| Keep the spread with just one charge | `shotgunSpecialPellets: 1` | 1 | 48 |
| Reproduce the original single projectile | `shotgunPellets: 1` with the aimed pellet special | 1 | 18 |

These are results from **one encounter** at three tiles, seed 10001. All three shots cost 12 TU and one round. The five ordinary pellets explain why one special pellet can still hurt more than one total pellet. The [earlier classic comparison](tests/README.md#40k-incendiary-ammunition) and [3D fork check](OXCE3D-COMPATIBILITY.md) agreed on these HP losses. Scripts, target armour and other mod versions can change the outcome.

For an add-on loaded after 40K, this minimal override preserves all six paths and gives only the aimed pellet a charge.

```yaml
items:
  - type: STR_SHOTGUN_SHELLS_INC
    shotgunSpecialPellets: 1
```

Use the 40K master for that example. The UFO test profile above has no Arbites clip. If you also want the ordinary pellets to do AP damage, specify `shotgunNormalDamageType: 1` and set `shotgunNormalPower` deliberately. Otherwise they use the clip’s damage type and power as direct hits.

## Check your work

| Symptom | First check |
| --- | --- |
| I still get many blasts | Check the effective special count on the active ammo. A barrel or secondary explosion can add another blast. |
| My tank still takes damage underneath | Verify a direct unit collision, **Unit** and **Yes**. Check `IgnoreDirection` and mod scripts. |
| My multiplier does nothing | Try a large body in Unit mode. Check damage after armour and look for an inherited ammo override. |
| The shot crosses a wall but the next one stops | A chip or scorch records a crossing. It leaves the panel solid. |
| No direct impact flash on HE ammo | Supply a valid `shotgunPelletHitAnimation` for `SMOKE.PCK`. |
| My rules seem ignored | Verify the build, selected mod, item ID, active ammo slot and any later rule overrides. Restart after editing. |

Compare a clear lane with a wall, then repeat the same shot with normal and skipped flight. Check TU, ammo, HP, stun, surviving cover and any spawned items. For a [report](https://github.com/b0realis/OXCEjuice/issues), include the build, mod version, weapon and clip IDs, blast settings, relevant rules and a save just before firing.

[Back to the replays](README.md#five-replays-with-the-ufo-rifle) · [Follow the shot in C++](UNIFIED.md) · [Regression cases](tests/README.md#regression-cases)
