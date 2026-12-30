# One projectile patch for OXCE

[Blast settings](EXPLOSIONS.md) · [Inspect the diff](unified-projectiles.patch) · [Test weapon](#try-a-mixed-shell) · [Regression tests](tests/README.md)

For Yankes and Meridian, this is a single source diff from clean OpenXcom Extended. It brings the flight and impact code from [Oxce3D-Juice at 29a1ee6](https://github.com/b0realis/OXCE3D/commit/29a1ee63c35083f0decc73124014a8775ea133cb) back to classic ISO. It includes shotgun flight, per-pellet payloads, optional piercing and blast controls. No OpenXcom3D assets, renderer, paired weapons or build-time downloads are required.

**Apply this file alone.** The independent [shotgun](shotgun.patch) and [piercing](piercing.patch) proposals remain available for separate review. For the blast changes alone, use [explosions.patch](explosions.patch) on clean OXCE. They overlap this patch. Experimental 9 uses only the unified patch on [OXCE 8.7.2 at `b98e252`](https://github.com/MeridianOXC/OpenXcom/commit/b98e252dac417ffed339aa76c0c2211a26bfe962). Linux Test 7 used the earlier pair.

## Apply and inspect

Start in a clean OXCE checkout with `OXCEjuice` alongside it. The patch targets [8.7.2 at b98e252](https://github.com/MeridianOXC/OpenXcom/commit/b98e252dac417ffed339aa76c0c2211a26bfe962) and also applies to [8.7.1 at f0134ef](https://github.com/MeridianOXC/OpenXcom/commit/f0134ef8065799c7723953d64b565f7832bfd782).

```sh
git apply --stat ../OXCEjuice/unified-projectiles.patch
git apply --check --whitespace=error-all ../OXCEjuice/unified-projectiles.patch
git apply --whitespace=error-all ../OXCEjuice/unified-projectiles.patch
git status --short
```

[Build OXCE as usual](INSTALL.md#3-build-the-game). The 36 files include two new files, `ProjectilePenetration.h` and `.cpp`. CMake and Visual Studio include both. To reverse an unmodified application, use the same file with `git apply --reverse --check` and then `git apply --reverse`.

## Where to start the review

Thanks to **[pWWWa](https://github.com/pwwwa)** for the [grouped flight loop](https://github.com/pwwwa/oxce-brutal-ai-akimbo-test/blob/6426db4df266c9f80f169156441215dbf3ae2181/src/Battlescape/ProjectileFlyBState.cpp#L1246) and [piercing work](https://github.com/pwwwa/oxce-brutal-ai-akimbo-test/blob/6426db4df266c9f80f169156441215dbf3ae2181/src/Battlescape/Projectile.cpp#L1396) that inspired this design. Thanks to **Yankes** for the special-pellet count, **[Mumble](https://github.com/mumblezmumblez)** for testing, individual pellet feedback and the wall-break suggestion, and **Meridian** for maintaining OXCE.

1. **Launch.** In `ProjectileFlyBState.cpp`, `fire` rolls the aimed path and `addShell` assigns the remaining paths in launch order. `ProjectileRound` owns its path. The map borrows a camera subject and the group for drawing. A miss can lose its own payload without cancelling other hits.
2. **Flight.** `fly` preserves OXCE's movement steps for single shots. `advanceVolley` groups simultaneous pellet contacts by distance. All pellets in a tie check the same cover before damage rolls run in launch order. A skip advances the same simulation.
3. **Changing terrain.** The line and arc tracers in `TileEngine.cpp` recheck the untravelled path when geometry changes. A new obstacle can intercept an incoming round. With follow-through enabled, a later special pellet on a straight path can use a real breach.
4. **Impact.** Both timing paths call `resolveContact`. `ProjectilePenetration::resolve` pays for one crossing, remembers bodies already hit and restricts an intact wall crossing to that round and wall face. A penetrating explosive delivers its blast at the terminal stop. Normal pellets only deal direct damage.
5. **Aftermath.** In Auto or Unit mode, the strongest exposure counts once per body per pellet blast, even on stairs. `finishVolley` defers deaths and spawns until the last contact. Stock OXCE keeps the aimed hit's XP and caps the extras together. This differs from the shared XP cap in the 3D fork. A new discharge sees the previous one's terrain changes.

## Try a mixed shell

In a disposable UFO test mod, use this rifle clip in New Battle. The same example appears beside `addShell` in the patch.

```yaml
items:
  - type: STR_RIFLE
    compatibleAmmo: [STR_RIFLE_CLIP]
  - type: STR_RIFLE_CLIP
    power: 40
    damageType: 1
    damageAlter: {ToTile: 1.0}
    shotgunPellets: 7
    shotgunSpecialPellets: 2  # Aimed plus one more
    shotgunSpread: 15
    shotgunNormalPower: 5     # Base power for each of the five ordinary pellets
    pierceType: 1             # Each penetrator pays its own costs
    pierceKeepWalls: true     # A puncture leaves the panel solid
```

Aim through a thin wall. Only two pellets can pierce, and they still need enough power. The other five stop there. A preserved wall blocks the next shot too. Add `pierceWallBreakChance: 20` to let each eligible crossing attempt normal destruction one time in five. The damage roll still has to beat the panel's armour.

Set `shotgunSpecialPellets` to `0` for direct hits only, or `1` for just the aimed payload. Without an explicit or inherited value **every pellet is special**. Review existing explosive and spawning ammo before adopting this default. Piercing and follow-through are both off unless enabled. See [the combined examples](COMBINED.md) for more cases.

## Verification

The patch applies and reverses cleanly on both revisions. Experimental 9 targets OXCE 8.7.2 for runtime testing. The [regression suite](tests/README.md) compares four builds, with additional [blast tests](tests/README.md#blast-tests) against the standalone and unified builds.

| Build | Launches | Actions |
| --- | ---: | ---: |
| Stock OXCE | 33 | 362 |
| Shotgun only | 217 | 1,267 |
| Piercing only | 146 | 167 |
| Unified patch alone | 400 | 1,450 |
| **Total** | **796** | **3,246** |

Cases included off-map pellets, changes to cover during flight, tied contacts, chain explosions, large targets, spawned units, scripted XP and normal versus skipped flight. Separate tests used controlled AP and HE rounds in X-Piratez, The X-Com Files, Final Mod Pack and Warhammer 40,000. These checks cover the tested ammunition and scripts. They do not establish balance for every mod weapon.

In Experimental 8, the seven-pellet example above also ran unchanged on both upstream revisions on Apple silicon. With a saved New Battle squad, 16 seeded shots scored nine hits behind the test wall and left the wall intact. Normal, skipped and repeated playback agreed on combat results and the final random state. For a fair comparison, generate the New Battle squad once before recording the first result.
