# OXCEjuice and OXCE3D

## Juice Experimental 2 · current port

[OXCEjuice Experimental 9](https://github.com/b0realis/OXCEjuice/releases/tag/v8.7.2-juice-test.9) adds the projectile and blast rules to classic OXCE. The separate [OXCE3D 1.21 Juice Experimental 2](https://github.com/b0realis/OXCE3D/releases/tag/v1.21-juice-experimental.2) already includes them in classic ISO, 3DIso and first person. Use [the fork’s own code](https://github.com/b0realis/OXCE3D/tree/v1.21-juice-experimental.2) for 3D work. Applying a classic patch over that tree would duplicate changes.

The [ammo examples](MODDING.md) and [blast controls](EXPLOSIONS.md) apply to both. The 3D fork retains its cameras, hitbox options, dual weapons and shared experience cap. Compare outcomes between views with the **same hitbox setting**. Changing the collision model can legitimately change a hit. For installation and 3D-specific behaviour see the [fork guide](https://github.com/b0realis/OXCE3D/blob/v1.21-juice-experimental.2/docs/JUICE.md).

### What the three views agreed on

- **Blast suite.** Each view ran 75 actions and two invalid-rule checks for each of the stock, sprite and voxel hitbox configurations. With the configuration held fixed, the recorded results matched between views, including final gameplay RNG.
- **Facing.** In a controlled test, seven direct explosive hits against a protected front and unprotected underside cost 280 HP with directional hits off and 0 HP with them on.
- **40K incendiary clip.** At three tiles, the original six-pellet clip caused six blasts and 86 HP loss. One special pellet left five direct pellets and caused 48 HP loss. One total pellet caused 18 HP loss. All three spent one round and 12 TU. The 12 replays covered all three views plus skipped flight. [Rules and the classic comparison](MODDING.md#the-arbites-shotgun-in-warhammer-40000)

These were controlled encounters. They cover the tested weapons and settings. For a discrepancy, record the mod version, weapon, clip, camera, hitbox mode, flight speed and both blast options.

---

## Historical notes before the port

The following measurements and recommendations describe earlier OpenXcom3D builds **before** the Juice integration. They explain why a direct patch application was unsuitable. The old skip differences and missing features below describe those baselines.

**Original recommendation** · Port the timing fix first. Keep Oxce3D's training rules and leave piercing opt-in.
The sampled mod rules loaded successfully in both engines. A direct patch
would conflict with the existing 3D combat code and change how quickly
soldiers gain experience.

## Three views on Oxce3D 1.21

A separate pre-merge check on [Oxce3D main at 622089b](https://github.com/b0realis/OpenXcom3D/tree/622089b)
rendered the same battle action in classic ISO, 3DIso and first person.
The test used the software renderer at 640×400, pellets in flight enabled,
fire speed 6 and seed 10001. Six real loadouts at 3 and 11 tiles, played
normally and skipped in all three views, gave 72 shots. The rig invoked
the same snapshot action in each view to isolate rendering. It did not
exercise mouse aiming or GPU presentation.

**Switching views preserved every measured combat result.** Skipping
changed HP loss in seven of the twelve cases. Stun and the final combat
RNG changed in eight.
Each cell gives target HP lost during normal playback and on skip.

| Loadout | 3 tiles | 11 tiles |
| --- | ---: | ---: |
| X-Piratez sawed-off | 9 / 7 | 0 / 0 |
| The X-Com Files shotgun | 40 / 45 | 0 / 0 |
| Final Mod Pack pump action | 43 / 36 | 14 / 14 |
| TWoTS shotgun | 50 / 50 | 25 / 25 |
| TWoTS HG cannon, `STR_HG_FL_AMMO` | 41 / 59 | 45 / 61 |
| TWoTS dart gun | 23 / 47 | 18 / 23 |

The TWoTS shotgun at three tiles changed its final RNG and stun (5 to 6)
despite identical HP loss. Compare the entire result when porting
Juice’s distance-based impact ordering. Preserve Oxce3D’s own damage
and training rules in the comparison.

### Piercing visuals to verify during the port

A dry run on 1.21 found patch conflicts in 16 distinct source files
across the two patches. These builds have separate renderers. Juice's [wall replays](README.md#five-replays-with-the-ufo-rifle)
are classic OXCE. The 1.21 check covers existing pellet flight only.
That build predated Juice piercing and saved wall marks.

- Emit a single world-space contact from the simulation with the entry
  voxel, face, outcome and first clear exit if one exists. Project it in
  each camera, including the soldier preview. Never roll damage again
  when drawing a second view.
- For a puncture, show a gold flash and a short spray beyond the panel.
  Anchor the chip or scorch to the face. Check both sides, a rotated
  camera, night vision, smoke, save/load and replacement of the wall.
- For a breach, throw a few chips through the opening. Leave no decal
  floating in empty space. A failed crossing gets the normal stop effect.
  Test a second shot through the same spot in each case.
- Check entry and exit visibility independently. A first-person shooter
  should never see the exit spark through an intact wall. Use the same
  occlusion and light checks as other impacts and keep the shot moving.

## Earlier comparison on Oxce3D 1.20

This comparison used two separate engines on Apple M4, the local Juice
patches together on OXCE 8.7.1 (`f0134ef`) and
[Oxce3D 1.20 at a704310](https://github.com/b0realis/OpenXcom3D/tree/a704310e82fce74acc345809810930040ca688c6)
with its game mod enabled. No merged executable was built.

## Installed rules

Both loaders returned the same item counts and the same sampled fields
for every item with a positive pellet count. These include ammunition and
self-contained weapons. The comparison covered count, spread mode, spread,
choke, power, direct damage, radius, resistance, spawn flags, waypoints,
arcing and battle type.

| Profile | Items | Pellet definitions | Pellets per shot |
| --- | ---: | ---: | ---: |
| UFO | 145 | 0 | — |
| Terror From the Deep | 150 | 0 | — |
| X-Piratez o2 | 4,030 | 87 | 2–25 |
| The X-Com Files 4.2 | 2,678 | 42 | 2–12 |
| Final Mod Pack 4.1 | 492 | 7 | 5–10 |
| The World of Terrifying Silence 2.8 | 488 | 3 | 4–6 |

All 139 pellet definitions had direct damage, zero radius and no item
or unit spawn. None of the profiles enabled piercing or follow-through.
The TWoTS dart pack uses behaviour 2. Both engines reserve the choke
formula for behaviour 1 and use the standard formula for the dart pack.

**Other mods need one particular check.** Juice gives every pellet the
full payload by default. A mod that already combines pellets with HE or
spawns could produce multiple blasts or units. Setting
`shotgunSpecialPellets: 1` limits the payload to the aimed pellet while
retaining extra direct hits. For the old single HE impact with no extra
hits, use `shotgunPellets: 1`. See [the combined rules](COMBINED.md).

## What changed when firing

The [headless battle fixture](tests/shotgun.cpp) fired unmodified weapons
and clips at a high-health target in a cleared lane. Each loadout used
12 shot seeds (10001–10012) at three tiles and again at eleven tiles on
the map edge, at fire speed 6. Each engine reused the same New Battle
configuration for a profile. No ammo overrides were loaded. These are
snap shots through the battlescape state queue, without manual FPS aim.

**All 144 paired shots matched on hit count, TU and ammunition.** Both
engines counted 409 hits. Each shot consumed one round. The table counts
shots where the indicated result changed, out of 24 per row.

| Loadout | HP damage differed between engines | Firing XP differed | HP damage changed on skip in Oxce3D |
| --- | ---: | ---: | ---: |
| X-Piratez sawed-off, buckshot | 14 | 19 | 10 |
| The X-Com Files shotgun | 17 | 19 | 5 |
| Final Mod Pack pump action | 17 | 13 | 12 |
| TWoTS shotgun | 15 | 12 | 11 |
| TWoTS dart gun, dart pack | 18 | 7 | 18 |
| TWoTS HG cannon, `STR_HG_FL_AMMO` | 17 | 6 | 18 |
| **Total** | **98** | **76** | **74** |

- In all 76 XP differences Juice awarded two firing XP and Oxce3D awarded
  one. Juice keeps the aimed hit's OXCE training and caps extra hits
  together. Oxce3D caps the whole group. Preserve that cap in Oxce3D.
- **Skipping flight changed HP loss in 74 Oxce3D shots.** A single skip
  reproduced repeated skips. Disabling drawing produced the same differences.
  Juice matched normal playback on all 144 shots, including final combat RNG.
  The ordinary UFO rifle control matched across both engines and playback
  modes for all 24 shots.
- For a concrete example, the Final Mod Pack pump action at three tiles
  with seed 10001 scored two hits for 16 TU. Oxce3D dealt 43 HP normally
  and 36 when skipped. Juice dealt 40 either way. This test measures
  reproducibility. It does not establish a general damage buff or nerf.

In Oxce3D, `ProjectileFlyBState::cancel` advances every path to its end.
`flyGroup` then sees several landings together and chooses a round for
the final impact. That can change which hit receives which damage roll.
Juice visits the same distance groups even when fast-forwarding, with
launch order breaking ties. This is the first change worth porting.

## Integration boundary

The earlier 1.20 check against a clean copy of Oxce3D's pinned OXCE source
gave the following file counts.

| Juice patch | Files edited by both projects | Direct application failures | Unresolved after three-way application |
| --- | ---: | ---: | ---: |
| Shotgun | 17 | 8 | 8 |
| Piercing | 18 | 12 | 9 |
| Both together | 22 | 16 | 14 |

Even a clean text merge needs review. Both versions of
`ProjectileFlyBState.h` declare `_pellets` with different ownership and
types. Oxce3D also owns a second weapon and exposes live paths to its cameras.

1. **Keep one simulation for a volley.** Preserve Oxce3D's firing origins,
   spread, recoil, dual-wield accuracy, training cap and costs. Apply the
   distance ordering to both guns. Test normal flight and one-click skip
   for single guns, alternating fire and simultaneous volleys.
2. **Keep the 3D collision and display hooks.** Use the same sprite or
   voxel hit test for initial flight and rechecks. Verify glass, close
   shots, friendly fire, quick deaths, tracers, camera tracking, sound,
   kill feed and TWoTS acid feedback in classic ISO, 3DIso and FPS.
3. **Port optional payloads and piercing separately.** Protect existing
   explosive and spawning ammo during migration. Test curved and guided
   paths, stairs, large units, secondary explosions and scripted damage.
   Render saved impact marks on the correct wall face in both 3D views
   and check fog, demolition and old saves. An intact wall still blocks
   later shots. Progressive wall weakening remains out of scope.

The [four-build regression suite](tests/README.md) measures OXCE
simulation work. Its timings exclude rendering. FPS, Steam Deck performance,
campaign saves and third-party mod combinations still need a merged build
and their own checks.
