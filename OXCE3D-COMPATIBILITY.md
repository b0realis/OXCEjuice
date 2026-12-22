# OXCEjuice and OpenXcom3D 1.20

**Port the timing fix first. Keep Oxce3D's training rules and leave piercing opt-in.**
The installed mod rules loaded successfully in both engines. A direct patch
would conflict with the existing 3D combat code and change how quickly
soldiers gain experience.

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

A dry application against a clean copy of Oxce3D's pinned OXCE source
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
