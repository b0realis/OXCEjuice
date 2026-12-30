# Developer walkthrough · one projectile patch for OXCE

[README](README.md) · [Inspect the diff](unified-projectiles.patch) · [Build](INSTALL.md) · [Flight and impact](#where-to-start-the-review) · [Blast damage](#follow-a-rocket-into-a-tank) · [Tests](#verification)

**Experimental 9** is classic OpenXcom Extended 8.7.2 plus [one patch](unified-projectiles.patch). For a source review, the useful boundary is a **contact**. The lone bullet and the ten pellets arrive there on different clocks, then use the same function to decide what they hit, what it costs and whether the projectile continues.

For Yankes and Meridian, the patch keeps the classic renderer and builds without 3D assets, paired weapons or build-time downloads. The original flight work came from [OXCE3D-Juice at `29a1ee6`](https://github.com/b0realis/OXCE3D/commit/29a1ee63c35083f0decc73124014a8775ea133cb). The later [3D port of the blast changes](https://github.com/b0realis/OXCE3D/commit/fb8193c9ea953f601a014d61bd34c0a34b3660e5) keeps that fork’s own training rules and cameras.

**Use one starting point.** Choose the unified patch for the released feature set or [`explosions.patch`](explosions.patch) for the two blast proposals alone. Each applies directly to stock OXCE and overlaps the other variants. The earlier [shotgun](shotgun.patch) and [piercing](piercing.patch) diffs can be reviewed individually or [as a pair](COMBINED.md). Never stack either onto the unified or explosion patch.

## Apply and inspect

Already using the [Experimental 9 engine archive](https://github.com/b0realis/OXCEjuice/releases/download/v8.7.2-juice-test.9/OXCEjuice-8.7.2-test9-source.tar.gz)? The `upstream/` directory is already patched. Follow the enclosed `SOURCE.txt` to build it directly.

For a diff against stock, start in a clean OXCE checkout with `OXCEjuice` alongside it. The patch targets [8.7.2 at b98e252](https://github.com/MeridianOXC/OpenXcom/commit/b98e252dac417ffed339aa76c0c2211a26bfe962) and also applies to [8.7.1 at f0134ef](https://github.com/MeridianOXC/OpenXcom/commit/f0134ef8065799c7723953d64b565f7832bfd782).

```sh
git apply --stat ../OXCEjuice/unified-projectiles.patch
git apply --check --whitespace=error-all ../OXCEjuice/unified-projectiles.patch
git apply --whitespace=error-all ../OXCEjuice/unified-projectiles.patch
git status --short
```

[Build OXCE as usual](INSTALL.md#3-build-the-game). The 36 files include two new files, `ProjectilePenetration.h` and `.cpp`. CMake and Visual Studio include both. To reverse an unmodified application, use the same file with `git apply --reverse --check` and then `git apply --reverse`.

## Where to start the review

Thanks to **[pWWWa](https://github.com/pwwwa)** for the [grouped flight loop](https://github.com/pwwwa/oxce-brutal-ai-akimbo-test/blob/6426db4df266c9f80f169156441215dbf3ae2181/src/Battlescape/ProjectileFlyBState.cpp#L1246) and [piercing work](https://github.com/pwwwa/oxce-brutal-ai-akimbo-test/blob/6426db4df266c9f80f169156441215dbf3ae2181/src/Battlescape/Projectile.cpp#L1396) that inspired this design. Thanks to **Yankes** for the special-pellet count, **[Mumble](https://github.com/mumblezmumblez)** for testing, individual pellet feedback and the wall-break suggestion, and **Meridian** for maintaining OXCE.

Begin in `src/Battlescape/ProjectileFlyBState.cpp`. Set a breakpoint at `resolveContact`, run the [two-penetrator clip](#try-a-mixed-shell), then compare a normal rifle shot. Both visit that breakpoint.

```text
createNewProjectile → fire → addShell
                              │
                             fly
                    ┌─────────┴───────────┐
              single steps          advanceVolley
                    └─────────┬───────────┘
                       resolveContact
                    ┌─────────┴───────────┐
             continue this path       terminal hit
             with less budget        or detonation
```

### From the muzzle to the next shell

| Stage in the [Experimental 9 diff](https://github.com/b0realis/OXCEjuice/blob/v8.7.2-juice-test.9/unified-projectiles.patch) | Code to follow | What must stay true |
| --- | --- | --- |
| [Pick paths](https://github.com/b0realis/OXCEjuice/blob/v8.7.2-juice-test.9/unified-projectiles.patch#L1603-L1700) | `fire`, `trace`, `addShell` | Roll the aimed path first. Assign payloads by launch index. A change of camera cannot move a payload. |
| [Advance](https://github.com/b0realis/OXCEjuice/blob/v8.7.2-juice-test.9/unified-projectiles.patch#L1788-L1873) | `fly`, `advanceVolley` | Single shots keep the stock voxel steps. Volleys visit contacts by distance. Skipping playback can process more groups in a tick, in the same order. |
| [Recheck cover](https://github.com/b0realis/OXCEjuice/blob/v8.7.2-juice-test.9/unified-projectiles.patch#L3263-L3317) | `SavedBattleGame::geometryRevision`, `Projectile::recheckTerrain` | A new obstacle can intercept an unflown segment, including a predicted miss. A door closing behind a round cannot catch it. |
| [Pay for a hit](https://github.com/b0realis/OXCEjuice/blob/v8.7.2-juice-test.9/unified-projectiles.patch#L1918-L2044) | `resolveContact`, `pierce`, [`ProjectilePenetration::resolve`](https://github.com/b0realis/OXCEjuice/blob/v8.7.2-juice-test.9/unified-projectiles.patch#L2771-L2888) | Only a successful continuation returns the path to flight. Charge once per crossing. Keep the remaining budget and previously struck bodies on that projectile. |
| [Finish](https://github.com/b0realis/OXCEjuice/blob/v8.7.2-juice-test.9/unified-projectiles.patch#L2381-L2393) | `finishShot`, `finishVolley`, `ExplosionBState` | Resolve every pending impact before placing spawns and processing volley casualties. A new shell sees the finished terrain and can hit the new units. |
| [Release](https://github.com/b0realis/OXCEjuice/blob/v8.7.2-juice-test.9/unified-projectiles.patch#L2396-L2410) | `releasePaths`, `Map::setProjectile` | Detach the camera and borrowed trails before destroying owned paths. Leave another state’s camera untouched. |

**Which clock runs?** A plain bullet uses normal single-shot movement. A one-pellet shell with a special, non-piercing round keeps OXCE’s instant shotgun path. Multiple pellets, ordinary-only pellets and piercing pellets use the volley path. Guided piercing shells travel as one carrier to the final leg. A carrier stopped en route delivers one payload there.

**What to inspect.** `_rounds` owns the paths. The front entry is the aimed round. The camera favours an on-map endpoint near the target. `round.special` controls the payload, `round.impact` describes the contact and `round.path->piercing` holds the crossing state. The `last` argument selects presentation. It never promotes a pellet to special.

### Why pellets cannot tunnel through a wall

Suppose A and B arrive together and C arrives later. A destroys the panel. Which of the other two can reach the alien behind it?

1. `advanceVolley` compares squared muzzle distances for straight rounds and accumulated path distances for arcs. Before the damage rolls, it freezes the stops for the next equal-distance group.
2. A and B resolve in launch order. B met the same wall. A’s damage cannot give B a free path through it.
3. When tile parts, door state or unit occupancy change, the geometry revision changes. The scheduler rechecks the remaining flight beyond `_passedSq` before choosing another group.
4. C can use the missing panel at its stop only if it is straight, special and has `shotgunFollowThrough` enabled. A puncture in an intact wall gives C no opening. It could still pay for **its own** crossing with [piercing](PIERCING.md#rules).

The two cases make useful breakpoints. [Tied and staggered impacts](tests/README.md#flight-terrain-and-special-pellets) test the scheduling boundary. [Replacing terrain during flight](tests/README.md#changes-during-flight-and-experience) tests the revision boundary.

### Follow a rocket into a tank

A projectile can fly through a tile containing a unit and actually hit a wall. Looking up the occupant at the explosion coordinates would give that wall hit the wrong armour treatment. Follow the **collision type** into the blast.

1. In `resolveContact`, an enabled directional blast with `V_UNIT` samples the last half-tile of approach. A piercing projectile that continues pays its entry damage first. Only the terminal explosion uses the approach. A single projectile passes it via `ExplosionBState::setDirectImpact`. A volley sends it inline to `TileEngine::explode`.
2. In [`src/Battlescape/TileEngine.cpp`](https://github.com/b0realis/OXCEjuice/blob/v8.7.2-juice-test.9/unified-projectiles.patch#L2999-L3067), **Auto** honours the caller’s policy. Grouped pellet blasts request `PerUnit`. Ordinary explosions and secondary terrain blasts start with `PerTile`. **Unit** and **Tile** override that choice for each explosion independently.
3. `PerUnit` tracks the peak power reaching each tile **after** distance and cover. For each body, select the [strongest exposure](https://github.com/b0realis/OXCEjuice/blob/v8.7.2-juice-test.9/unified-projectiles.patch#L3209-L3227) **before** rolling damage. Equal peaks retain the first one reached. Items still receive their own tile passes. This handles both a four-tile Reaper and a soldier extending through a floor.
4. `BlastHit` carries the direct-facing flag and the HP factor for this hit. Only the centre tile with a horizontal approach gets directional treatment. Splash, purely vertical shots and chain explosions keep ordinary armour selection.
5. In [`src/Savegame/BattleUnit.cpp`](https://github.com/b0realis/OXCEjuice/blob/v8.7.2-juice-test.9/unified-projectiles.patch#L4150-L4202), `BattleUnit::damage` uses the target’s facing. A diagonal hit keeps OXCE’s two-in-three chance of the front or rear plate and one-in-three chance of the adjacent side. The blast still wounds the torso, retains shooter spotting and honours `IgnoreDirection`. For a large body under per-unit resolution, positive HP loss after armour and conversion gets both factors and one rounding step. Damage scripts still run afterward.

**Trace the numbers.** The [Reaper example](MODDING.md#give-a-reaper-a-weakness) starts at 50, loses 30 to armour and scales the remaining 20 to 80. The [blast regression](tests/explosions.py) also forces a script result of 7. A multiplier applied before armour or after the final script would fail these checks.

### Where to change a rule

Paths below are relative to `src/`.

| Task | Start with | Also check |
| --- | --- | --- |
| Add or change an ammo field | `Mod/RuleItem.cpp` and `.h` | Inherited values, explicit zero, range validation and `Ufopaedia/StatsForNerdsState.cpp` |
| Tune a body or item multiplier | `Mod/Unit.cpp`, `Mod/RuleItem.cpp` | `TileEngine::explode` selects the ammo value over the launcher, even at explicit 1. A self-powered item contributes once. |
| Change a player option | `Engine/Options.inc.h`, `Engine/Options.cpp` and `Menu/OptionsAdvancedState.cpp` | `bin/common/Language/OXCE/` in the repository root, recommendations and fixed options |
| Change penetration cost | `Battlescape/ProjectilePenetration.cpp` | Kinetic versus beam power, guided legs, unit deduplication and the 32-contact stop |
| Change visual feedback | `Battlescape/Map.cpp`, `showPelletHit` and `playPelletSound` | Visibility, frame indices, sound caps and the [presentation tests](tests/README.md#verifying-effects) |
| Save or remove a wall mark | `Savegame/Tile.cpp`, `Savegame/SavedBattleGame.cpp` | Replacement, destruction, reload and the 16-mark limit per face |

### Accounting and replay safety

- **Ammo and time.** One discharge spends one round. The action pays its normal TU cost. A burst finishes the current discharge before the next one starts.
- **Experience in classic OXCEjuice.** For a multi-pellet shell, preserve the aimed pellet’s first-hit credit, including several blast victims. Extra hits and piercing continuations share at most one more XP per stat. A lone piercing round shares one cap across its hits. The [3D fork](OXCE3D-COMPATIBILITY.md) has its own shared cap.
- **Randomness.** Pellet impact variants and pellet or piercing vapour use cosmetic randomness. Ordinary vapour and muzzle sound selection retain upstream handling. A wall-break chance between 1 and 99 uses a seeded gameplay draw. Neither endpoint adds that draw. Compare final gameplay RNG as well as HP after normal and skipped playback.
- **Presentation.** Nearby sparks can share a flash. Count calls to `TileEngine::explode` when checking payload count. A large blast can draw multiple sprites. A direct hit from area ammo needs a small `SMOKE.PCK` frame even if it is last.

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

The patch applies and reverses cleanly on both revisions. For runtime checks, [build the test configurations](tests/README.md#build-the-test-configurations) with `combined=unified`. The harness replaces the normal menu entry point in isolated copies. Run [`tests/check.py`](tests/check.py) for flight and impact, then [`tests/explosions.py`](tests/README.md#blast-tests) with the standalone blast and unified executables. Use [`tests/mods.py`](tests/README.md#mod-checks) with `--blast-options` for the separate mod pass.

Experimental 9 targets OXCE 8.7.2 for runtime testing. The [regression suite](tests/README.md) compares four builds. The [blast tests](tests/README.md#blast-tests) run separately against the standalone and unified builds.

| Build | Launches | Actions |
| --- | ---: | ---: |
| Stock OXCE | 33 | 362 |
| Shotgun only | 217 | 1,267 |
| Piercing only | 146 | 167 |
| Unified patch alone | 400 | 1,450 |
| **Total** | **796** | **3,246** |

Cases included off-map pellets, changes to cover during flight, tied contacts, chain explosions, large targets, spawned units, scripted XP and normal versus skipped flight. Separate tests used controlled AP and HE rounds in X-Piratez, The X-Com Files, Final Mod Pack and Warhammer 40,000. These checks cover the tested ammunition and scripts. They do not establish balance for every mod weapon.

In Experimental 8, the seven-pellet example above also ran unchanged on both upstream revisions on Apple silicon. With a saved New Battle squad, 16 seeded shots scored nine hits behind the test wall and left the wall intact. Normal, skipped and repeated playback agreed on combat results and the final random state. For a fair comparison, generate the New Battle squad once before recording the first result.
